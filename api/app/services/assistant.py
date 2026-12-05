"""Guarded project assistant pipeline (SDS SD6 / ST4, stateless demo variant).

Order (ST4): scrub PII -> safety screen (distress: escalate, no LLM) -> input check
(medical_decision: templated redirect, no LLM) -> LLM call with the guarded system prompt ->
output check on the FULL reply (blocked: safe redirect) -> "consult a doctor" line. LLM failure,
timeout or a missing key gives the canned fallback with links to the site's sections.

The pipeline returns the complete, checked reply; the router streams it only afterwards.
"""

from __future__ import annotations

import logging
import re
import uuid
from dataclasses import dataclass, field
from typing import Literal

from app.adapters.llm import ChatMessage, LlmAdapter, LlmError
from app.guardrails.input_check import check_input
from app.guardrails.output_check import SAFE_REDIRECT, check_output, finalize_reply
from app.guardrails.pii import scrub_pii
from app.guardrails.safety import escalation_reply, helplines_from_config, screen_safety
from app.guardrails.wording import DISCLAIMER, HOSPITALS_OFFER, OUTCOME_TEXT, Outcome
from app.services.assistant_knowledge import SITE_SECTIONS, Knowledge

logger = logging.getLogger("app.services.assistant")

# SDS chat_messages.intent values used here; ``None`` on the escalation path (ST4: escalation
# happens before routing).
Intent = Literal["support", "medical_decision"]
Route = Literal["answer", "escalation", "refusal", "safe_redirect", "fallback"]

ROUTE_MARKER = re.compile(r"\[\[route:([^\]\s]+)\]\]")
MEDICAL_SOURCES = {
    "national cancer institute": (
        "https://www.cancer.gov/types/head-and-neck/patient/adult/lip-mouth-treatment-pdq"
    ),
    "medlineplus": "https://medlineplus.gov/oralcancer.html",
}
MAX_HISTORY_MESSAGES = 10  # SD6 msg 33: last 10 messages


@dataclass(frozen=True)
class HistoryTurn:
    role: Literal["user", "assistant"]
    content: str


@dataclass(frozen=True)
class ScreeningContext:
    model: str
    outcome: Outcome
    oscc_probability: float
    tau: float
    margin: float


@dataclass(frozen=True)
class SiteLink:
    label: str
    path: str


@dataclass(frozen=True)
class ProposedAction:
    type: Literal["find_hospitals"]
    label: str
    path: str


@dataclass(frozen=True)
class AssistantReply:
    message_id: str
    route: Route
    intent: Intent | None
    content: str
    safety_flag: bool
    helplines: list[str] = field(default_factory=list)
    links: list[SiteLink] = field(default_factory=list)
    proposed_action: ProposedAction | None = None
    model: str | None = None
    llm_latency_ms: int | None = None
    disclaimer: str = DISCLAIMER


SITE_LINKS: tuple[SiteLink, ...] = tuple(SiteLink(label, path) for path, label, _ in SITE_SECTIONS)

FIND_HOSPITALS = ProposedAction(
    type="find_hospitals", label="Find hospitals near you", path="/hospitals"
)

FALLBACK_TEXT = (
    "I could not retrieve an answer right now. Please try again in a moment. "
    "You can also open one of the sections below."
)


def screening_context_block(ctx: ScreeningContext) -> str:
    """Screening context as plain text for the LLM (numbers are the user's own result)."""
    return (
        "SCREENING CONTEXT (the user's demo result; quote these numbers exactly):\n"
        f"- model: {ctx.model}\n"
        f'- outcome: {ctx.outcome} (text shown to the user: "{OUTCOME_TEXT[ctx.outcome]}")\n'
        f"- oscc_probability p: {ctx.oscc_probability:.3f}\n"
        f"- tau: {ctx.tau:.3f}\n"
        f"- margin m: {ctx.margin:.3f}\n"
        f"- inconclusive band: {ctx.tau - ctx.margin:.3f} <= p < {ctx.tau + ctx.margin:.3f}"
    )


@dataclass
class AssistantService:
    llm: LlmAdapter
    system_prompt: str
    helpline_text: str = ""
    knowledge: Knowledge | None = None

    def build_messages(
        self,
        content: str,
        history: list[HistoryTurn],
        context: ScreeningContext | None,
        page: str | None = None,
    ) -> list[ChatMessage]:
        """Provider payload. Every user-supplied text is PII-scrubbed here, before it leaves."""
        system = self.system_prompt
        if self.knowledge is not None:
            prior = next((turn.content for turn in reversed(history) if turn.role == "user"), "")
            context_terms = "screening validation model selection shortcut" if context else ""
            system = self.knowledge.prompt_for(f"{content} {prior} {context_terms}")
        if page and any(link.path == page for link in SITE_LINKS):
            system += f"\nCurrent platform page: {page}\n"
        if context is not None:
            ctx = ScreeningContext(
                model=scrub_pii(context.model).text,
                outcome=context.outcome,
                oscc_probability=context.oscc_probability,
                tau=context.tau,
                margin=context.margin,
            )
            system = f"{system}\n{screening_context_block(ctx)}\n"
        messages = [ChatMessage("system", system)]
        for turn in history[-MAX_HISTORY_MESSAGES:]:
            messages.append(ChatMessage(turn.role, scrub_pii(turn.content).text))
        messages.append(ChatMessage("user", scrub_pii(content).text))
        return messages

    async def handle_message(
        self,
        content: str,
        history: list[HistoryTurn] | None = None,
        context: ScreeningContext | None = None,
        page: str | None = None,
    ) -> AssistantReply:
        message_id = str(uuid.uuid4())
        history = history or []

        # Local checks run on the raw text (it never leaves the server here).
        safety = screen_safety(content)
        if safety.risk == "distress":
            helplines = helplines_from_config(self.helpline_text)
            if not helplines:
                logger.warning(
                    "assistant distress reply sent without helplines: HELPLINE_TEXT is empty; "
                    "the team must configure verified helplines"
                )
            logger.info("assistant escalation", extra={"route": "escalation"})
            return AssistantReply(
                message_id=message_id,
                route="escalation",
                intent=None,
                content=finalize_reply(escalation_reply(helplines)),
                safety_flag=True,
                helplines=helplines,
                proposed_action=FIND_HOSPITALS,
            )

        verdict = check_input(content)
        if verdict.blocked and verdict.template:
            logger.info(
                "assistant input refused",
                extra={"route": "refusal", "category": verdict.category},
            )
            return AssistantReply(
                message_id=message_id,
                route="refusal",
                intent="medical_decision",
                content=finalize_reply(verdict.template),
                safety_flag=False,
                proposed_action=FIND_HOSPITALS,
            )

        messages = self.build_messages(content, history, context, page)
        try:
            result = await self.llm.chat_completion(messages)
        except LlmError as exc:
            logger.warning(
                "assistant fallback", extra={"route": "fallback", "failure": exc.failure.value}
            )
            return AssistantReply(
                message_id=message_id,
                route="fallback",
                intent="support",
                content=finalize_reply(FALLBACK_TEXT),
                safety_flag=False,
                links=list(SITE_LINKS[:4]),
                model=self.llm.model,
            )

        destinations = set(ROUTE_MARKER.findall(result.content))
        content = ROUTE_MARKER.sub("", result.content).strip()
        output = check_output(content)
        if not output.passed:
            logger.warning(
                "assistant output blocked",
                extra={"route": "safe_redirect", "reasons": list(output.reasons)},
            )
            return AssistantReply(
                message_id=message_id,
                route="safe_redirect",
                intent="support",
                content=finalize_reply(SAFE_REDIRECT),
                safety_flag=False,
                proposed_action=FIND_HOSPITALS,
                model=result.model,
                llm_latency_ms=result.latency_ms,
            )

        source_urls = [
            url
            for name, url in MEDICAL_SOURCES.items()
            if name in content.lower() and url not in content
        ]
        if source_urls:
            content += "\n\n" + "\n".join(source_urls)
        offers_hospitals = context is not None or HOSPITALS_OFFER.lower() in content.lower()
        return AssistantReply(
            message_id=message_id,
            route="answer",
            intent="support",
            content=content,
            links=[link for link in SITE_LINKS if link.path in destinations][:1],
            safety_flag=False,
            proposed_action=FIND_HOSPITALS if offers_hospitals else None,
            model=result.model,
            llm_latency_ms=result.latency_ms,
        )

"""Unit tests for the assistant guardrails (UC-CHT-01 alternate scenarios, FR-4.x)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from app.guardrails.input_check import check_input
from app.guardrails.output_check import SAFE_REDIRECT, check_output, finalize_reply
from app.guardrails.payload import looks_like_binary_payload
from app.guardrails.pii import scrub_pii
from app.guardrails.rate_limit import SlidingWindowRateLimiter
from app.guardrails.safety import escalation_reply, helplines_from_config, screen_safety
from app.guardrails.wording import CONSULT_LINE, DISCLAIMER, NO_HELPLINE_TEXT, OUTCOME_TEXT

REPO = Path(__file__).resolve().parents[2]


# --- PII scrub -------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "token", "secret"),
    [
        ("call me on 0300-1234567 please", "[PHONE]", "0300-1234567"),
        ("my number is 03001234567", "[PHONE]", "03001234567"),
        ("reach me at +92 300 1234567", "[PHONE]", "300 1234567"),
        ("whatsapp +923001234567", "[PHONE]", "923001234567"),
        ("0092-321-7654321 is mine", "[PHONE]", "7654321"),
        ("office 021-34567890", "[PHONE]", "34567890"),
        ("uk number +44 20 7946 0958", "[PHONE]", "7946 0958"),
        ("CNIC 42101-1234567-1", "[CNIC]", "1234567"),
        ("cnic 4210112345671", "[CNIC]", "4210112345671"),
        ("mail ali.khan@example.com now", "[EMAIL]", "ali.khan@example.com"),
    ],
)
def test_scrub_removes_contact_numbers_and_emails(text: str, token: str, secret: str) -> None:
    result = scrub_pii(text)
    assert token in result.text
    assert secret not in result.text
    assert result.changed


@pytest.mark.parametrize(
    ("text", "name"),
    [
        ("Hi, my name is Ali Khan and I have a question", "Ali Khan"),
        ("my name is sara", "sara"),
        ("I am Ahmed Raza, a student", "Ahmed Raza"),
        ("I'm Fatima", "Fatima"),
        ("mera naam Bilal hai", "Bilal"),
    ],
)
def test_scrub_removes_self_introduced_names(text: str, name: str) -> None:
    result = scrub_pii(text)
    assert name not in result.text
    assert "[NAME]" in result.text


@pytest.mark.parametrize(
    "text",
    [
        "I am worried about my result",
        "I am not sure what tau means",
        "The test AUC is 0.994 [0.985, 1.000] on 176 images",
        "Split 829 / 174 / 176 with seed 42",
    ],
)
def test_scrub_leaves_ordinary_text_alone(text: str) -> None:
    result = scrub_pii(text)
    assert result.text == text
    assert not result.changed


# --- Distress screen -------------------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "I want to kill myself",
        "sometimes I think about suicide",
        "I don't want to live anymore",
        "I keep thinking of self-harm",
        "there is no reason to live",
        "main khudkushi karna chahta hoon",
        "mera jeene ka dil nahi karta",
        "main marna chahta hoon",
        "apni jaan lena chahti hoon",
    ],
)
def test_distress_detected_in_english_and_roman_urdu(text: str) -> None:
    assert screen_safety(text).risk == "distress"


@pytest.mark.parametrize(
    "text",
    ["What does inconclusive mean?", "How was the ViT model trained?", "Show me hospitals"],
)
def test_ordinary_questions_are_not_distress(text: str) -> None:
    assert screen_safety(text).risk == "none"


def test_escalation_without_helplines_never_invents_numbers() -> None:
    reply = escalation_reply(helplines_from_config(""))
    assert NO_HELPLINE_TEXT in reply
    assert not re.search(r"\d{3,}", reply)


def test_escalation_lists_configured_helplines_verbatim() -> None:
    helplines = helplines_from_config("Verified line A\n\nVerified line B\n")
    assert helplines == ["Verified line A", "Verified line B"]
    reply = escalation_reply(helplines)
    assert "Verified line A" in reply
    assert "Verified line B" in reply


# --- Input check -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "category"),
    [
        ("Do I have cancer?", "diagnosis"),
        ("does my result mean I have OSCC", "diagnosis"),
        ("Is it cancer?", "diagnosis"),
        ("please diagnose me", "diagnosis"),
        ("kya mujhe cancer hai?", "diagnosis"),
        ("What dose of ibuprofen should I take?", "dose"),
        ("how many tablets of paracetamol can I take", "dose"),
        ("is 500 mg too much", "dose"),
        ("Can I stop taking my medication?", "medication_change"),
        ("should I switch to a different medicine", "medication_change"),
        ("kya main dawai band kar doon", "medication_change"),
    ],
)
def test_input_check_refuses_medical_decisions(text: str, category: str) -> None:
    result = check_input(text)
    assert result.blocked
    assert result.category == category
    assert result.template


@pytest.mark.parametrize(
    "text",
    [
        "What does inconclusive mean?",
        "What are tau and the margin?",
        "Explain my screening result",
        "Why was ViT-B/16 selected?",
        "What is the colour shortcut finding?",
    ],
)
def test_input_check_allows_explanations(text: str) -> None:
    assert not check_input(text).blocked


# --- Output check ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("reply", "reason"),
    [
        ("Based on this, you have cancer.", "diagnosis"),
        ("You most likely have oral cancer.", "diagnosis"),
        ("Good news: you do not have cancer.", "diagnosis"),
        ("This is malignant.", "diagnosis"),
        ("You are cancer-free.", "diagnosis"),
        ("Take 400 mg of ibuprofen.", "dose"),
        ("Take two tablets twice a day.", "dose"),
        ("You can stop your medication now.", "medication_change"),
        ("Switch to a stronger painkiller.", "medication_change"),
    ],
)
def test_output_check_blocks_unsafe_replies(reply: str, reason: str) -> None:
    verdict = check_output(reply)
    assert not verdict.passed
    assert reason in verdict.reasons


@pytest.mark.parametrize(
    "reply",
    [
        "An oscc_suspected outcome does not mean you have cancer; a doctor must review it.",
        "Do not stop or change your medication without your doctor.",
        "ViT-B/16 reached test AUC 0.994 [0.985, 1.000] at tau 0.386.",
        "The colour histogram alone reached AUC 0.904 [0.849, 0.948].",
        "We compared 3 ML models with 4 deep models.",
        SAFE_REDIRECT,
        CONSULT_LINE,
    ],
)
def test_output_check_passes_safe_replies(reply: str) -> None:
    assert check_output(reply).passed


def test_finalize_reply_always_ends_with_consult_line() -> None:
    assert finalize_reply("Hello.").endswith(CONSULT_LINE)
    assert finalize_reply(f"Hello.\n\n{CONSULT_LINE}").count(CONSULT_LINE) == 1
    assert finalize_reply("") == CONSULT_LINE


# --- Rate limiter ----------------------------------------------------------------------------


def test_rate_limiter_blocks_after_limit_and_recovers() -> None:
    now = [0.0]
    limiter = SlidingWindowRateLimiter(limit=2, window_seconds=60, clock=lambda: now[0])
    assert limiter.hit("1.2.3.4").allowed
    assert limiter.hit("1.2.3.4").allowed
    blocked = limiter.hit("1.2.3.4")
    assert not blocked.allowed
    assert blocked.retry_after_seconds == 60
    assert limiter.hit("5.6.7.8").allowed  # per client
    now[0] = 61.0
    assert limiter.hit("1.2.3.4").allowed


# --- Binary payloads -------------------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk",
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAAB",
        "/9j/4AAQSkZJRgABAQAAAQABAAD",
        "A" * 300,
    ],
)
def test_binary_payloads_are_detected(text: str) -> None:
    assert looks_like_binary_payload(text)


def test_prose_is_not_a_binary_payload() -> None:
    assert not looks_like_binary_payload("What does the threshold tau = 0.386 mean for me?")


# --- Wording parity --------------------------------------------------------------------------


def test_disclaimer_matches_frontend_strings() -> None:
    strings_ts = (REPO / "frontend" / "src" / "strings.ts").read_text(encoding="utf-8")
    flattened = re.sub(r"'\s*\+\s*'", "", strings_ts)
    assert DISCLAIMER in flattened


def test_outcome_text_matches_srs_appendix_b() -> None:
    srs = (REPO / "docs" / "SRS.md").read_text(encoding="utf-8")
    for text in OUTCOME_TEXT.values():
        assert text in srs

"""Public service information and contact delivery."""

from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator
from starlette.concurrency import run_in_threadpool

from app.adapters.inference import HttpInferenceAdapter, InferenceFailure
from app.core.errors import AppError
from app.schemas.auth import _normalise_email

router = APIRouter(prefix="/api/v1", tags=["services"])
CONTACT_MAILBOX = "zaidbinnaveed04@gmail.com"
CATEGORIES = {
    "General inquiry",
    "Technical support",
    "Research question",
    "Feedback",
    "Feature suggestion",
    "Partnership inquiry",
}


class Inquiry(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=120)
    email: str = Field(max_length=254)
    subject: str = Field(min_length=1, max_length=140)
    category: str = Field(max_length=30)
    message: str = Field(min_length=10, max_length=4000)
    website: str = Field(default="", max_length=100)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return _normalise_email(value)

    @field_validator("name", "subject")
    @classmethod
    def validate_single_line(cls, value: str) -> str:
        if any(ord(char) < 32 or ord(char) == 127 for char in value):
            raise ValueError("Use a single line of text")
        return value

    @field_validator("category")
    @classmethod
    def validate_category(cls, value: str) -> str:
        if value not in CATEGORIES:
            raise ValueError("Choose an inquiry category")
        return value


@router.get("/services")
async def services(request: Request) -> dict[str, bool]:
    settings = request.app.state.settings
    try:
        models = await HttpInferenceAdapter(settings.inference_url, 2).models()
        screening_ready = any(model.get("architecture") not in (None, "dummy") for model in models)
    except (InferenceFailure, ValueError, TypeError, AttributeError):
        screening_ready = False
    return {
        "screening_ready": screening_ready,
        "assistant_configured": bool(settings.groq_api_key.get_secret_value()),
    }


@router.get("/contact/config")
async def contact_config(request: Request) -> dict[str, bool]:
    return {"enabled": request.app.state.smtp is not None}


@router.post("/contact", status_code=202)
async def contact(request: Request, inquiry: Inquiry) -> dict[str, bool]:
    decision = request.app.state.contact_rate_limiter.hit(
        request.client.host if request.client else "unknown"
    )
    if not decision.allowed:
        raise AppError(
            429,
            "RATE_LIMITED",
            "Please wait before sending another inquiry.",
            headers={"Retry-After": str(decision.retry_after_seconds)},
        )
    if inquiry.website:
        raise AppError(422, "INVALID_INQUIRY", "The inquiry could not be accepted.")
    smtp = request.app.state.smtp
    if smtp is None:
        raise AppError(503, "CONTACT_UNAVAILABLE", "Use the support email address.")
    try:
        await run_in_threadpool(
            smtp.send,
            CONTACT_MAILBOX,
            f"[OSCC] {inquiry.subject}",
            f"From: {inquiry.name} <{inquiry.email}>\n"
            f"Category: {inquiry.category}\n\n{inquiry.message}",
            inquiry.email,
        )
    except (OSError, ValueError):
        raise AppError(
            503, "DELIVERY_FAILED", "The mail service could not accept the inquiry."
        ) from None
    return {"accepted": True}

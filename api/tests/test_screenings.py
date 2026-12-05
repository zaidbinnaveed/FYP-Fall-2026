from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import pytest

from app.adapters.inference import InferenceFailure
from app.services.screening import ExplanationSigner, ScreeningService
from tests.auth_support import AuthEnv, assert_error

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64


class FakeInference:
    def __init__(self, explanation: Path, failure: InferenceFailure | None = None) -> None:
        self.explanation = explanation
        self.failure = failure
        self.calls: list[tuple[str, list[str]]] = []

    async def infer(self, image_uri: str, model_version_ids: list[str]) -> list[dict[str, Any]]:
        self.calls.append((image_uri, model_version_ids))
        if self.failure:
            raise self.failure
        return [
            {
                "model_version_id": model_version_ids[0] if model_version_ids else "mv-default",
                "oscc_probability": 0.9,
                "outcome": "oscc_suspected",
                "explanation_map_uri": self.explanation.resolve().as_uri(),
                "inference_ms": 1234,
                "decision_threshold": 0.386,
                "inconclusive_margin": 0.05,
            }
        ]

    async def models(self) -> list[dict[str, Any]]:
        return [
            {"model_version_id": "mv-default", "architecture": "vit_b_16", "is_default": True},
            {"model_version_id": "mv-effnet", "architecture": "efficientnet_b0", "is_default": False},
        ]


@pytest.fixture
def fake(auth_env: AuthEnv, tmp_path: Path) -> FakeInference:
    explanations = tmp_path / "explanations"
    explanations.mkdir()
    png = explanations / "map.png"
    png.write_bytes(PNG)
    fake = FakeInference(png)
    auth_env.app.state.screening_service = ScreeningService(
        inference=fake,
        upload_dir=tmp_path / "uploads",
        explanation_dir=explanations,
        max_bytes=1024,
        signer=ExplanationSigner(b"k" * 32, 600),
    )
    return fake


def _login(auth_env: AuthEnv, email: str = "amna@example.com") -> None:
    auth_env.register_verified(email)
    assert auth_env.login(email).status_code == 200


def _wait(auth_env: AuthEnv, screening_id: str) -> dict[str, Any]:
    for _ in range(100):
        body = auth_env.client.get(f"/api/v1/screenings/{screening_id}").json()
        if body["screening"]["status"] in ("completed", "failed"):
            return dict(body)
        time.sleep(0.02)
    raise AssertionError("screening did not finish")


def test_screening_requires_login(auth_env: AuthEnv, fake: FakeInference) -> None:
    response = auth_env.client.post(
        "/api/v1/screenings", files={"image": ("a.png", PNG, "image/png")}
    )
    assert_error(response, 401, "UNAUTHENTICATED")


def test_screening_runs_and_returns_prediction_with_signed_map(
    auth_env: AuthEnv, fake: FakeInference
) -> None:
    _login(auth_env)
    created = auth_env.client.post(
        "/api/v1/screenings",
        files={"image": ("slide.png", PNG, "image/png")},
        data={"mode": "primary", "model_version_id": "mv-default"},
    )
    assert created.status_code == 201
    assert created.json()["status"] == "queued"
    body = _wait(auth_env, created.json()["screening_id"])
    assert body["screening"]["status"] == "completed"
    prediction = body["predictions"][0]
    assert prediction["model_version_id"] == "mv-default"
    assert prediction["outcome"] == "oscc_suspected"
    assert "explanation_map_uri" not in prediction
    assert fake.calls[0][1] == ["mv-default"]
    assert fake.calls[0][0].startswith("file:")
    url = prediction["explanation_url"]
    assert url.startswith("/api/v1/screenings/explanations/map.png?expires=")
    image = auth_env.client.get(url)
    assert image.status_code == 200
    assert image.headers["content-type"] == "image/png"
    tampered = url[:-1] + ("0" if url[-1] != "0" else "1")
    assert_error(auth_env.client.get(tampered), 403, "LINK_EXPIRED")


def test_unsupported_and_oversized_files_are_rejected(
    auth_env: AuthEnv, fake: FakeInference
) -> None:
    _login(auth_env)
    pdf = auth_env.client.post(
        "/api/v1/screenings", files={"image": ("a.pdf", b"%PDF-1.7 data", "application/pdf")}
    )
    assert_error(pdf, 422, "UNSUPPORTED_FILE_TYPE")
    disguised = auth_env.client.post(
        "/api/v1/screenings", files={"image": ("a.png", b"%PDF-1.7 data", "image/png")}
    )
    assert_error(disguised, 422, "UNSUPPORTED_FILE_TYPE")
    big = auth_env.client.post(
        "/api/v1/screenings", files={"image": ("big.png", PNG + b"\x00" * 2048, "image/png")}
    )
    assert_error(big, 422, "FILE_TOO_LARGE")
    assert fake.calls == []


def test_inference_errors_are_reported_on_the_screening(
    auth_env: AuthEnv, fake: FakeInference
) -> None:
    fake.failure = InferenceFailure(422, "IMAGE_NOT_HE", "This does not look like an H&E image.")
    _login(auth_env)
    created = auth_env.client.post(
        "/api/v1/screenings", files={"image": ("a.png", PNG, "image/png")}
    )
    body = _wait(auth_env, created.json()["screening_id"])
    assert body["screening"]["status"] == "failed"
    assert body["screening"]["error"]["error_code"] == "IMAGE_NOT_HE"
    assert body["predictions"] == []


def test_screenings_are_private_to_their_owner(auth_env: AuthEnv, fake: FakeInference) -> None:
    _login(auth_env)
    created = auth_env.client.post(
        "/api/v1/screenings", files={"image": ("a.png", PNG, "image/png")}
    )
    screening_id = created.json()["screening_id"]
    auth_env.client.post("/api/v1/auth/logout")
    auth_env.client.cookies.clear()
    _login(auth_env, "other@example.com")
    assert_error(auth_env.client.get(f"/api/v1/screenings/{screening_id}"), 404, "NOT_FOUND")


def test_expired_explanation_link_is_refused() -> None:
    signer = ExplanationSigner(b"k" * 32, 600)
    expires, signature = signer.sign("map.png", now=1000.0)
    assert signer.verify("map.png", expires, signature, now=1500.0)
    assert not signer.verify("map.png", expires, signature, now=1601.0)
    assert not signer.verify("other.png", expires, signature, now=1500.0)


def test_models_are_listed_for_logged_in_users(auth_env: AuthEnv, fake: FakeInference) -> None:
    _login(auth_env)
    response = auth_env.client.get("/api/v1/screenings/models")
    assert response.status_code == 200
    assert response.json() == [
        {"model_version_id": "mv-default", "architecture": "vit_b_16", "is_default": True}
    ]


def test_demo_outbox_records_links(tmp_path: Path) -> None:
    from app.adapters.email import ConsoleEmailAdapter

    outbox = tmp_path / "outbox.jsonl"
    adapter = ConsoleEmailAdapter(outbox)
    adapter.send_verification_email("a@example.com", "http://localhost:5173/verify-email?token=t")
    assert '"to": "a@example.com"' in outbox.read_text(encoding="utf-8")


def test_screening_rejects_a_research_model(auth_env: AuthEnv, fake: FakeInference) -> None:
    _login(auth_env)
    response = auth_env.client.post(
        "/api/v1/screenings",
        files={"image": ("slide.png", PNG, "image/png")},
        data={"model_version_id": "mv-effnet"},
    )
    assert_error(response, 422, "VALIDATION_ERROR")
    assert fake.calls == []

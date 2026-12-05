from fastapi.testclient import TestClient

from app.adapters.llm import FakeLlmAdapter
from app.assistant_public import create_app
from app.core.config import Settings


def test_preview_aster_preserves_history_and_excludes_other_services(settings: Settings) -> None:
    app = create_app(settings)
    fake = FakeLlmAdapter(replies=["A pathologist reviews the sample."])
    app.state.assistant.llm = fake
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/assistant/messages",
            json={
                "history": [{"role": "user", "content": "What is a biopsy?"}],
                "content": "Who examines the sample?",
            },
        )
        assert response.status_code == 200
        assert "A pathologist reviews the sample." in response.text
        assert fake.calls[0][-2].content == "What is a biopsy?"
        assert client.get("/api/v1/auth/config").status_code == 404
        assert client.get("/api/v1/screenings/models").status_code == 404

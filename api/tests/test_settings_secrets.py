import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_validation_errors_never_echo_secret_values(monkeypatch: pytest.MonkeyPatch) -> None:
    secret = "gsk_" + "x" * 40
    monkeypatch.setenv("GROQ_API_KEY", secret)
    monkeypatch.setenv("APP_PROFILE", "standard")
    monkeypatch.delenv("STORAGE_BUCKET", raising=False)
    with pytest.raises(ValidationError) as excinfo:
        Settings(storage_bucket=None)  # type: ignore[arg-type]
    assert secret not in str(excinfo.value)
    assert secret[:8] not in str(excinfo.value)

"""Contact delivery contract with a controlled SMTP adapter."""

from dataclasses import dataclass, field

from tests.auth_support import AuthEnv

ENDPOINT = "/api/v1/contact"
INQUIRY = {
    "name": "Test Sender",
    "email": "sender@example.com",
    "subject": "Research question",
    "category": "Research question",
    "message": "Can I read about the research dataset?",
}


@dataclass
class Mailer:
    fail: bool = False
    calls: list[tuple[str, ...]] = field(default_factory=list)

    def send(self, *args: str) -> None:
        if self.fail:
            raise OSError("provider unavailable")
        self.calls.append(args)


def test_contact_reports_unavailable_and_rejects_invalid_input(auth_env: AuthEnv) -> None:
    client = auth_env.client
    assert client.get(f"{ENDPOINT}/config").json() == {"enabled": False}
    assert client.post(ENDPOINT, json=INQUIRY).status_code == 503
    assert client.post(ENDPOINT, json={}).status_code == 422
    assert client.post(ENDPOINT, json={**INQUIRY, "email": "bad"}).status_code == 422
    assert client.post(ENDPOINT, json={**INQUIRY, "subject": "first\nsecond"}).status_code == 422


def test_contact_reports_acceptance_failures_and_rate_limits(auth_env: AuthEnv) -> None:
    client = auth_env.client
    mailer = Mailer()
    auth_env.app.state.smtp = mailer
    assert client.get(f"{ENDPOINT}/config").json() == {"enabled": True}
    assert client.post(ENDPOINT, json=INQUIRY).json() == {"accepted": True}
    assert mailer.calls[0][0] == "zaidbinnaveed04@gmail.com"
    assert mailer.calls[0][-1] == "sender@example.com"
    assert client.post(ENDPOINT, json={**INQUIRY, "website": "filled"}).status_code == 422
    assert len(mailer.calls) == 1
    mailer.fail = True
    assert client.post(ENDPOINT, json=INQUIRY).status_code == 503
    assert client.post(ENDPOINT, json=INQUIRY).status_code == 503
    limited = client.post(ENDPOINT, json=INQUIRY)
    assert limited.status_code == 429
    assert int(limited.headers["retry-after"]) > 0

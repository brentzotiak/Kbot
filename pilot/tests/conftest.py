import pytest


@pytest.fixture(autouse=True)
def disable_external_api(monkeypatch):
    monkeypatch.delenv("KBOT_PHRASE_API_KEY", raising=False)
    monkeypatch.delenv("KBOT_PHRASE_MONTHLY_CENTS", raising=False)

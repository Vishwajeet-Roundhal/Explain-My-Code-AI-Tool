from explain_my_code.llm import LLMClient


def test_llm_client_initializes_internal_client(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    client = LLMClient(model="gpt-4.1-mini")
    assert hasattr(client, "_client")


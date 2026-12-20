import asyncio

from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_google_genai import ChatGoogleGenerativeAI

from app.services.guardrails import _NeMoGoogleChatModel


def _result():
    return ChatResult(generations=[ChatGeneration(message=AIMessage(content='No'))])


def _model():
    return _NeMoGoogleChatModel(
        model='gemini-3.1-flash-lite',
        google_api_key='test-key',
    )


def test_sync_call_maps_nemo_max_tokens_to_google_parameter(monkeypatch):
    received = {}

    def fake_generate(self, messages, stop=None, run_manager=None, **kwargs):
        received.update(kwargs)
        return _result()

    monkeypatch.setattr(ChatGoogleGenerativeAI, '_generate', fake_generate)

    response = _model().bind(max_tokens=1024).invoke('Is this safe?')

    assert response.content == 'No'
    assert received == {'max_output_tokens': 1024}


def test_async_call_maps_nemo_max_tokens_to_google_parameter(monkeypatch):
    received = {}

    async def fake_agenerate(self, messages, stop=None, run_manager=None, **kwargs):
        received.update(kwargs)
        return _result()

    monkeypatch.setattr(ChatGoogleGenerativeAI, '_agenerate', fake_agenerate)

    response = asyncio.run(_model().bind(max_tokens=1024).ainvoke('Is this safe?'))

    assert response.content == 'No'
    assert received == {'max_output_tokens': 1024}

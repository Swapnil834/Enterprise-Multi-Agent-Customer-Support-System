from functools import lru_cache
from langchain_core.messages import HumanMessage, SystemMessage
from app.config import settings
from langchain_google_genai import ChatGoogleGenerativeAI


@lru_cache(maxsize=1)
def chatmodel():
    if not settings.google_api_key:
        raise RuntimeError('GOOGLE_API_KEY is required')
    return ChatGoogleGenerativeAI(
        model=settings.google_chat_model,
        temperature=0,
        google_api_key=settings.google_api_key,
    )


def respond(system, question):
    result = chatmodel().invoke([
        SystemMessage(content=system),
        HumanMessage(content=question),
    ])
    if isinstance(result.content, str):
        return result.content
    return ' '.join(
        block['text'] for block in result.content
        if isinstance(block, dict) and isinstance(block.get('text'), str)
    ).strip()


def response(query: str) -> str:
    return respond('You are a helpful assistant.', query)
from functools import lru_cache
from langchain_aws import ChatBedrock
from langchain_core.messages import SystemMessage,HumanMessage
from app.config import settings
from langchain_groq import ChatGroq
from langchain_google_genai import ChatGoogleGenerativeAI
from app.services.aws_client import bedrock_runtime_client

# @lru_cache(maxsize=1)
# def chatmodel():
#     return ChatBedrock(model_id=settings.aws_bedrock_chat_model,region=settings.aws_region,
#                        client=bedrock_runtime_client(),model_kwargs={'temperature':0})

# def respond(system, question):
#     output = chatmodel().invoke([SystemMessage(content=system),HumanMessage(content=question)])
#     if isinstance(output,str):
#         return output
#     if isinstance(output,list):
#         return ' '.join(x.get('text','') for x in output if isinstance(x,dict)).strip()
#     return str(output)

llm = ChatGoogleGenerativeAI(
    model=settings.google_chat_model,
    temperature=0,
    google_api_key=settings.google_api_key,
)

def response(query: str) -> str:
    result = llm.invoke(query)
    return str(result.content)
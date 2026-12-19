from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    google_api_key:str = ""
    groq_api_key:str = ""
    tavily_api_key:str = ""
    weather_api_key:str = ""
    pinecone_api_key:str=""
    pinecone_index:str="enterprise-multi-agent"
    pinecone_cloud:str="AWS"
    pinecone_region:str="us-east-1"
    aws_access_key_id:str = ""
    aws_access_secret_key:str =""
    aws_region:str ="ap-south-1"
    aws_session_token:str =""
    aws_bedrock_chat_model:str="amazon.nova-lite-v1:0"
    aws_bedrock_embed_model:str="amazon.titan-embed-text-v2:0"
    rius_api_key:str=""
    rius_service_name:str="enterpise-customer-support-aws-genai"
    rius_capture_content:bool= False
    enable_nemo:bool=True
    database_url: str = ""
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore")
settings = Settings()

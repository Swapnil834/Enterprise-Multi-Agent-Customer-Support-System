"""Build AWS bedrock client from .env settings (no terminal export needed.)"""

import boto3
from app.config import settings

def bedrock_runtime_client():
    kwargs = {"region_name":settings.aws_region}
    if settings.aws_access_key_id and settings.aws_access_secret_key:
        kwargs["aws_access_key_id"]=settings.aws_access_key_id
        kwargs["aws_access_secret_key"]=settings.aws_access_secret_key
        if settings.aws_session_token:
            kwargs["aws_session_token"]= settings.aws_session_token
        elif settings.aws_access_key_id or settings.aws_access_secret_key:
            raise ValueError("set both AWS_ACESS_KEY_ID and AWS_ACESS_SECRET_KEY in .env file ")
        return boto3.client("bedrock-runtime",**kwargs)
import os
import redis
from openai import AzureOpenAI
import hashlib
import json
from azure.identity import DefaultAzureCredential
from redis_entraid.cred_provider import create_from_default_azure_credential
import threading
import time

from dotenv import load_dotenv
os.chdir(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(override=True)

# ---------- Azure Redis Setup ----------
redis_host = os.getenv("AZURE_REDIS_HOST")
redis_port = int(os.getenv("AZURE_REDIS_PORT", "10000"))

credential_provider = create_from_default_azure_credential(
    ("https://redis.azure.com/.default",),
)

redis_client = redis.Redis(
    host=redis_host,
    port=redis_port,
    ssl=True,
    decode_responses=True,
    credential_provider=credential_provider,
)

 

def publish_message(channel, message):
    payload = json.dumps(message)
    redis_client.publish(channel, payload)

# Example usage
publish_message("notifications", {"user": "Wenju", "text": "Cache me if you can — hello from Redis!"})



 
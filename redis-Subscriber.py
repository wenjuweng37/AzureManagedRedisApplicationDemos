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

 

 

def message_handler(message):
    if message['type'] == 'message':
        data = json.loads(message['data'])
        print(f"🔔 Notification from {data['user']}: {data['text']}")

def subscribe_to_channel(channel):
    pubsub = redis_client.pubsub()
    pubsub.subscribe(**{channel: message_handler})
    thread = pubsub.run_in_thread(sleep_time=0.001)
    return thread

# Example usage
thread = subscribe_to_channel("notifications")
time.sleep(10)  # Keep it alive for demo
thread.stop()
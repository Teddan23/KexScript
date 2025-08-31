from dotenv import load_dotenv
import os
from azure.identity import ClientSecretCredential
from datetime import datetime, timedelta

load_dotenv()

TENANT_ID = os.getenv("TENANT_ID")
CLIENT_ID = os.getenv("CLIENT_ID")
CLIENT_SECRET = os.getenv("CLIENT_SECRET")
RESOURCE_ID = os.getenv("RESOURCE_ID")
SCOPE = os.getenv("SCOPE")
API_BASE_URL = os.getenv("API_BASE_URL")
ENDPOINT = f"{API_BASE_URL}/api/conversation"
RESULT_FILENAME = os.getenv("RESULT_FILENAME")
OPENAI_MODEL = os.getenv("OPENAI_MODEL")
SEARCH_METHOD = os.getenv("SEARCH_METHOD")
QUESTION_FILE = os.getenv("QUESTION_FILE")

credential = ClientSecretCredential(
    tenant_id=TENANT_ID,
    client_id=CLIENT_ID,
    client_secret=CLIENT_SECRET
)

_last_token_fetch_time = None
access_token = None

def get_headers():
    global _last_token_fetch_time, access_token

    now = datetime.utcnow()

    if access_token is None or _last_token_fetch_time is None or (now - _last_token_fetch_time) > timedelta(minutes=30):
        print("🔄 Fetching new access token...")
        # Hämta ny token
        token = credential.get_token(SCOPE).token
        access_token = token
        _last_token_fetch_time = now
        # print(f"🔄 Ny token hämtad vid {now.isoformat()}")

    return {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }
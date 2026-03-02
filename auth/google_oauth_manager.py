# auth/google_oauth_manager.py

import os
import json
from dotenv import load_dotenv
from google_auth_oauthlib.flow import Flow
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

load_dotenv()

# =============================================================================
# GOOGLE OAUTH AYARLARI
# =============================================================================

GOOGLE_CLIENT_ID     = os.getenv("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")
GOOGLE_REDIRECT_URI  = os.getenv("GOOGLE_REDIRECT_URI", "http://127.0.0.1:8000/auth/google/callback")

# Kontrol
print(f"🔑 CLIENT_ID: {GOOGLE_CLIENT_ID[:20] if GOOGLE_CLIENT_ID else 'NONE - HATA!'}")
print(f"🔑 CLIENT_SECRET: {'OK' if GOOGLE_CLIENT_SECRET else 'NONE - HATA!'}")

SCOPES = [
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile",
    "https://mail.google.com/",
]

# =============================================================================
# OAUTH FLOW FONKSİYONLARI
# =============================================================================

def create_oauth_flow() -> Flow:
    client_config = {
        "web": {
            "client_id":      GOOGLE_CLIENT_ID,
            "client_secret":  GOOGLE_CLIENT_SECRET,
            "auth_uri":       "https://accounts.google.com/o/oauth2/auth",
            "token_uri":      "https://oauth2.googleapis.com/token",
            "redirect_uris":  [GOOGLE_REDIRECT_URI],
        }
    }
    flow = Flow.from_client_config(
        client_config=client_config,
        scopes=SCOPES,
        redirect_uri=GOOGLE_REDIRECT_URI,
    )
    return flow


def get_authorization_url() -> tuple:
    flow = create_oauth_flow()
    authorization_url, state = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
    )
    return authorization_url, state


def exchange_code_for_tokens(code: str) -> dict:
    flow = create_oauth_flow()
    flow.fetch_token(code=code)
    return credentials_to_dict(flow.credentials)


def get_user_info(credentials_dict: dict) -> dict:
    credentials = credentials_from_dict(credentials_dict)
    service = build("oauth2", "v2", credentials=credentials)
    return service.userinfo().get().execute()


# =============================================================================
# YARDIMCI FONKSİYONLAR
# =============================================================================

def credentials_to_dict(credentials: Credentials) -> dict:
    return {
        "token":         credentials.token,
        "refresh_token": credentials.refresh_token,
        "token_uri":     credentials.token_uri,
        "client_id":     credentials.client_id,
        "client_secret": credentials.client_secret,
        "scopes":        list(credentials.scopes) if credentials.scopes else [],
    }


def credentials_from_dict(credentials_dict: dict) -> Credentials:
    return Credentials(
        token=         credentials_dict.get("token"),
        refresh_token= credentials_dict.get("refresh_token"),
        token_uri=     credentials_dict.get("token_uri", "https://oauth2.googleapis.com/token"),
        client_id=     credentials_dict.get("client_id",     GOOGLE_CLIENT_ID),
        client_secret= credentials_dict.get("client_secret", GOOGLE_CLIENT_SECRET),
        scopes=        credentials_dict.get("scopes",        SCOPES),
    )


def refresh_credentials(credentials_dict: dict) -> dict:
    credentials = credentials_from_dict(credentials_dict)
    if credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())
        print("🔄 Token yenilendi.")
        return credentials_to_dict(credentials)
    return credentials_dict


def is_credentials_valid(credentials_dict: dict) -> bool:
    if not credentials_dict:
        return False
    try:
        credentials = credentials_from_dict(credentials_dict)
        if not credentials.token:
            return False
        if credentials.expired:
            if credentials.refresh_token:
                credentials.refresh(Request())
                return True
            return False
        return True
    except Exception as e:
        print(f"❌ Credentials hatası: {e}")
        return False

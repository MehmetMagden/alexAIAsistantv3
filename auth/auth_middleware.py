# auth/auth_middleware.py
# JWT token oluşturma ve doğrulama

import os
import jwt
from datetime import datetime, timedelta
from fastapi import Header, HTTPException

# =============================================================================
# JWT AYARLARI
# =============================================================================

JWT_SECRET    = os.getenv("JWT_SECRET", "alex_ai_super_secret_key_2026")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_DAYS = 30  # Token 30 gün geçerli

# =============================================================================
# JWT FONKSİYONLARI
# =============================================================================

def create_jwt_token(data: dict) -> str:
    """
    Kullanıcı bilgilerinden JWT token oluşturur.

    Args:
        data: Token'a eklenecek bilgiler (user_id, email vb.)

    Returns:
        JWT token string
    """
    payload = data.copy()
    payload["exp"] = datetime.utcnow() + timedelta(days=JWT_EXPIRE_DAYS)
    payload["iat"] = datetime.utcnow()

    token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
    return token

def decode_jwt_token(token: str) -> dict:
    """JWT token'ı çözer ve payload'ı döndürür."""
    try:
        payload = jwt.decode(
            token,
            JWT_SECRET,       # ← SECRET_KEY değil, JWT_SECRET
            algorithms=[JWT_ALGORITHM]  # ← ["HS256"] değil, JWT_ALGORITHM
        )
        return payload
    except jwt.ExpiredSignatureError:
        raise Exception("Token süresi dolmuş")
    except jwt.InvalidTokenError as e:
        raise Exception(f"Geçersiz token: {e}")



def verify_jwt_token(token: str) -> dict:
    """
    JWT token'ı doğrular ve içindeki bilgileri döndürür.

    Args:
        token: Doğrulanacak JWT token

    Returns:
        Token içindeki bilgiler (dict)

    Raises:
        HTTPException: Token geçersiz veya süresi dolmuşsa
    """
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token süresi dolmuş. Lütfen tekrar giriş yapın.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Geçersiz token.")


def get_current_user_id(authorization: str = Header(None)) -> int:
    """
    Authorization header'dan kullanıcı ID'sini çıkarır.
    Korumalı endpoint'lerde kullanılır.

    Args:
        authorization: "Bearer <token>" formatında header

    Returns:
        Kullanıcı ID'si
    """
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Authorization header eksik.")

    token = authorization.split(" ")[1]
    payload = verify_jwt_token(token)
    return payload.get("user_id")

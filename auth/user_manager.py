# auth/user_manager.py
# Kullanıcı veritabanı işlemlerini yöneten modül

import os
import json
from datetime import datetime
from database.models import SessionLocal, User

# =============================================================================
# KULLANICI YÖNETİM FONKSİYONLARI
# =============================================================================

# auth/user_manager.py
# Kullanıcı veritabanı işlemleri


def get_or_create_user(
    google_id: str,
    email: str,
    name: str,
    picture: str = "",
    google_tokens: dict = None,   # ← PARAMETRE EKLENDİ
) -> User:
    """
    Google ID'ye göre kullanıcıyı bulur veya yeni oluşturur.
    """
    db = SessionLocal()
    try:
        # Mevcut kullanıcıyı ara
        user = db.query(User).filter(User.google_id == google_id).first()

        tokens_json = json.dumps(google_tokens) if google_tokens else None

        if user:
            # Güncelle
            user.email         = email
            user.name          = name
            user.picture       = picture
            if tokens_json:
                user.google_tokens = tokens_json
            db.commit()
            db.refresh(user)
            print(f"✅ Kullanıcı güncellendi: {email}")
        else:
            # Yeni oluştur
            user = User(
                google_id     = google_id,
                email         = email,
                name          = name,
                picture       = picture,
                google_tokens = tokens_json,
            )
            db.add(user)
            db.commit()
            db.refresh(user)
            print(f"✅ Yeni kullanıcı oluşturuldu: {email}")

        return user

    except Exception as e:
        db.rollback()
        print(f"❌ Kullanıcı kayıt hatası: {e}")
        raise e
    finally:
        db.close()


def get_user_by_id(user_id: int) -> User | None:
    """ID ile kullanıcı getirir."""
    db = SessionLocal()
    try:
        return db.query(User).filter(User.id == user_id).first()
    finally:
        db.close()


def get_user_by_email(email: str) -> User | None:
    """Email ile kullanıcı getirir."""
    db = SessionLocal()
    try:
        return db.query(User).filter(User.email == email).first()
    finally:
        db.close()



def get_user_tokens(user_id: int) -> dict | None:
    """
    Kullanıcının Google OAuth token bilgilerini getirir.

    Args:
        user_id: Kullanıcının veritabanı ID'si

    Returns:
        Token bilgilerini içeren dict veya None
    """
    user = get_user_by_id(user_id)
    if not user or not user.google_tokens:
        return None

    try:
        return json.loads(user.google_tokens)
    except Exception:
        return None


def update_user_tokens(user_id: int, tokens: dict) -> bool:
    """
    Kullanıcının token bilgilerini günceller.
    Token yenilendiğinde çağrılır.

    Args:
        user_id: Kullanıcının veritabanı ID'si
        tokens : Yeni token bilgileri

    Returns:
        True → başarılı, False → hata
    """
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return False

        user.google_tokens = json.dumps(tokens)
        user.updated_at    = datetime.utcnow()
        db.commit()
        print(f"🔄 Token güncellendi: user_id={user_id}")
        return True

    except Exception as e:
        db.rollback()
        print(f"❌ Token güncelleme hatası: {e}")
        return False

    finally:
        db.close()


def get_all_users() -> list:
    """
    Tüm kullanıcıları listeler. (Admin amaçlı)

    Returns:
        User nesnelerinin listesi
    """
    db = SessionLocal()
    try:
        return db.query(User).all()
    finally:
        db.close()

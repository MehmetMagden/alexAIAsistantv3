# database/models.py
# SQLAlchemy veritabanı modelleri

import os
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# =============================================================================
# VERİTABANI BAĞLANTISI
# =============================================================================

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./alex_ai.db")

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base         = declarative_base()

# =============================================================================
# KULLANICI MODELİ
# =============================================================================

class User(Base):
    __tablename__ = "users"

    id            = Column(Integer, primary_key=True, index=True)
    google_id     = Column(String, unique=True, index=True)
    email         = Column(String, unique=True, index=True)
    name          = Column(String)
    picture       = Column(String)
    google_tokens = Column(Text)
    created_at    = Column(DateTime, default=datetime.utcnow)
    updated_at    = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<User id={self.id} email={self.email}>"

# =============================================================================
# TABLOLARI OLUŞTUR
# =============================================================================

def create_tables():
    Base.metadata.create_all(bind=engine)
    print("✅ Veritabanı tabloları hazır.")

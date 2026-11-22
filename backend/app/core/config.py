import os
from typing import List
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    APP_NAME: str = "ClaimGuard AI"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    PORT: int = 8000
    HOST: str = "0.0.0.0"
    CORS_ORIGINS: List[str] = ["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"]
    
    # Database
    DATABASE_URL: str = "sqlite:///./claimguard.db"
    
    # Security
    SECRET_KEY: str = "dev-super-secret-jwt-key-claimguard-2026-secure"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480
    
    # Storage
    UPLOAD_DIR: str = "./uploads"
    MAX_FILE_SIZE_MB: int = 25
    
    # AI / LLM
    GEMINI_API_KEY: str = ""
    
    # RAG
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    FAISS_INDEX_DIR: str = "./faiss_indexes"
    
    # OCR
    TESSERACT_CMD: str = ""

    class Config:
        env_file = ".env" if os.getenv("ENVIRONMENT") != "test" else None
        extra = "ignore"

settings = Settings()

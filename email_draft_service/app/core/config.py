import os
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    PROJECT_NAME: str = "Email Draft Generation Service"
    API_V1_STR: str = "/api/v1"
    
    # Database Settings
    DATABASE_URL: str = "sqlite:///./email_gen.db"
    
    # Custom AI API Settings (using api.xah.io)
    AI_API_URL: str = "https://api.xah.io/v1/chat/completions"
    AI_API_KEY: str | None = "sk-d57b39a5c3fc5126e98b162333376bd37c500e8c63cb0178ba38216a17ed70ad"
    AI_MODEL: str = "nhatnam201104/MiniMax-M2.7"
    
    # Security Settings
    # Comma-separated API keys, e.g. "key1,key2,key3"
    API_KEYS_RAW: str = "dev-key-12345"
    
    @property
    def API_KEYS(self) -> List[str]:
        if not self.API_KEYS_RAW:
            return []
        return [key.strip() for key in self.API_KEYS_RAW.split(",") if key.strip()]
        
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()

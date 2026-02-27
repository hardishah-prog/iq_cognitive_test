from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

    app_name: str = 'IQ Cognitive Test Backend'
    environment: str = 'development'
    log_level: str = 'INFO'

    database_url: str = Field(..., alias='DATABASE_URL')
    redis_url: str = Field(..., alias='REDIS_URL')
    groq_api_key: str = Field(..., alias='GROQ_API_KEY')
    groq_model: str = Field(default='llama-3.1-70b-versatile', alias='GROQ_MODEL')

    rate_limit_generate_per_minute: int = Field(default=5, alias='RATE_LIMIT_GENERATE_PER_MINUTE')


@lru_cache
def get_settings() -> Settings:
    return Settings()

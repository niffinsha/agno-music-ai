from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    OPENROUTER_API: str
    dev_db_url: str
    class Config:
        env_file = ".env"

settings = Settings()
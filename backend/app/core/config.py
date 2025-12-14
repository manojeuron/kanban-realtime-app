from pydantic_settings import BaseSettings
from datetime import timedelta

class Settings(BaseSettings):
    SECRET_KEY: str = "CHANGE_ME_SUPER_SECRET"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    class Config:
        env_file = ".env"

settings = Settings()

ACCESS_TOKEN_EXPIRE_DELTA = timedelta(
    minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
)

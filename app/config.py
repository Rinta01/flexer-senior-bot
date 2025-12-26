from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    bot_token: str
    database_url: str

    timezone: str = "Europe/Moscow"

    class Config:
        env_file = ".env"


settings = Settings()

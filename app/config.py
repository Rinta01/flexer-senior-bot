from pydantic_settings import BaseSettings
import logging


class Settings(BaseSettings):
    bot_token: str
    database_url: str

    timezone: str = "Europe/Moscow"

    class Config:
        env_file = ".env"


settings = Settings()  # type: ignore

# Настройка глобального логирования
logging.basicConfig(
    level=logging.INFO,  # можно поменять на DEBUG для подробного вывода
    # level=logging.DEBUG,  # можно поменять на DEBUG для подробного вывода
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

# Логгер для всего проекта
logger = logging.getLogger("flexer_bot")

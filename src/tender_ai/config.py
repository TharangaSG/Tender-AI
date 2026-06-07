import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    # Base dir handling
    base_dir: Path = Path(__file__).resolve().parent.parent.parent

    # DB Settings
    mongo_uri: str = Field("mongodb://localhost:27017", validation_alias="MONGO_URI")
    mongo_db_name: str = Field("tender_ai", validation_alias="MONGO_DB_NAME")

    # LLM Settings
    llm_provider: str = Field("groq", validation_alias="LLM_PROVIDER")
    groq_api_key: str = Field("", validation_alias="GROQ_API_KEY")

    # Scraper Settings
    download_dir: Path = Field(Path("data/raw"), validation_alias="DOWNLOAD_DIR")
    processed_dir: Path = Field(Path("data/processed"), validation_alias="PROCESSED_DIR")
    promise_max_closing_date: str | None = Field(None, validation_alias="PROMISE_MAX_CLOSING_DATE")
    uda_start_urls: list[str] = Field(
        default_factory=lambda: ["https://www.uda.gov.lk/procurement.html"], 
        validation_alias="UDA_START_URLS"
    )

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def absolute_download_dir(self) -> Path:
        path = self.download_dir
        if not path.is_absolute():
            path = self.base_dir / path
        path.mkdir(parents=True, exist_ok=True)
        return path

def get_settings() -> Settings:
    return Settings()

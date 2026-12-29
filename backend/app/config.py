"""Application settings for Kavach (strictly in-memory, privacy by design)."""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    gemini_api_key: str = ""
    sarvam_api_key: str = ""
    google_cloud_tts_api_key: str = ""
    google_genai_use_enterprise: bool = False

    kavach_reader_model: str = "gemini-3.8-flash"
    kavach_judge_model: str = "gemini-4-hydrogen"
    kavach_fast_judge_model: str = "gemini-3.8-flash"
    kavach_embedding_model: str = "gemini-embedding-001"
    kavach_tts_model: str = "gemini-omni-1.2-flash"

    # Asymmetric calibration thresholds (tuned on dev split)
    kavach_t_suspicious: float = 0.25
    kavach_t_scam: float = 0.60

    # Optional WhatsApp Cloud API & Stateless Guardian Alert settings
    whatsapp_verify_token: str = "kavach_verify_token"
    whatsapp_app_secret: str = ""
    whatsapp_access_token: str = ""
    whatsapp_phone_number_id: str = ""
    guardian_token_secret: str = "kavach-ephemeral-guardian-signing-key"

    # Optional WhatsApp Cloud API & Stateless Guardian Alert settings
    whatsapp_verify_token: str = "kavach_verify_token"
    whatsapp_app_secret: str = ""
    whatsapp_access_token: str = ""
    whatsapp_phone_number_id: str = ""
    guardian_token_secret: str = "kavach-ephemeral-guardian-signing-key"

    backend_cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.backend_cors_origins.split(",") if o.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

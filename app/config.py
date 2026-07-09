from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://iot_user:iot_password@db:5432/iot_fleet"
    db_echo: bool = False
    fuel_drop_threshold_percent: float = 10.0
    fuel_drop_window_minutes: float = 15.0


settings = Settings()

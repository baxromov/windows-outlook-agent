from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    ollama_model: str = "gpt-oss:20b-cloud"
    ollama_base_url: str = "http://localhost:11434"
    ollama_timeout: int = 120
    default_tone: str = "formal"
    max_body_length: int = 4000

    model_config = {"env_file": ".env"}


settings = Settings()

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    openai_api_key: str = ""
    prompt_model: str = "gpt-4o-mini"
    prompts_dir: str = "prompts"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()

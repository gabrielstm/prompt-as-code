from pathlib import Path
import re

import yaml
from pydantic import BaseModel

from .providers import get_provider
from .schemas import SCHEMA_REGISTRY


class PromptMiddleware:
    def __init__(self, prompts_dir: str = "prompts"):
        self._prompts_dir = Path(prompts_dir)
        self._cache: dict[str, dict] = {}

    async def executar(self, prompt_name: str, version: str, **variables) -> BaseModel:
        config = self._load_prompt(prompt_name, version)

        user_message = config["user_template"].format(**variables)

        provider = get_provider(config.get("model", "gpt-4o"))
        raw_response = await provider.complete(
            system=config["system_message"],
            user=user_message,
            temperature=config.get("temperature", 0.2),
            max_tokens=config.get("max_tokens", 1000),
        )

        json_str = self._extract_json(raw_response)
        schema_class = SCHEMA_REGISTRY[config["output_schema"]]
        return schema_class.model_validate_json(json_str)

    @staticmethod
    def _extract_json(text: str) -> str:
        """Extrai JSON mesmo quando envolvido em blocos de código markdown."""
        match = re.search(r"```(?:json)?\s*\n?(.*?)\n?\s*```", text, re.DOTALL)
        if match:
            return match.group(1).strip()
        return text.strip()

    def _load_prompt(self, name: str, version: str) -> dict:
        cache_key = f"{name}@{version}"
        if cache_key not in self._cache:
            path = self._prompts_dir / name / f"v{version}.yaml"
            if not path.exists():
                raise FileNotFoundError(f"Prompt não encontrado: {path}")
            with open(path, encoding="utf-8") as f:
                self._cache[cache_key] = yaml.safe_load(f)
        return self._cache[cache_key]

    def listar_prompts(self) -> dict[str, list[str]]:
        resultado: dict[str, list[str]] = {}
        if not self._prompts_dir.exists():
            return resultado
        for pasta in sorted(self._prompts_dir.iterdir()):
            if pasta.is_dir():
                versoes = sorted(
                    f.stem.lstrip("v")
                    for f in pasta.glob("v*.yaml")
                )
                if versoes:
                    resultado[pasta.name] = versoes
        return resultado

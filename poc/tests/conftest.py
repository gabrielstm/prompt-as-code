import json
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

from src.prompt_middleware import PromptMiddleware

GOLDEN_DATASET_DIR = Path(__file__).parent / "golden_datasets"


@pytest.fixture
def prompts_dir():
    return str(Path(__file__).parent.parent / "prompts")


@pytest.fixture
def middleware(prompts_dir):
    return PromptMiddleware(prompts_dir=prompts_dir)


@pytest.fixture
def golden_resumo_financeiro():
    path = GOLDEN_DATASET_DIR / "resumo_financeiro.json"
    with open(path, encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def golden_classificacao_ticket():
    path = GOLDEN_DATASET_DIR / "classificacao_ticket.json"
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def mock_llm_response(response_json: dict):
    return patch(
        "src.prompt_middleware.providers.openai_provider.OpenAIProvider.complete",
        new_callable=AsyncMock,
        return_value=json.dumps(response_json, ensure_ascii=False),
    )

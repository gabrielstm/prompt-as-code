from .base import LLMProvider
from .openai_provider import OpenAIProvider

_PROVIDERS: dict[str, type[LLMProvider]] = {}


def register_provider(prefix: str, provider_class: type[LLMProvider]) -> None:
    _PROVIDERS[prefix] = provider_class


def get_provider(model: str) -> LLMProvider:
    for prefix, provider_class in _PROVIDERS.items():
        if model.startswith(prefix):
            return provider_class(model=model)
    return OpenAIProvider(model=model)


register_provider("gpt", OpenAIProvider)
register_provider("o1", OpenAIProvider)
register_provider("o3", OpenAIProvider)

__all__ = ["LLMProvider", "OpenAIProvider", "get_provider", "register_provider"]

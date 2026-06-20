from abc import ABC, abstractmethod


class LLMProvider(ABC):
    def __init__(self, model: str):
        self.model = model

    @abstractmethod
    async def complete(
        self,
        system: str,
        user: str,
        temperature: float = 0.2,
        max_tokens: int = 1000,
    ) -> str: ...

import json

from src.prompt_middleware import PromptMiddleware
from src.prompt_middleware.schemas import TransacaoResumo


class FinanceiroService:
    def __init__(self, prompt_middleware: PromptMiddleware):
        self._prompts = prompt_middleware

    async def gerar_resumo(
        self, transacoes: list[dict], periodo: str, version: str = "1.2.0"
    ) -> TransacaoResumo:
        resumo = await self._prompts.executar(
            "resumo_financeiro",
            version=version,
            dados_transacao=json.dumps(transacoes, ensure_ascii=False),
            periodo=periodo,
        )
        return resumo

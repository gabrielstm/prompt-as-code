from src.prompt_middleware import PromptMiddleware
from src.prompt_middleware.schemas import ClassificacaoTicket


class TicketService:
    def __init__(self, prompt_middleware: PromptMiddleware):
        self._prompts = prompt_middleware

    async def classificar(
        self, texto_ticket: str, version: str = "1.0.0", contexto_cliente: str = ""
    ) -> ClassificacaoTicket:
        kwargs = {"texto_ticket": texto_ticket}
        if version.startswith("2"):
            kwargs["contexto_cliente"] = contexto_cliente

        resultado = await self._prompts.executar(
            "classificacao_ticket",
            version=version,
            **kwargs,
        )
        return resultado

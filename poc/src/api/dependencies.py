from functools import lru_cache

from src.config import settings
from src.prompt_middleware import PromptMiddleware
from src.services.financeiro_service import FinanceiroService
from src.services.ticket_service import TicketService


@lru_cache
def get_prompt_middleware() -> PromptMiddleware:
    return PromptMiddleware(prompts_dir=settings.prompts_dir)


def get_financeiro_service() -> FinanceiroService:
    return FinanceiroService(prompt_middleware=get_prompt_middleware())


def get_ticket_service() -> TicketService:
    return TicketService(prompt_middleware=get_prompt_middleware())

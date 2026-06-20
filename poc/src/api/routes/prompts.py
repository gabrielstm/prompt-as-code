from fastapi import APIRouter, Depends

from src.api.dependencies import get_prompt_middleware
from src.prompt_middleware import PromptMiddleware

router = APIRouter(prefix="/prompts", tags=["prompts"])


@router.get("/")
def listar_prompts(
    middleware: PromptMiddleware = Depends(get_prompt_middleware),
):
    return middleware.listar_prompts()

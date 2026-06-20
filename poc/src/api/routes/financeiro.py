from fastapi import APIRouter, Depends
from pydantic import BaseModel

from src.api.dependencies import get_financeiro_service
from src.services.financeiro_service import FinanceiroService

router = APIRouter(prefix="/financeiro", tags=["financeiro"])


class ResumoRequest(BaseModel):
    transacoes: list[dict]
    periodo: str
    version: str = "1.2.0"


@router.post("/resumo")
async def gerar_resumo(
    body: ResumoRequest,
    service: FinanceiroService = Depends(get_financeiro_service),
):
    resultado = await service.gerar_resumo(
        transacoes=body.transacoes,
        periodo=body.periodo,
        version=body.version,
    )
    return resultado.model_dump()

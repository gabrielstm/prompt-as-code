from fastapi import APIRouter, Depends
from pydantic import BaseModel

from src.api.dependencies import get_ticket_service
from src.services.ticket_service import TicketService

router = APIRouter(prefix="/tickets", tags=["tickets"])


class ClassificarRequest(BaseModel):
    texto_ticket: str
    version: str = "1.0.0"
    contexto_cliente: str = ""


@router.post("/classificar")
async def classificar_ticket(
    body: ClassificarRequest,
    service: TicketService = Depends(get_ticket_service),
):
    resultado = await service.classificar(
        texto_ticket=body.texto_ticket,
        version=body.version,
        contexto_cliente=body.contexto_cliente,
    )
    return resultado.model_dump()

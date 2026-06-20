from pydantic import BaseModel


class TransacaoResumo(BaseModel):
    total: float
    moeda: str
    quantidade_transacoes: int
    tipo_predominante: str
    periodo: str
    observacoes: str


class ClassificacaoTicket(BaseModel):
    categoria: str
    prioridade: str
    departamento: str
    resumo: str


SCHEMA_REGISTRY: dict[str, type[BaseModel]] = {
    "TransacaoResumo": TransacaoResumo,
    "ClassificacaoTicket": ClassificacaoTicket,
}

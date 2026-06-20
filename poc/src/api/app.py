from fastapi import FastAPI

from src.api.routes import financeiro, prompts, tickets

app = FastAPI(
    title="Prompt Middleware POC",
    version="1.0.0",
    description="POC: Engenharia de Prompt como Camada de Middleware",
)

app.include_router(financeiro.router, prefix="/api/v1")
app.include_router(tickets.router, prefix="/api/v1")
app.include_router(prompts.router, prefix="/api/v1")


@app.get("/health")
def health():
    return {"status": "ok"}

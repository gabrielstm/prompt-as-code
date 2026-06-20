import json

import pytest

from src.prompt_middleware.schemas import ClassificacaoTicket
from tests.conftest import mock_llm_response


@pytest.mark.prompt_syntax
class TestClassificacaoTicketSyntax:
    async def test_retorna_schema_valido(self, middleware, golden_classificacao_ticket):
        caso = golden_classificacao_ticket[0]
        expected = caso["expected"]

        fake_response = {
            "categoria": expected["categoria"],
            "prioridade": expected["prioridade"],
            "departamento": expected["departamento"],
            "resumo": "Sistema de pagamentos fora do ar com impacto em vendas",
        }

        with mock_llm_response(fake_response):
            resultado = await middleware.executar(
                "classificacao_ticket",
                version="1.0.0",
                texto_ticket=caso["input"]["texto_ticket"],
            )

        assert isinstance(resultado, ClassificacaoTicket)
        assert resultado.categoria == expected["categoria"]
        assert resultado.prioridade == expected["prioridade"]
        assert resultado.departamento == expected["departamento"]

    async def test_todos_os_casos_golden_dataset(self, middleware, golden_classificacao_ticket):
        for caso in golden_classificacao_ticket:
            expected = caso["expected"]
            fake_response = {
                "categoria": expected["categoria"],
                "prioridade": expected["prioridade"],
                "departamento": expected["departamento"],
                "resumo": "Resumo do ticket",
            }

            with mock_llm_response(fake_response):
                resultado = await middleware.executar(
                    "classificacao_ticket",
                    version="1.0.0",
                    texto_ticket=caso["input"]["texto_ticket"],
                )

            assert resultado.categoria == expected["categoria"], f"Falha no {caso['id']}"
            assert resultado.prioridade == expected["prioridade"], f"Falha no {caso['id']}"


@pytest.mark.prompt_semantic
class TestClassificacaoTicketSemantic:
    """Testes semânticos usando LLM-as-a-judge com rubrica de avaliação."""

    async def _julgar(self, middleware, resultado, caso) -> str:
        """Usa um LLM como juiz para avaliar se a classificação é coerente."""
        rubrica = (
            "Avalie se a classificação do ticket abaixo é coerente com o texto original.\n"
            "Regras de avaliação:\n"
        )
        for regra in caso["expected"].get("regras_semanticas", []):
            rubrica += f"- {regra}\n"

        rubrica += (
            "\nResponda APENAS 'PASS' se a classificação é razoável e coerente "
            "com as regras acima, ou 'FAIL' seguido de uma justificativa curta."
        )

        from openai import AsyncOpenAI
        from src.config import settings

        client = AsyncOpenAI(api_key=settings.openai_api_key)
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "Você é um avaliador rigoroso de classificações."},
                {"role": "user", "content": (
                    f"{rubrica}\n\n"
                    f"Ticket original: {caso['input']['texto_ticket']}\n\n"
                    f"Classificação gerada: {json.dumps(resultado.model_dump(), ensure_ascii=False)}"
                )},
            ],
            temperature=0.0,
            max_tokens=100,
        )
        return response.choices[0].message.content.strip()

    async def test_incidente_critico_classificado_corretamente(
        self, middleware, golden_classificacao_ticket
    ):
        caso = golden_classificacao_ticket[0]

        resultado = await middleware.executar(
            "classificacao_ticket",
            version="1.0.0",
            texto_ticket=caso["input"]["texto_ticket"],
        )

        assert resultado.categoria in ["bug", "feature_request", "duvida", "incidente"]
        assert resultado.prioridade in ["baixa", "media", "alta", "critica"]

        veredicto = await self._julgar(middleware, resultado, caso)
        assert veredicto.startswith("PASS"), (
            f"Juiz reprovou a classificação: {veredicto}"
        )

    async def test_duvida_classificada_coerentemente(
        self, middleware, golden_classificacao_ticket
    ):
        caso = golden_classificacao_ticket[1]

        resultado = await middleware.executar(
            "classificacao_ticket",
            version="1.0.0",
            texto_ticket=caso["input"]["texto_ticket"],
        )

        assert resultado.categoria in ["bug", "feature_request", "duvida", "incidente"]
        assert resultado.prioridade in ["baixa", "media", "alta", "critica"]

        veredicto = await self._julgar(middleware, resultado, caso)
        assert veredicto.startswith("PASS"), (
            f"Juiz reprovou a classificação: {veredicto}"
        )

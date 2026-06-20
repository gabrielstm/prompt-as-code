import json

import pytest

from src.prompt_middleware.schemas import TransacaoResumo
from tests.conftest import mock_llm_response


@pytest.mark.prompt_syntax
class TestResumoFinanceiroSyntax:
    async def test_retorna_schema_valido(self, middleware, golden_resumo_financeiro):
        caso = golden_resumo_financeiro[0]
        expected = caso["expected"]

        fake_response = {
            "total": expected["total"],
            "moeda": expected["moeda"],
            "quantidade_transacoes": expected["quantidade_transacoes"],
            "tipo_predominante": expected["tipo_predominante"],
            "periodo": expected["periodo"],
            "observacoes": "Transações predominantemente via PIX",
        }

        with mock_llm_response(fake_response):
            resultado = await middleware.executar(
                "resumo_financeiro",
                version="1.2.0",
                dados_transacao=json.dumps(caso["input"]["dados_transacao"]),
                periodo=caso["input"]["periodo"],
            )

        assert isinstance(resultado, TransacaoResumo)
        assert resultado.total == expected["total"]
        assert resultado.moeda == expected["moeda"]
        assert resultado.quantidade_transacoes == expected["quantidade_transacoes"]
        assert resultado.tipo_predominante == expected["tipo_predominante"]

    async def test_rejeita_json_invalido(self, middleware):
        fake_response = {"campo_errado": "valor"}

        with pytest.raises(ValueError), mock_llm_response(fake_response):
            await middleware.executar(
                "resumo_financeiro",
                version="1.2.0",
                dados_transacao="[]",
                periodo="2025-01",
            )

    async def test_todos_os_casos_golden_dataset(self, middleware, golden_resumo_financeiro):
        for caso in golden_resumo_financeiro:
            expected = caso["expected"]
            fake_response = {
                "total": expected["total"],
                "moeda": expected["moeda"],
                "quantidade_transacoes": expected["quantidade_transacoes"],
                "tipo_predominante": expected["tipo_predominante"],
                "periodo": expected["periodo"],
                "observacoes": "Resumo gerado com sucesso",
            }

            with mock_llm_response(fake_response):
                resultado = await middleware.executar(
                    "resumo_financeiro",
                    version="1.2.0",
                    dados_transacao=json.dumps(caso["input"]["dados_transacao"]),
                    periodo=caso["input"]["periodo"],
                )

            assert resultado.total == expected["total"], f"Falha no {caso['id']}"
            assert resultado.moeda == expected["moeda"], f"Falha no {caso['id']}"

    async def test_prompt_file_not_found(self, middleware):
        with pytest.raises(FileNotFoundError):
            await middleware.executar(
                "resumo_financeiro",
                version="99.99.99",
                dados_transacao="[]",
                periodo="2025-01",
            )


@pytest.mark.prompt_semantic
class TestResumoFinanceiroSemantic:
    """Testes semânticos: validações determinísticas de campos numéricos
    combinadas com LLM-as-a-judge para regras de negócio."""

    async def _julgar_alucinacao(self, resultado, caso) -> str:
        """Usa um LLM como juiz para verificar se houve alucinação qualitativa."""
        from openai import AsyncOpenAI
        from src.config import settings

        rubrica = (
            "Avalie QUALITATIVAMENTE se o resumo financeiro abaixo é coerente.\n"
            "NÃO verifique cálculos numéricos (isso já foi validado por código).\n"
            "Foque APENAS nos seguintes critérios qualitativos:\n"
        )
        for regra in caso["expected"].get("regras_semanticas", []):
            rubrica += f"- {regra}\n"

        rubrica += (
            "\nResponda APENAS 'PASS' se o resumo é factual e não inventa informações, "
            "ou 'FAIL' seguido de uma justificativa curta."
        )

        client = AsyncOpenAI(api_key=settings.openai_api_key)
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "Você é um auditor que avalia apenas aspectos qualitativos. Ignore verificações numéricas."},
                {"role": "user", "content": (
                    f"{rubrica}\n\n"
                    f"Dados de entrada: {json.dumps(caso['input']['dados_transacao'])}\n"
                    f"Período: {caso['input']['periodo']}\n\n"
                    f"Resumo gerado: {json.dumps(resultado.model_dump(), ensure_ascii=False)}"
                )},
            ],
            temperature=0.0,
            max_tokens=100,
        )
        return response.choices[0].message.content.strip()

    async def test_nao_alucina_valores(self, middleware, golden_resumo_financeiro):
        caso = golden_resumo_financeiro[0]

        resultado = await middleware.executar(
            "resumo_financeiro",
            version="1.2.0",
            dados_transacao=json.dumps(caso["input"]["dados_transacao"]),
            periodo=caso["input"]["periodo"],
        )

        assert abs(resultado.total - caso["expected"]["total"]) < 0.01, (
            f"Total incorreto: esperado {caso['expected']['total']}, obtido {resultado.total}"
        )
        assert resultado.moeda == caso["expected"]["moeda"]
        assert resultado.quantidade_transacoes == caso["expected"]["quantidade_transacoes"]

        veredicto = await self._julgar_alucinacao(resultado, caso)
        assert veredicto.startswith("PASS"), (
            f"Juiz detectou alucinação: {veredicto}"
        )

    async def test_tipo_predominante_correto(self, middleware, golden_resumo_financeiro):
        for caso in golden_resumo_financeiro:
            resultado = await middleware.executar(
                "resumo_financeiro",
                version="1.2.0",
                dados_transacao=json.dumps(caso["input"]["dados_transacao"]),
                periodo=caso["input"]["periodo"],
            )

            assert resultado.tipo_predominante == caso["expected"]["tipo_predominante"], (
                f"Falha no {caso['id']}: esperado {caso['expected']['tipo_predominante']}, "
                f"obtido {resultado.tipo_predominante}"
            )

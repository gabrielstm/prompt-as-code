# Prompt Middleware POC

Proof of Concept da arquitetura **Engenharia de Prompt como Camada de Middleware** — versionamento, testes e deploy de prompts como código.

## Requisitos

- Python 3.12+
- Chave de API da OpenAI (para testes semânticos e execução real)

## Estrutura do Projeto

```
poc/
├── src/
│   ├── api/                        # FastAPI (rotas, dependências)
│   ├── services/                   # Lógica de negócio (desacoplada do LLM)
│   └── prompt_middleware/          # Camada de middleware (engine, schemas, providers)
├── prompts/                        # Prompts versionados (YAML + SemVer)
│   ├── resumo_financeiro/
│   │   ├── v1.0.0.yaml
│   │   ├── v1.1.0.yaml
│   │   └── v1.2.0.yaml
│   └── classificacao_ticket/
│       ├── v1.0.0.yaml
│       └── v2.0.0.yaml
├── tests/
│   ├── golden_datasets/            # Casos de teste fixos (verdade)
│   └── test_prompts/               # Testes híbridos (sintáticos + semânticos)
├── scripts/
│   └── prompt_diff_report.py       # Relatório de diff semântico
```

> Neste repositório o POC fica dentro da pasta `poc/`, então o workflow do GitHub Actions precisa ficar na raiz: `../.github/workflows/prompt-ci.yml`. O arquivo usa `working-directory: poc` e caminhos prefixados com `poc/` para ser descoberto pelo GitHub.

## Instalação

```bash
cd poc

python -m venv .venv

# Windows
.venv\Scripts\activate

# Linux/macOS
source .venv/bin/activate

pip install -e ".[dev]"
```

## Configuração

Copie o arquivo de exemplo e preencha sua chave:

```bash
cp .env.example .env
```

Edite o `.env`:

```
OPENAI_API_KEY=sk-sua-chave-aqui
PROMPT_MODEL=gpt-4o-mini
```

## Executando a API

```bash
uvicorn src.api.app:app --reload
```

A API estará disponível em `http://localhost:8000`.

### Endpoints

| Método | Rota | Descrição |
|--------|------|-----------|
| GET | `/health` | Health check |
| GET | `/api/v1/prompts/` | Lista prompts e versões disponíveis |
| POST | `/api/v1/financeiro/resumo` | Gera resumo financeiro via LLM |
| POST | `/api/v1/tickets/classificar` | Classifica ticket de suporte via LLM |

### Exemplo de uso

```bash
curl -X POST http://localhost:8000/api/v1/financeiro/resumo \
  -H "Content-Type: application/json" \
  -d '{
    "transacoes": [
      {"valor": 1500.00, "tipo": "PIX", "moeda": "BRL"},
      {"valor": 2300.50, "tipo": "PIX", "moeda": "BRL"}
    ],
    "periodo": "2025-01",
    "version": "1.2.0"
  }'
```

```bash
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/financeiro/resumo" -Method Post -Headers @{"Content-Type"="application/json"} -Body $body
```

```bash
curl -X POST http://localhost:8000/api/v1/tickets/classificar \
  -H "Content-Type: application/json" \
  -d '{
    "texto_ticket": "O sistema de pagamentos caiu e nenhum cliente consegue finalizar compras.",
    "version": "1.0.0"
  }'
```

```bash
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/tickets/classificar" -Method Post -Headers @{"Content-Type"="application/json"} -Body $body
```

## Testes

### Testes sintáticos (sem API key, mockados)

```bash
python -m pytest tests/ -m prompt_syntax -v
```

### Testes semânticos (requer OPENAI_API_KEY)

```bash
python -m pytest tests/ -m prompt_semantic -v
```

### Todos os testes

```bash
python -m pytest tests/ -v
```

## Relatório de Diff Semântico

Compara saídas entre versões de um prompt usando o Golden Dataset:

```bash
python scripts/prompt_diff_report.py prompts/resumo_financeiro/v1.2.0.yaml
```

## Pipeline CI/CD

O workflow `../.github/workflows/prompt-ci.yml` roda em pull requests e em pushes para `main` quando houver mudanças nos prompts, testes de prompts, datasets, middleware ou no próprio workflow.

Ele executa:

1. Instalação do pacote com dependências de desenvolvimento.
2. Testes sintáticos mockados (`prompt_syntax`).
3. Validação explícita do secret `OPENAI_API_KEY`.
4. Testes semânticos reais com LLM-as-a-judge (`prompt_semantic`).
5. Relatório de diff semântico para prompts alterados.
6. Comentário automático no PR com o relatório de diff.

Este POC implementa o gate de deploy dos prompts como código. Para um deploy real de API ou infraestrutura, adicione ao workflow um job específico do seu provedor cloud após `prompt-tests` passar.

## Versionamento de Prompts (SemVer)

| Tipo | Quando usar | Exemplo |
|------|-------------|---------|
| **Patch** (v1.0.1) | Correção de typos, ajustes de tom | Trocar "forneça" por "apresente" |
| **Minor** (v1.1.0) | Novas instruções, regras adicionais | Adicionar regra anti-alucinação |
| **Major** (v2.0.0) | Mudança na estrutura de entrada/saída | Novo campo obrigatório no schema |

## Tecnologias

| Dependência | Versão | Propósito |
|-------------|--------|-----------|
| Python | 3.12+ | Runtime |
| FastAPI | 0.115+ | API HTTP |
| Pydantic | 2.9+ | Validação de schemas |
| OpenAI SDK | 1.50+ | Provider LLM |
| PyYAML | 6.0+ | Parsing de prompts |
| pytest | 8.3+ | Framework de testes |
| httpx | 0.27+ | Client HTTP para testes |

## Arquitetura

```
┌─────────────┐     ┌──────────────────┐     ┌─────────────────┐
│   FastAPI    │────▶│     Services     │────▶│PromptMiddleware │
│   (Rotas)   │     │ (Lógica Negócio) │     │    (Engine)     │
└─────────────┘     └──────────────────┘     └────────┬────────┘
                                                       │
                                              ┌────────▼────────┐
                                              │   YAML Prompts  │
                                              │  (Versionados)  │
                                              └────────┬────────┘
                                                       │
                                              ┌────────▼────────┐
                                              │    Providers    │
                                              │ (OpenAI, etc.)  │
                                              └────────┬────────┘
                                                       │
                                              ┌────────▼────────┐
                                              │  Pydantic Schema│
                                              │  (Validação)    │
                                              └─────────────────┘
```

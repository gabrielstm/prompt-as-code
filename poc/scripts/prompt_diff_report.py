import asyncio
import json
import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.prompt_middleware import PromptMiddleware

GOLDEN_DIR = PROJECT_ROOT / "tests" / "golden_datasets"
SEMVER_PATTERN = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")


async def run_prompt(middleware: PromptMiddleware, prompt_name: str, version: str, caso: dict):
    try:
        kwargs = {}
        if prompt_name == "resumo_financeiro":
            kwargs["dados_transacao"] = json.dumps(caso["input"]["dados_transacao"])
            kwargs["periodo"] = caso["input"]["periodo"]
        elif prompt_name == "classificacao_ticket":
            kwargs["texto_ticket"] = caso["input"]["texto_ticket"]
            if "contexto_cliente" in caso["input"]:
                kwargs["contexto_cliente"] = caso["input"]["contexto_cliente"]

        resultado = await middleware.executar(prompt_name, version=version, **kwargs)
        return resultado.model_dump()
    except Exception as e:
        return {"error": str(e)}


def find_previous_version(prompts_dir: Path, prompt_name: str, current_version: str) -> str | None:
    pasta = prompts_dir / prompt_name
    versoes = sorted(
        (
            (parsed_version, version)
            for prompt_file in pasta.glob("v*.yaml")
            if (parsed_version := parse_semver(prompt_file.stem.removeprefix("v"))) is not None
            for version in [prompt_file.stem.removeprefix("v")]
        ),
        key=lambda item: item[0],
    )
    ordered_versions = [version for _, version in versoes]
    try:
        current_index = ordered_versions.index(current_version)
        if current_index > 0:
            return ordered_versions[current_index - 1]
    except ValueError:
        pass
    return None


def parse_semver(version: str) -> tuple[int, int, int] | None:
    match = SEMVER_PATTERN.match(version)
    if not match:
        return None
    return tuple(int(part) for part in match.groups())


def compute_similarity(result_a: dict, result_b: dict) -> tuple[float, list[str]]:
    if "error" in result_a or "error" in result_b:
        motivos = []
        if "error" in result_a:
            motivos.append(f"Erro na versão anterior: {result_a['error']}")
        if "error" in result_b:
            motivos.append(f"Erro na versão nova: {result_b['error']}")
        return 0.0, motivos

    FREE_TEXT_FIELDS = {"observacoes", "resumo"}

    comparable_keys = [
        key for key in result_a
        if key in result_b and key not in FREE_TEXT_FIELDS
    ]

    if not comparable_keys:
        return 0.0, ["Nenhum campo comparável encontrado"]

    divergencias = []
    matches = 0
    for key in comparable_keys:
        if _values_match(result_a[key], result_b[key]):
            matches += 1
        else:
            divergencias.append(
                f"Campo '{key}' mudou: {result_a[key]!r} -> {result_b[key]!r}"
            )

    score = matches / len(comparable_keys)
    return score, divergencias


def _values_match(value_a, value_b) -> bool:
    """Compara valores com tolerância para floats."""
    if isinstance(value_a, float) and isinstance(value_b, float):
        return abs(value_a - value_b) < 0.01
    return value_a == value_b


async def generate_report(changed_files: list[str]) -> bool:
    """Gera relatório de diff. Retorna True se todos passaram, False se há regressão."""
    prompts_dir = PROJECT_ROOT / "prompts"
    middleware = PromptMiddleware(prompts_dir=str(prompts_dir))

    parsed_changes: dict[str, str] = {}
    for changed_file in changed_files:
        path = Path(changed_file)
        if path.suffix.lower() not in {".yaml", ".yml"}:
            continue

        parts = path.parts
        try:
            prompt_index = parts.index("prompts")
            prompt_name = parts[prompt_index + 1]
        except (ValueError, IndexError):
            continue

        version = path.stem.removeprefix("v")
        parsed_changes[prompt_name] = version

    if not parsed_changes:
        print("\nNenhum prompt YAML alterado para comparar.")
        return True

    all_passed = True

    for prompt_name, new_version in parsed_changes.items():
        prev_version = find_previous_version(prompts_dir, prompt_name, new_version)
        if not prev_version:
            print(f"\n{'='*60}")
            print(f"Prompt: {prompt_name} (v{new_version}) - NOVA VERSÃO INICIAL")
            print(f"{'='*60}")
            continue

        golden_file = GOLDEN_DIR / f"{prompt_name}.json"
        if not golden_file.exists():
            print(f"\n[WARN] Golden dataset não encontrado para: {prompt_name}")
            continue

        with open(golden_file, encoding="utf-8") as dataset_file:
            dataset = json.load(dataset_file)

        print(f"\nPrompt Diff Report: {prompt_name} (v{prev_version} -> v{new_version})")
        print("-" * 60)

        scores = []
        syntax_pass = 0
        semantic_pass = 0
        total = len(dataset)

        for caso in dataset:
            result_old = await run_prompt(middleware, prompt_name, prev_version, caso)
            result_new = await run_prompt(middleware, prompt_name, new_version, caso)

            if "error" not in result_new:
                syntax_pass += 1

            score, divergencias = compute_similarity(result_old, result_new)

            # Avaliação semântica: sem erros e score acima do limiar
            semantic_ok = "error" not in result_new and score >= 0.85
            if semantic_ok:
                semantic_pass += 1

            scores.append({
                "id": caso["id"],
                "score": score,
                "old": result_old,
                "new": result_new,
                "divergencias": divergencias,
            })

        avg_score = sum(s["score"] for s in scores) / len(scores) if scores else 0.0
        threshold = 0.85
        status = "PASS" if avg_score >= threshold else "REVIEW"

        if status == "REVIEW":
            all_passed = False

        print(f"  Casos testados:          {total}/{total}")
        print(f"  Similaridade média:      {avg_score:.2f} (threshold: {threshold}) {status}")
        syntax_status = "PASS" if syntax_pass == total else "FAIL"
        print(f"  Testes sintáticos:       {syntax_pass}/{total} {syntax_status}")

        review_count = total - semantic_pass
        if review_count > 0:
            print(f"  Testes semânticos:       {semantic_pass}/{total} PASS, {review_count} REVIEW")
        else:
            print(f"  Testes semânticos:       {semantic_pass}/{total} PASS")

        low_scores = [s for s in scores if s["score"] < threshold]
        if low_scores:
            print()
            for s in low_scores:
                print(f"  Caso {s['id']}:")
                print(f"      Score: {s['score']:.2f}")
                if s["divergencias"]:
                    print(f"      Motivo: {'; '.join(s['divergencias'])}")

        print("-" * 60)

    return all_passed


def main():
    if len(sys.argv) < 2:
        print("Uso: python scripts/prompt_diff_report.py <arquivo1> [arquivo2] ...")
        sys.exit(1)

    changed_files = sys.argv[1:]
    all_passed = asyncio.run(generate_report(changed_files))

    if not all_passed:
        print("\n⚠ Regressões detectadas. Revise os casos acima antes do merge.")
        sys.exit(2)


if __name__ == "__main__":
    main()

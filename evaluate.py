"""Avalia as soluções em solutions/ com o checker OFICIAL e compara com as referências.

Gera results/resultados.csv com: dataset, instância, factibilidade, objetivo,
referência (best_objectives.csv) e porcentagem da referência atingida.

Exemplos:
    python evaluate.py
    python evaluate.py --dataset a
"""

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
from checker import WaveOrderPicking  # noqa: E402  (checker oficial, sem alterações)

INSTANCES_DIR = ROOT / "data" / "instances"
REFERENCE_FILE = ROOT / "data" / "best_objectives.csv"
DATASETS = ["a", "b", "x"]


def parse_args() -> argparse.Namespace:
    """Lê os argumentos da linha de comando.

    Returns:
        Argumentos já validados.
    """
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dataset", choices=DATASETS, help="omita para avaliar todos")
    parser.add_argument("--solutions", type=Path, default=ROOT / "solutions")
    parser.add_argument("--out", type=Path, default=ROOT / "results" / "resultados.csv")
    return parser.parse_args()


def load_reference() -> dict[tuple[str, str], float]:
    """Lê os melhores objetivos conhecidos do desafio.

    Returns:
        Dicionário {(dataset, nome_da_instância): melhor objetivo}.
    """
    with REFERENCE_FILE.open() as f:
        return {(r["dataset"], Path(r["instance"]).stem): float(r["best_objective"]) for r in csv.DictReader(f)}


def check_solution(instance_file: Path, solution_file: Path) -> tuple[bool, float]:
    """Valida uma solução com o checker oficial.

    Args:
        instance_file: arquivo da instância.
        solution_file: arquivo da solução.

    Returns:
        (factível, objetivo); objetivo 0 se infactível. Solução sem corredores
        conta como infactível (no checker ela causaria divisão por zero).
    """
    checker = WaveOrderPicking()
    checker.read_input(str(instance_file))
    orders, aisles = checker.read_output(str(solution_file))
    feasible = bool(aisles) and checker.is_solution_feasible(orders, aisles)
    objective = checker.compute_objective_function(orders, aisles) if feasible else 0.0
    return feasible, objective


def evaluate(datasets: list[str], solutions_dir: Path) -> list[dict]:
    """Avalia todas as instâncias dos datasets pedidos.

    Args:
        datasets: datasets a avaliar.
        solutions_dir: pasta com as soluções, organizada por dataset.

    Returns:
        Uma linha por instância; sem solução ou infactível conta 0% da referência.
    """
    reference = load_reference()
    rows = []
    for dataset in datasets:
        for instance_file in sorted((INSTANCES_DIR / dataset).glob("*.txt")):
            name = instance_file.stem
            ref = reference[(dataset, name)]
            solution_file = solutions_dir / dataset / f"{name}.txt"
            if solution_file.exists():
                feasible, objective = check_solution(instance_file, solution_file)
                status = "sim" if feasible else "NÃO"
            else:
                status, objective = "sem solução", 0.0
            rows.append(
                {
                    "dataset": dataset,
                    "instance": name,
                    "feasible": status,
                    "objective": round(objective, 4),
                    "reference": round(ref, 4),
                    "pct_of_reference": round(100 * objective / ref, 2),
                }
            )
    return rows


def summarize(rows: list[dict]) -> dict[str, dict]:
    """Calcula estatísticas agregadas por dataset.

    Args:
        rows: linhas devolvidas por `evaluate`.

    Returns:
        Dicionário {dataset: {"mean_pct": float, "sum_objective": float, "sum_reference": float, "count": int}}.
    """
    summary: dict[str, dict] = {}
    datasets = sorted({r["dataset"] for r in rows})
    for dataset in datasets:
        ds_rows = [r for r in rows if r["dataset"] == dataset]
        count = len(ds_rows)
        mean_pct = sum(r["pct_of_reference"] for r in ds_rows) / count if count else 0.0
        sum_obj = sum(r["objective"] for r in ds_rows)
        sum_ref = sum(r["reference"] for r in ds_rows)
        summary[dataset] = {
            "mean_pct": round(mean_pct, 2),
            "sum_objective": round(sum_obj, 4),
            "sum_reference": round(sum_ref, 4),
            "count": count,
        }
    return summary


def print_report(rows: list[dict], datasets: list[str]) -> None:
    """Imprime a tabela por instância e o resumo por dataset.

    Args:
        rows: linhas devolvidas por `evaluate`.
        datasets: datasets avaliados.
    """
    print(f"{'instância':<17}{'factível':>12}{'objetivo':>12}{'referência':>12}{'% ref':>9}")
    for r in rows:
        print(
            f"{r['dataset']}/{r['instance']:<15}{r['feasible']:>12}{r['objective']:>12}"
            f"{r['reference']:>12}{r['pct_of_reference']:>9}"
        )

    summary = summarize(rows)
    print("\nResumo por dataset (sem solução ou infactível conta 0):")
    for dataset in datasets:
        if dataset in summary:
            s = summary[dataset]
            print(
                f"  dataset {dataset}: média={s['mean_pct']:6.2f}%  "
                f"soma_obj={s['sum_objective']:10.2f} / soma_ref={s['sum_reference']:10.2f}  "
                f"({s['count']} instâncias)"
            )


def main() -> None:
    """Avalia as soluções, imprime o relatório e grava o CSV."""
    args = parse_args()
    datasets = [args.dataset] if args.dataset else DATASETS
    rows = evaluate(datasets, args.solutions)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    print_report(rows, datasets)
    print(f"\nCSV salvo em {args.out}")


if __name__ == "__main__":
    main()

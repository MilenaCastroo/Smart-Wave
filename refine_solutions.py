"""Refina soluções existentes com PLI, sem mudar seus corredores.

Usa a mesma regra do `--keep-best` do `solve.py`: só grava quando a solução
refinada é factível e melhor, e atualiza a linha da instância em
`solutions/tempos.csv`, somando o tempo do refinamento ao da execução que gerou
a solução.

Exemplo:
    python refine_solutions.py --dataset a --time-limit 30
"""

import argparse
import csv
import time
from pathlib import Path

from solve import TIMES_FILE, record_time
from wop import Instance, Solution
from wop.refine import refine

ROOT = Path(__file__).resolve().parent
INSTANCES_DIR = ROOT / "data" / "instances"
SOLUTIONS_DIR = ROOT / "solutions"
TIMES_PATH = SOLUTIONS_DIR / TIMES_FILE
REFINE_TAG = "refine"


def parse_args() -> argparse.Namespace:
    """Lê os argumentos da linha de comando.

    Returns:
        Argumentos já validados.
    """
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dataset", choices=["a", "b", "x"], help="omita para refinar os três datasets")
    parser.add_argument("--time-limit", type=float, default=30.0, help="segundos por solução (padrão: 30)")
    return parser.parse_args()


def refine_dataset(dataset: str, time_limit: float) -> tuple[int, int]:
    """Refina os arquivos de um dataset e grava somente melhorias factíveis.

    Args:
        dataset: nome do dataset, `a`, `b` ou `x`.
        time_limit: tempo máximo por solução, em segundos.

    Returns:
        Par `(quantidade processada, quantidade melhorada)`.
    """
    processed = 0
    improved = 0
    for solution_file in sorted((SOLUTIONS_DIR / dataset).glob("*.txt")):
        instance_file = INSTANCES_DIR / dataset / solution_file.name
        if not instance_file.exists():
            print(f"{dataset}/{solution_file.stem}: instância não encontrada")
            continue

        inst = Instance.from_file(instance_file)
        original = Solution.from_file(solution_file)
        start = time.perf_counter()
        refined = refine(inst, original, time_limit)
        elapsed = time.perf_counter() - start
        processed += 1

        if refined.is_feasible(inst) and refined.objective(inst) > original.objective(inst):
            refined.write(solution_file)
            record_time(TIMES_PATH, times_row(dataset, inst, refined, time_limit, elapsed))
            improved += 1
            print(
                f"{dataset}/{inst.name}: {original.objective(inst):.4f} -> "
                f"{refined.objective(inst):.4f}"
            )
        else:
            print(f"{dataset}/{inst.name}: mantida {original.objective(inst):.4f}")
    return processed, improved


def times_row(dataset: str, inst: Instance, refined: Solution, time_limit: float, elapsed: float) -> dict:
    """Monta a linha de `tempos.csv` da solução refinada.

    A solução refinada herda os corredores da execução anterior, então o tempo
    que a gerou é o dessa execução mais o do refinamento. O solver vira, por
    exemplo, `ils+refine`; sem linha anterior, fica só `refine`.

    Args:
        dataset: nome do dataset, `a`, `b` ou `x`.
        inst: instância refinada.
        refined: solução refinada que foi gravada.
        time_limit: limite de tempo dado ao refinamento, em segundos.
        elapsed: tempo usado pelo refinamento, em segundos.

    Returns:
        Valores das colunas de `TIMES_FIELDS` do `solve.py`.
    """
    previous = {}
    if TIMES_PATH.exists():
        with TIMES_PATH.open(newline="", encoding="utf-8") as f:
            previous = next((r for r in csv.DictReader(f) if (r["dataset"], r["instance"]) == (dataset, inst.name)), {})

    solver = previous.get("solver", "")
    if not solver.endswith(REFINE_TAG):
        solver = f"{solver}+{REFINE_TAG}" if solver else REFINE_TAG
    return {
        "dataset": dataset,
        "instance": inst.name,
        "solver": solver,
        "seed": previous.get("seed", ""),
        "time_limit": float(previous.get("time_limit", 0)) + time_limit,
        "elapsed": round(float(previous.get("elapsed", 0)) + elapsed, 2),
        "objective": round(refined.objective(inst), 4),
    }


def main() -> None:
    """Refina os datasets pedidos e imprime o total de melhorias."""
    args = parse_args()
    datasets = [args.dataset] if args.dataset else ["a", "b", "x"]
    processed = 0
    improved = 0
    for dataset in datasets:
        dataset_processed, dataset_improved = refine_dataset(dataset, args.time_limit)
        processed += dataset_processed
        improved += dataset_improved
    print(f"Processadas: {processed}; melhoradas: {improved}")


if __name__ == "__main__":
    main()

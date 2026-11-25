"""Refina soluções existentes com PLI, sem mudar seus corredores.

Exemplo:
    python refine_solutions.py --dataset a --time-limit 30
"""

import argparse
from pathlib import Path

from wop import Instance, Solution
from wop.refine import refine

ROOT = Path(__file__).resolve().parent
INSTANCES_DIR = ROOT / "data" / "instances"
SOLUTIONS_DIR = ROOT / "solutions"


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
        refined = refine(inst, original, time_limit)
        processed += 1

        if refined.is_feasible(inst) and refined.objective(inst) > original.objective(inst):
            refined.write(solution_file)
            improved += 1
            print(
                f"{dataset}/{inst.name}: {original.objective(inst):.4f} -> "
                f"{refined.objective(inst):.4f}"
            )
        else:
            print(f"{dataset}/{inst.name}: mantida {original.objective(inst):.4f}")
    return processed, improved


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

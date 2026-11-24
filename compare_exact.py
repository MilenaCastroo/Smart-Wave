"""Compara o ILS com o PLI (Dinkelbach com HiGHS) usando o mesmo limite de tempo.

Roda os dois solvers em cada instância, um depois do outro, com o mesmo
`--time-limit`, e imprime a tabela: objetivo de cada um, tempo real usado, se
o PLI provou o ótimo e a referência (melhor conhecido). A tabela também é
gravada em `results/comparacao_exata.csv`, linha a linha, para não perder o
progresso de rodadas longas.

Por padrão usa o dataset a e b/instance_0001, b/instance_0007 e b/instance_0015.

Exemplos:
    python compare_exact.py --time-limit 600
    python compare_exact.py --time-limit 30 --instances a/instance_0020 a/instance_0007
"""

import argparse
import csv
import time
from pathlib import Path

from evaluate import load_reference
from wop import Instance
from wop.solvers.exact import ExactSolver
from wop.solvers.ils import ILSSolver

ROOT = Path(__file__).resolve().parent
INSTANCES_DIR = ROOT / "data" / "instances"
DEFAULT_B_INSTANCES = ["b/instance_0001", "b/instance_0007", "b/instance_0015"]
FIELDS = [
    "dataset",
    "instance",
    "time_limit",
    "ils_objective",
    "ils_time",
    "exact_objective",
    "exact_time",
    "exact_proven",
    "reference",
]


def parse_args() -> argparse.Namespace:
    """Lê os argumentos da linha de comando.

    Returns:
        Argumentos já validados.
    """
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--time-limit", type=float, default=600.0, help="segundos por solver e instância (padrão: 600)")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--instances", nargs="+", help="instâncias no formato dataset/nome; omita para o conjunto padrão")
    parser.add_argument("--out", type=Path, default=ROOT / "results" / "comparacao_exata.csv")
    return parser.parse_args()


def default_instances() -> list[str]:
    """Lista o conjunto padrão: todo o dataset a e três instâncias do b.

    Returns:
        Instâncias no formato dataset/nome.
    """
    names = [f"a/{p.stem}" for p in sorted((INSTANCES_DIR / "a").glob("*.txt"))]
    return names + DEFAULT_B_INSTANCES


def timed_run(solver, inst: Instance) -> tuple[float, float]:
    """Roda um solver e mede o tempo real.

    Args:
        solver: solver já configurado com o limite de tempo.
        inst: instância a resolver.

    Returns:
        (objetivo, segundos usados); objetivo 0 se a solução for infactível.
    """
    start = time.perf_counter()
    solution = solver.run(inst)
    elapsed = time.perf_counter() - start
    objective = solution.objective(inst) if solution.is_feasible(inst) else 0.0
    return objective, elapsed


def main() -> None:
    """Roda a comparação, imprime a tabela e grava o CSV."""
    args = parse_args()
    reference = load_reference()
    names = args.instances or default_instances()

    args.out.parent.mkdir(parents=True, exist_ok=True)
    header = f"{'instância':<16} {'ILS':>10} {'t ILS':>7} {'PLI':>10} {'t PLI':>7} {'provou':>6} {'referência':>11}"
    print(header)
    print("-" * len(header))
    with args.out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for name in names:
            dataset, instance = name.split("/")
            inst = Instance.from_file(INSTANCES_DIR / dataset / f"{instance}.txt")

            ils_obj, ils_time = timed_run(ILSSolver(time_limit=args.time_limit, seed=args.seed), inst)
            exact = ExactSolver(time_limit=args.time_limit, seed=args.seed)
            exact_obj, exact_time = timed_run(exact, inst)
            ref = reference[(dataset, instance)]

            print(
                f"{name:<16} {ils_obj:10.4f} {ils_time:6.1f}s {exact_obj:10.4f} {exact_time:6.1f}s "
                f"{'sim' if exact.proven_optimal else 'não':>6} {ref:11.4f}",
                flush=True,
            )
            if exact.proven_optimal and exact_obj < ref - 1e-6:
                # Ótimo provado abaixo do melhor conhecido seria uma contradição.
                print(f"    ATENÇÃO: ótimo provado menor que a referência em {name}")
            writer.writerow(
                {
                    "dataset": dataset,
                    "instance": instance,
                    "time_limit": args.time_limit,
                    "ils_objective": round(ils_obj, 4),
                    "ils_time": round(ils_time, 2),
                    "exact_objective": round(exact_obj, 4),
                    "exact_time": round(exact_time, 2),
                    "exact_proven": exact.proven_optimal,
                    "reference": round(ref, 4),
                }
            )
            f.flush()


if __name__ == "__main__":
    main()

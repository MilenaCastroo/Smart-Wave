"""Roda um solver sobre uma instância ou um dataset inteiro e grava as soluções.

Toda solução gravada fica registrada em `<out>/tempos.csv` (solver, semente,
limite de tempo, tempo usado e objetivo), uma linha por instância, para saber
qual execução gerou cada solução entregue.

Exemplos:
    python solve.py --solver baseline --dataset a
    python solve.py --solver greedy --dataset b --instance instance_0003 -v
    python solve.py --solver ils --dataset x --time-limit 60 --keep-best
"""

import argparse
import csv
import time
from pathlib import Path

from wop import Instance, Solution
from wop.solvers import SOLVERS

ROOT = Path(__file__).resolve().parent
INSTANCES_DIR = ROOT / "data" / "instances"
SOLUTIONS_DIR = ROOT / "solutions"
TIMES_FILE = "tempos.csv"
TIMES_FIELDS = ["dataset", "instance", "solver", "seed", "time_limit", "elapsed", "objective"]


def parse_args() -> argparse.Namespace:
    """Lê os argumentos da linha de comando.

    Returns:
        Argumentos já validados.
    """
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--solver", required=True, choices=sorted(SOLVERS))
    parser.add_argument("--dataset", required=True, choices=["a", "b", "x"])
    parser.add_argument("--instance", help="nome da instância (ex.: instance_0001); omita para rodar todas")
    parser.add_argument("--time-limit", type=float, default=600.0, help="segundos por instância (padrão: 600)")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--out", type=Path, default=SOLUTIONS_DIR, help="pasta de saída (padrão: solutions/)")
    parser.add_argument(
        "--keep-best",
        action="store_true",
        help="só sobrescreve a solução existente se a nova for factível e melhor",
    )
    parser.add_argument("-v", "--verbose", action="store_true")
    return parser.parse_args()


def instance_files(dataset: str, instance: str | None) -> list[Path]:
    """Lista os arquivos de instância a resolver.

    Args:
        dataset: "a", "b" ou "x".
        instance: nome de uma instância específica, ou None para todas.

    Returns:
        Caminhos dos arquivos, em ordem de nome.
    """
    files = sorted((INSTANCES_DIR / dataset).glob("*.txt"))
    if instance:
        files = [f for f in files if f.stem == Path(instance).stem]
        if not files:
            raise SystemExit(f"instância {instance} não encontrada no dataset {dataset}")
    return files


def should_write(new: Solution, out_file: Path, inst: Instance, keep_best: bool) -> bool:
    """Decide se a nova solução deve sobrescrever o arquivo de saída.

    Args:
        new: solução recém-gerada.
        out_file: arquivo onde ela seria gravada.
        inst: instância resolvida.
        keep_best: se True, preserva uma solução existente factível e não pior.

    Returns:
        True se a solução deve ser gravada.
    """
    if not keep_best or not out_file.exists():
        return True
    old = Solution.from_file(out_file)
    if not old.is_feasible(inst):
        return True
    return new.is_feasible(inst) and new.objective(inst) > old.objective(inst)


def record_time(times_file: Path, row: dict) -> None:
    """Registra a execução que gerou a solução recém-gravada.

    Mantém uma linha por instância: a linha da mesma instância é substituída,
    para que a tabela descreva sempre as soluções que estão na pasta.

    Args:
        times_file: arquivo CSV de tempos.
        row: valores das colunas de `TIMES_FIELDS`.
    """
    rows = {}
    if times_file.exists():
        with times_file.open(newline="", encoding="utf-8") as f:
            rows = {(r["dataset"], r["instance"]): r for r in csv.DictReader(f)}
    rows[(row["dataset"], row["instance"])] = row
    times_file.parent.mkdir(parents=True, exist_ok=True)
    with times_file.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=TIMES_FIELDS)
        writer.writeheader()
        writer.writerows(rows[key] for key in sorted(rows))


def main() -> None:
    """Resolve as instâncias pedidas, imprime o resumo e grava as soluções."""
    args = parse_args()
    solver_cls = SOLVERS[args.solver]

    for path in instance_files(args.dataset, args.instance):
        inst = Instance.from_file(path)
        solver = solver_cls(time_limit=args.time_limit, seed=args.seed, verbose=args.verbose)

        start = time.perf_counter()
        solution = solver.run(inst)
        elapsed = time.perf_counter() - start

        problems = solution.violations(inst)
        status = "OK " if not problems else "INF"
        print(f"{args.dataset}/{inst.name}: {status} obj={solution.objective(inst):10.4f}  tempo={elapsed:7.2f}s")
        for msg in problems[:5]:
            print(f"    - {msg}")

        out_file = args.out / args.dataset / f"{inst.name}.txt"
        if should_write(solution, out_file, inst, args.keep_best):
            solution.write(out_file)
            record_time(
                args.out / TIMES_FILE,
                {
                    "dataset": args.dataset,
                    "instance": inst.name,
                    "solver": args.solver,
                    "seed": args.seed,
                    "time_limit": args.time_limit,
                    "elapsed": round(elapsed, 2),
                    "objective": round(solution.objective(inst), 4),
                },
            )
        else:
            print("    mantida a solução existente (melhor ou igual)")


if __name__ == "__main__":
    main()

"""Calibra os parâmetros do ILS comparando variações com a busca local pura.

Executa cada configuração por 60 segundos em todas as instâncias do dataset `a`
e nas instâncias representativas `b/instance_0001`, `b/instance_0007` e
`b/instance_0015`, imprimindo a média da % da referência e a soma dos objetivos.
"""

from pathlib import Path

from evaluate import load_reference
from wop.instance import Instance
from wop.solvers.ils import ILSSolver
from wop.solvers.local_search import LocalSearchSolver

ROOT = Path(__file__).resolve().parent
INSTANCES_DIR = ROOT / "data" / "instances"
TIME_LIMIT = 60.0
SEED = 0


def calibration_instances() -> list[tuple[str, Path]]:
    """Lista as instâncias usadas no experimento de calibração.

    Returns:
        Lista de pares (dataset, caminho_do_arquivo).
    """
    items: list[tuple[str, Path]] = []
    for path in sorted((INSTANCES_DIR / "a").glob("*.txt")):
        items.append(("a", path))
    for name in ("instance_0001.txt", "instance_0007.txt", "instance_0015.txt"):
        items.append(("b", INSTANCES_DIR / "b" / name))
    return items


def run_configuration(label: str, solver_factory, instances: list[tuple[str, Path]], references: dict) -> dict:
    """Roda uma configuração nas instâncias de calibração e consolida as métricas.

    Args:
        label: nome descritivo da configuração.
        solver_factory: função sem argumentos que instancia o solver configurado.
        instances: lista de (dataset, caminho) a avaliar.
        references: dicionário {(dataset, nome): melhor_objetivo}.

    Returns:
        Dicionário com média percentual e soma bruta dos objetivos.
    """
    pcts: list[float] = []
    sum_obj = 0.0
    sum_ref = 0.0

    for dataset, path in instances:
        inst = Instance.from_file(path)
        ref = references[(dataset, inst.name)]
        solver = solver_factory()
        sol = solver.run(inst)
        obj = sol.objective(inst) if sol.is_feasible(inst) else 0.0

        pcts.append(100.0 * obj / ref)
        sum_obj += obj
        sum_ref += ref

    mean_pct = sum(pcts) / len(pcts) if pcts else 0.0
    return {
        "config": label,
        "mean_pct": mean_pct,
        "sum_obj": sum_obj,
        "sum_ref": sum_ref,
    }


def main() -> None:
    """Executa o experimento de calibração e imprime a tabela comparativa."""
    instances = calibration_instances()
    references = load_reference()

    configs = [
        ("LocalSearch (VND)", lambda: LocalSearchSolver(time_limit=TIME_LIMIT, seed=SEED)),
        ("ILS base (s=2, eq=True)", lambda: ILSSolver(time_limit=TIME_LIMIT, seed=SEED, strength=2, accept_equal=True)),
        ("ILS fraca (s=1, eq=True)", lambda: ILSSolver(time_limit=TIME_LIMIT, seed=SEED, strength=1, accept_equal=True)),
        ("ILS forte (s=4, eq=True)", lambda: ILSSolver(time_limit=TIME_LIMIT, seed=SEED, strength=4, accept_equal=True)),
        ("ILS só melhora (s=2, eq=False)", lambda: ILSSolver(time_limit=TIME_LIMIT, seed=SEED, strength=2, accept_equal=False)),
    ]

    results = []
    for label, factory in configs:
        print(f"Executando: {label}...")
        res = run_configuration(label, factory, instances, references)
        results.append(res)

    print("\nResultados da Calibração (60s por instância):")
    print(f"{'Configuração':<32}{'Média % Ref':>14}{'Soma Obj':>14}{'Soma Ref':>14}")
    for r in results:
        print(f"{r['config']:<32}{r['mean_pct']:>13.2f}%{r['sum_obj']:>14.2f}{r['sum_ref']:>14.2f}")


if __name__ == "__main__":
    main()

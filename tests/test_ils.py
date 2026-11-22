"""Testes unitários para o solver ILS."""

import random
import time
from pathlib import Path

from wop.filling import OrderFiller
from wop.instance import Instance
from wop.solvers.greedy import construct
from wop.solvers.ils import ILSSolver
from wop.solvers.local_search import improve

ROOT = Path(__file__).resolve().parents[1]
INSTANCES_DIR = ROOT / "data" / "instances"


def test_ils_reaches_reference_on_tiny() -> None:
    """Garante que o ILS atinge o ótimo 5.0 na instância mínima a/instance_0020."""
    inst = Instance.from_file(INSTANCES_DIR / "a" / "instance_0020.txt")
    solver = ILSSolver(time_limit=10.0, seed=0, max_iterations=20)
    sol = solver.run(inst)
    assert sol.is_feasible(inst)
    assert abs(sol.objective(inst) - 5.0) < 1e-4


def test_ils_same_seed_same_solution() -> None:
    """Garante reprodutibilidade determinística com a mesma semente."""
    inst = Instance.from_file(INSTANCES_DIR / "a" / "instance_0001.txt")
    sol1 = ILSSolver(time_limit=30.0, seed=42, max_iterations=20).run(inst)
    sol2 = ILSSolver(time_limit=30.0, seed=42, max_iterations=20).run(inst)
    assert sol1.orders == sol2.orders
    assert sol1.aisles == sol2.aisles


def test_ils_not_worse_than_initial() -> None:
    """Verifica que o ILS nunca piora a solução inicial de partida."""
    for idx in range(1, 5):
        inst = Instance.from_file(INSTANCES_DIR / "a" / f"instance_000{idx}.txt")
        rng = random.Random(0)
        deadline = time.perf_counter() + 30.0
        init_sol = improve(inst, OrderFiller(inst), construct(inst, OrderFiller(inst), rng, alpha=0.3, deadline=deadline), deadline)
        ils_sol = ILSSolver(time_limit=30.0, seed=0, max_iterations=20).run(inst)
        assert ils_sol.is_feasible(inst)
        assert ils_sol.objective(inst) >= init_sol.objective(inst) - 1e-9


def test_ils_respects_time_limit() -> None:
    """Verifica que o ILS respeita o tempo limite imposto."""
    inst = Instance.from_file(INSTANCES_DIR / "b" / "instance_0001.txt")
    start = time.perf_counter()
    ILSSolver(time_limit=2.0, seed=0).run(inst)
    elapsed = time.perf_counter() - start
    assert elapsed < 3.0


def test_perturb_changes_aisles() -> None:
    """Verifica que _perturb altera o conjunto de corredores da solução."""
    inst = Instance.from_file(INSTANCES_DIR / "a" / "instance_0001.txt")
    solver = ILSSolver(seed=0, strength=2)
    rng = random.Random(0)
    sol = construct(inst, OrderFiller(inst), rng, alpha=0.0)
    perturbed = solver._perturb(inst, sol, rng)
    assert perturbed != sol.aisles
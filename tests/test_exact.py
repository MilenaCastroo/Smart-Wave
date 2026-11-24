"""Testes do solver exato (Dinkelbach com HiGHS)."""

import time
from pathlib import Path

from wop import Instance
from wop.solvers.exact import ExactSolver

ROOT = Path(__file__).resolve().parents[1]


def test_exact_proves_reference_on_tiny(tiny):
    """Em a/instance_0020, o solver exato chega ao ótimo 5,0 e o prova."""
    solver = ExactSolver(time_limit=30)
    solution = solver.run(tiny)
    assert solution.objective(tiny) == 5.0
    assert solver.proven_optimal


def test_exact_respects_time_limit():
    """Com 5 s, termina em menos de 7 s em b/instance_0001 com solução factível ou vazia."""
    inst = Instance.from_file(ROOT / "data" / "instances" / "b" / "instance_0001.txt")
    solver = ExactSolver(time_limit=5)
    start = time.perf_counter()
    solution = solver.run(inst)
    assert time.perf_counter() - start < 7
    assert not solution.orders or solution.is_feasible(inst)

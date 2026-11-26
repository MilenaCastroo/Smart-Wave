"""Testes da reotimização de pedidos com corredores fixos."""

from pathlib import Path

import pytest

from wop import Instance, Solution
from wop.refine import refine
from wop.solvers.baseline import BaselineSolver

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(
    scope="module",
    params=["instance_0001", "instance_0002", "instance_0003", "instance_0004"],
)
def refinement(request: pytest.FixtureRequest) -> tuple[Instance, Solution, Solution]:
    """Refina a solução do baseline numa instância do dataset a.

    Parte do baseline (e não de `solutions/`) porque ele visita todos os
    corredores e escolhe os pedidos em ordem de índice, o que deixa espaço para
    o refinamento melhorar (em a/instance_0004, por exemplo).

    Args:
        request: pedido do pytest com o nome da instância parametrizada.

    Returns:
        Instância, solução do baseline e solução refinada.
    """
    inst = Instance.from_file(ROOT / "data" / "instances" / "a" / f"{request.param}.txt")
    original = BaselineSolver().run(inst)
    return inst, original, refine(inst, original, time_limit=10)


def test_refine_never_worse(refinement: tuple[Instance, Solution, Solution]) -> None:
    """O refinamento nunca reduz o objetivo da solução original."""
    inst, original, refined = refinement
    assert refined.objective(inst) >= original.objective(inst)


def test_refine_keeps_aisles(refinement: tuple[Instance, Solution, Solution]) -> None:
    """O refinamento conserva exatamente os corredores originais."""
    _, original, refined = refinement
    assert refined.aisles == original.aisles


def test_refine_returns_feasible(refinement: tuple[Instance, Solution, Solution]) -> None:
    """O refinamento devolve uma solução factível."""
    inst, _, refined = refinement
    assert refined.is_feasible(inst)

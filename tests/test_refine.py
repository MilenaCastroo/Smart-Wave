"""Testes da reotimização de pedidos com corredores fixos."""

from pathlib import Path

import pytest

from wop import Instance, Solution
from wop.refine import refine

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module", params=["instance_0001", "instance_0004"])
def refinement(request: pytest.FixtureRequest) -> tuple[Instance, Solution, Solution]:
    """Refina uma solução existente do dataset a.

    Args:
        request: pedido do pytest com o nome da instância parametrizada.

    Returns:
        Instância, solução original e solução refinada.
    """
    name = request.param
    inst = Instance.from_file(ROOT / "data" / "instances" / "a" / f"{name}.txt")
    original = Solution.from_file(ROOT / "solutions" / "a" / f"{name}.txt")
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

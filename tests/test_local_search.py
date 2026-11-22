"""Testes da busca local VND (`improve`)."""

import time

import pytest

from conftest import ROOT
from wop import Instance
from wop.filling import OrderFiller
from wop.solvers.local_search import improve

SMALL_INSTANCES = ["instance_0001", "instance_0002", "instance_0003", "instance_0004"]

@pytest.fixture
def tiny(tiny_path) -> Instance:
    """Instância a/instance_0020 (5 pedidos, 5 corredores, LB=5, UB=12)."""
    return Instance.from_file(tiny_path)


def test_improve_reaches_reference_on_tiny(tiny):
    """Partindo dos 5 corredores, a busca local chega ao ótimo conhecido (5,0)."""
    filler = OrderFiller(tiny)
    start = filler.fill({0, 1, 2, 3, 4})
    deadline = time.perf_counter() + 10

    result = improve(tiny, filler, start, deadline)

    assert result.is_feasible(tiny)
    assert result.objective(tiny) == 5.0

def start_from_all_aisles(name: str) -> tuple[Instance, OrderFiller, "Solution"]:
    """Carrega uma instância do dataset a e monta a solução de partida com todos os corredores.

    Args:
        name: nome da instância (ex.: "instance_0001").

    Returns:
        A instância, o preenchedor e a solução de partida.
    """
    inst = Instance.from_file(ROOT / "data" / "instances" / "a" / f"{name}.txt")
    filler = OrderFiller(inst)
    return inst, filler, filler.fill(set(range(inst.n_aisles)))


@pytest.mark.parametrize("name", SMALL_INSTANCES)
def test_improve_never_worse(name):
    """O objetivo devolvido é maior ou igual ao da solução de entrada."""
    inst, filler, start = start_from_all_aisles(name)

    result = improve(inst, filler, start, time.perf_counter() + 10)

    assert result.objective(inst) >= start.objective(inst)


@pytest.mark.parametrize("name", SMALL_INSTANCES)
def test_improve_returns_feasible(name):
    """A solução devolvida respeita todas as restrições."""
    inst, filler, start = start_from_all_aisles(name)

    result = improve(inst, filler, start, time.perf_counter() + 10)

    assert result.is_feasible(inst)


@pytest.mark.parametrize("name", SMALL_INSTANCES)
def test_improve_stops_at_deadline(name):
    """Com o prazo já vencido, devolve a própria solução de entrada em menos de 1 s."""
    inst, filler, start = start_from_all_aisles(name)

    begin = time.perf_counter()
    result = improve(inst, filler, start, begin - 1)

    assert result is start
    assert time.perf_counter() - begin < 1
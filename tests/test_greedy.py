"""Testes da heurística construtiva gulosa."""

import random
import time

import pytest

from conftest import ROOT
from wop import Instance
from wop.filling import OrderFiller
from wop.solvers.baseline import BaselineSolver
from wop.solvers.greedy import GreedySolver, construct


@pytest.fixture
def tiny(tiny_path) -> Instance:
    """Instância pequena com objetivo de referência igual a 5,0."""
    return Instance.from_file(tiny_path)


def small_instance(number: int) -> Instance:
    """Lê uma das quatro primeiras instâncias do dataset a."""
    path = ROOT / "data" / "instances" / "a" / f"instance_{number:04d}.txt"
    return Instance.from_file(path)


def test_greedy_reaches_reference_on_tiny(tiny):
    """A gulosa alcança o objetivo de referência na instância pequena."""
    solution = GreedySolver(time_limit=10).run(tiny)
    assert solution.objective(tiny) == 5.0


@pytest.mark.parametrize("number", range(1, 5))
def test_greedy_is_feasible(number):
    """A gulosa devolve soluções factíveis nas quatro primeiras instâncias."""
    inst = small_instance(number)
    solution = GreedySolver(time_limit=10).run(inst)
    assert solution.is_feasible(inst)


@pytest.mark.parametrize("number", range(1, 5))
def test_greedy_not_worse_than_baseline(number):
    """A gulosa não perde para o solver de referência nas instâncias pequenas."""
    inst = small_instance(number)
    greedy = GreedySolver(time_limit=10).run(inst)
    baseline = BaselineSolver(time_limit=10).run(inst)
    assert greedy.objective(inst) >= baseline.objective(inst)


def test_construct_same_seed_same_solution(tiny):
    """A versão aleatorizada é reproduzível quando recebe a mesma semente."""
    first = construct(tiny, OrderFiller(tiny), random.Random(7), alpha=0.5)
    second = construct(tiny, OrderFiller(tiny), random.Random(7), alpha=0.5)
    assert first == second


def test_construct_stops_at_deadline(tiny):
    """Um prazo vencido faz a construção terminar imediatamente."""
    start = time.perf_counter()
    construct(tiny, OrderFiller(tiny), random.Random(0), deadline=start - 1)
    assert time.perf_counter() - start < 1.0

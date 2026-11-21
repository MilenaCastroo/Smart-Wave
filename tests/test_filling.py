"""Testes do preenchimento de pedidos para corredores fixos (`OrderFiller`)."""

import random
from collections import Counter

import pytest

from conftest import ROOT
from wop import Instance
from wop.filling import OrderFiller


@pytest.fixture
def tiny(tiny_path) -> Instance:
    """Instância a/instance_0020 (5 pedidos, 5 corredores, LB=5, UB=12)."""
    return Instance.from_file(tiny_path)


@pytest.fixture
def small() -> Instance:
    """Instância a/instance_0005 (161 corredores), usada nos testes com sorteio."""
    return Instance.from_file(ROOT / "data" / "instances" / "a" / "instance_0005.txt")


def random_aisle_sets(inst: Instance, count: int = 50) -> list[set[int]]:
    """Sorteia, com `random.Random(0)`, conjuntos de corredores de tamanhos variados.

    Args:
        inst: instância de onde vêm os corredores.
        count: quantos conjuntos sortear.

    Returns:
        Lista com os conjuntos sorteados, sempre na mesma ordem.
    """
    rng = random.Random(0)
    return [set(rng.sample(range(inst.n_aisles), rng.randint(1, inst.n_aisles))) for _ in range(count)]


def test_fill_best_known_aisle(tiny):
    """O corredor 4 sozinho dá a solução ótima conhecida (objetivo 5,0)."""
    solution = OrderFiller(tiny).fill({4})
    assert solution.is_feasible(tiny)
    assert solution.objective(tiny) == 5.0


def test_fill_skips_orders_with_missing_items(tiny):
    """Os pedidos 0 e 3 pedem o item 0, que o corredor 4 não tem."""
    solution = OrderFiller(tiny).fill({4})
    assert not solution.orders & {0, 3}


def test_fill_below_lb_is_returned(tiny):
    """O corredor 2 só atende os pedidos 1 e 4 (3 unidades < LB 5); a solução volta infactível."""
    solution = OrderFiller(tiny).fill({2})
    assert solution.orders == {1, 4}
    assert solution.total_units(tiny) == 3
    assert not solution.is_feasible(tiny)


def test_fill_empty_aisles(tiny):
    """Sem corredores, nenhum pedido é escolhido."""
    solution = OrderFiller(tiny).fill(set())
    assert solution.orders == set()
    assert solution.aisles == set()


def test_fill_respects_stock_and_ub(small):
    """Em 50 conjuntos sorteados, a demanda nunca passa do estoque e as unidades nunca passam do UB."""
    filler = OrderFiller(small)
    for aisles in random_aisle_sets(small):
        solution = filler.fill(aisles)
        assert solution.aisles == aisles
        assert solution.total_units(small) <= small.ub

        demand: Counter[int] = Counter()
        for o in solution.orders:
            demand.update(small.orders[o])
        supply: Counter[int] = Counter()
        for a in aisles:
            supply.update(small.aisles[a])
        assert all(qty <= supply[item] for item, qty in demand.items())

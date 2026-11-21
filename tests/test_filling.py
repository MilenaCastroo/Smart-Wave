"""Testes do preenchimento de pedidos para corredores fixos (`OrderFiller`)."""

import random
from collections import Counter

import pytest

from conftest import ROOT
from wop import Instance, Solution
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


def respects_stock_and_ub(inst: Instance, solution: Solution) -> bool:
    """Indica se a demanda dos pedidos cabe no estoque dos corredores e as unidades no UB.

    Args:
        inst: instância do problema.
        solution: solução a conferir.

    Returns:
        True se nenhum item passa do estoque e o total não passa do UB.
    """
    demand: Counter[int] = Counter()
    for o in solution.orders:
        demand.update(inst.orders[o])
    supply: Counter[int] = Counter()
    for a in solution.aisles:
        supply.update(inst.aisles[a])
    return solution.total_units(inst) <= inst.ub and all(qty <= supply[item] for item, qty in demand.items())


def test_fill_respects_stock_and_ub(small):
    """Em 50 conjuntos sorteados, a demanda nunca passa do estoque e as unidades nunca passam do UB."""
    filler = OrderFiller(small)
    for aisles in random_aisle_sets(small):
        solution = filler.fill(aisles)
        assert solution.aisles == aisles
        assert respects_stock_and_ub(small, solution)


def test_incremental_not_worse_than_scratch(small):
    """Reaproveitar o mesmo `OrderFiller` nunca dá objetivo menor que um `OrderFiller` novo."""
    reused = OrderFiller(small)
    for aisles in random_aisle_sets(small):
        assert reused.fill(aisles).objective(small) >= OrderFiller(small).fill(aisles).objective(small)


def test_incremental_moves_respect_stock_and_ub(small):
    """Adicionar, remover e trocar um corredor por vez (caminho incremental) mantém estoque e UB."""
    rng = random.Random(0)
    filler = OrderFiller(small)
    aisles = set(rng.sample(range(small.n_aisles), 10))
    filler.fill(aisles)
    for _ in range(200):
        outside = sorted(set(range(small.n_aisles)) - aisles)
        move = rng.choice(["add", "remove", "swap"]) if len(aisles) > 1 else "add"
        if move in ("remove", "swap"):
            aisles = aisles - {rng.choice(sorted(aisles))}
        if move in ("add", "swap"):
            aisles = aisles | {rng.choice(outside)}
        solution = filler.fill(aisles)
        assert solution.aisles == aisles
        assert respects_stock_and_ub(small, solution)


def test_incremental_reconsiders_orders_blocked_by_ub():
    """Pedido barrado pelo UB volta a ser testado quando uma retirada libera espaço.

    Com os dois corredores, o pedido 0 (3 unidades) enche o UB e o pedido 1 fica
    de fora. Ao remover o corredor 0, o pedido 0 sai e o pedido 1 passa a caber.
    """
    inst = Instance("ub", 2, 2, 2, orders=[{0: 3}, {1: 2}], aisles=[{0: 3}, {1: 2}], lb=1, ub=3)
    filler = OrderFiller(inst)
    assert filler.fill({0, 1}).orders == {0}
    assert filler.fill({1}).orders == {1}

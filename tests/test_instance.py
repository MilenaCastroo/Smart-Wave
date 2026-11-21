"""Testes da leitura de instâncias."""

from wop import Instance


def test_reads_header_bounds_and_orders(tiny_path):
    """Lê contagens, limites e o conteúdo de pedidos e corredores."""
    inst = Instance.from_file(tiny_path)
    assert (inst.n_orders, inst.n_items, inst.n_aisles) == (5, 5, 5)
    assert (inst.lb, inst.ub) == (5, 12)
    assert inst.orders[0] == {0: 3, 2: 1}
    assert inst.aisles[4] == {1: 1, 2: 2, 3: 1, 4: 2}


def test_computes_order_units(tiny_path):
    """Calcula o total de unidades de cada pedido."""
    inst = Instance.from_file(tiny_path)
    assert inst.order_units == [4, 2, 3, 5, 1]

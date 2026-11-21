"""Escolha de pedidos para um conjunto fixo de corredores.

Com os corredores fixos, o estoque de cada item fica fixo e escolher os pedidos
vira uma mochila: maximizar unidades sem passar do estoque nem do UB, atingindo
o LB. Este módulo é o núcleo usado pela gulosa, pela busca local e pelo ILS.

Contrato (não mudar sem combinar com o grupo, pois as outras issues dependem dele):
    filler = OrderFiller(inst)
    solution = filler.fill(aisles)

A interface é só `fill`. A implementação pode ser incremental por dentro
(comparar `aisles` com a chamada anterior e só ajustar o que mudou), sem que
quem chama precise saber disso.
"""

from collections.abc import Callable

from wop.instance import Instance
from wop.solution import Solution


def most_units_first(inst: Instance) -> Callable[[int], tuple]:
    """Critério de prioridade "mais unidades primeiro"; o índice desempata.

    Com "menos unidades primeiro", em a/instance_0020 o pedido 4 pega a única
    unidade do item 1 do corredor 4 antes do pedido 1 e a wave fica abaixo do LB.

    Args:
        inst: instância do problema.

    Returns:
        Chave de ordenação dos pedidos (menor chave tem mais prioridade).
    """
    return lambda o: (-inst.order_units[o], o)


PRIORITY: Callable[[Instance], Callable[[int], tuple]] = most_units_first
"""Critério usado pelo `OrderFiller`. Foi o de maior objetivo médio entre os
testados que mantêm `test_fill_best_known_aisle` passando (comparação no PR da issue #1)."""


class OrderFiller:
    """Escolhe, de forma gulosa, os pedidos atendidos por um conjunto de corredores.

    Os pedidos são percorridos pelo critério `PRIORITY` e cada um entra se
    couber no estoque restante e no UB.

    Args:
        inst: instância do problema.
    """

    def __init__(self, inst: Instance) -> None:
        self.inst = inst
        # Pré-cálculo do que não depende dos corredores.
        self._priority = sorted(range(inst.n_orders), key=PRIORITY(inst))
        self._rank = [0] * inst.n_orders
        for position, o in enumerate(self._priority):
            self._rank[o] = position
        self._order_items = [tuple(order.items()) for order in inst.orders]
        self._aisle_items = [tuple(aisle.items()) for aisle in inst.aisles]
        # Pedidos que pedem cada item, já em ordem de prioridade.
        self._item_orders: list[list[int]] = [[] for _ in range(inst.n_items)]
        for o in self._priority:
            for item in inst.orders[o]:
                self._item_orders[item].append(o)

    def fill(self, aisles: set[int]) -> Solution:
        """Monta a melhor wave que o preenchimento encontrar para os corredores dados.

        Args:
            aisles: índices dos corredores visitados.

        Returns:
            Solução com esses corredores e os pedidos escolhidos. Pode ser
            infactível se não for possível atingir o LB.
        """
        stock = [0] * self.inst.n_items
        for a in aisles:
            for item, qty in self._aisle_items[a]:
                stock[item] += qty

        solution = Solution(aisles=set(aisles))
        units = 0
        ub = self.inst.ub
        order_units = self.inst.order_units
        for o in self._priority:
            u = order_units[o]
            if units + u > ub:
                continue
            items = self._order_items[o]
            # Item ausente nos corredores tem estoque 0, então o pedido é descartado aqui.
            if all(stock[item] >= qty for item, qty in items):
                for item, qty in items:
                    stock[item] -= qty
                solution.orders.add(o)
                units += u
        return solution

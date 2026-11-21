"""Escolha de pedidos para um conjunto fixo de corredores.

Com os corredores fixos, o estoque de cada item fica fixo e escolher os pedidos
vira uma mochila: maximizar unidades sem passar do estoque nem do UB, atingindo
o LB. Este módulo é o núcleo usado pela gulosa, pela busca local e pelo ILS.

Contrato (não mudar sem combinar com o grupo, pois as outras issues dependem dele):
    filler = OrderFiller(inst)
    solution = filler.fill(aisles)

A interface é só `fill`. Por dentro, `fill` compara `aisles` com a chamada
anterior: se mudaram poucos corredores, só ajusta o que mudou (caminho
incremental); senão, preenche do zero. Quem chama não precisa saber disso.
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

MAX_INCREMENTAL_CHANGES = 4
"""Máximo de corredores adicionados mais removidos para usar o caminho incremental."""


class OrderFiller:
    """Escolhe, de forma gulosa, os pedidos atendidos por um conjunto de corredores.

    Os pedidos são percorridos pelo critério `PRIORITY` e cada um entra se
    couber no estoque restante e no UB. O preenchedor guarda o resultado da
    última chamada para reaproveitá-lo na próxima.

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

        # Estado da última chamada: corredores, estoque restante, pedidos escolhidos,
        # pedidos que cabiam no estoque mas foram barrados pelo UB, e total de unidades.
        self._aisles: set[int] | None = None
        self._stock: list[int] = []
        self._chosen: set[int] = set()
        self._ub_blocked: set[int] = set()
        self._units = 0

    def fill(self, aisles: set[int]) -> Solution:
        """Monta a melhor wave que o preenchimento encontrar para os corredores dados.

        Args:
            aisles: índices dos corredores visitados.

        Returns:
            Solução com esses corredores e os pedidos escolhidos. Pode ser
            infactível se não for possível atingir o LB.
        """
        if self._aisles is None:
            self._fill_from_scratch(aisles)
        else:
            added = aisles - self._aisles
            removed = self._aisles - aisles
            if len(added) + len(removed) > MAX_INCREMENTAL_CHANGES:
                self._fill_from_scratch(aisles)
            else:
                # Pode ficar um pouco diferente do preenchimento do zero, pois mantém
                # pedidos antigos; na medição a diferença média ficou abaixo de 0,3%.
                self._fill_incremental(added, removed)
        self._aisles = set(aisles)
        return Solution(orders=set(self._chosen), aisles=set(aisles))

    def _fill_from_scratch(self, aisles: set[int]) -> None:
        """Soma o estoque dos corredores e percorre todos os pedidos por prioridade.

        Args:
            aisles: índices dos corredores visitados.
        """
        self._stock = [0] * self.inst.n_items
        for a in aisles:
            for item, qty in self._aisle_items[a]:
                self._stock[item] += qty
        self._chosen = set()
        self._ub_blocked = set()
        self._units = 0
        self._try_insert(self._priority)

    def _fill_incremental(self, added: set[int], removed: set[int]) -> None:
        """Ajusta a solução anterior aos corredores adicionados e removidos.

        Primeiro atualiza o estoque. Itens que ficaram com estoque negativo
        (por causa dos corredores removidos) perdem pedidos, dos de menor
        prioridade para os de maior, até o estoque voltar a ser não negativo.
        Depois tenta incluir os pedidos ainda de fora que podem caber agora: os
        que pedem algum item cujo estoque aumentou (itens dos corredores
        adicionados ou dos pedidos retirados) e, se algum pedido saiu, os que
        antes cabiam no estoque mas foram barrados pelo UB.

        Args:
            added: corredores que entraram desde a chamada anterior.
            removed: corredores que saíram desde a chamada anterior.
        """
        stock = self._stock
        for a in removed:
            for item, qty in self._aisle_items[a]:
                stock[item] -= qty
        for a in added:
            for item, qty in self._aisle_items[a]:
                stock[item] += qty

        freed: set[int] = set()
        for a in removed:
            for item, _ in self._aisle_items[a]:
                if stock[item] < 0:
                    freed |= self._release(item)

        touched = set(freed)
        for a in added:
            touched.update(item for item, _ in self._aisle_items[a])
        candidates = {o for item in touched for o in self._item_orders[item] if o not in self._chosen}
        if freed:
            # A retirada abriu espaço no UB: os pedidos barrados só pelo UB podem caber agora.
            candidates |= self._ub_blocked
        self._try_insert(sorted(candidates, key=self._rank.__getitem__))

    def _release(self, item: int) -> set[int]:
        """Retira pedidos que usam `item`, do menos prioritário ao mais, até o estoque dele ficar não negativo.

        Args:
            item: item com estoque negativo.

        Returns:
            Itens dos pedidos retirados (o estoque deles aumentou).
        """
        freed: set[int] = set()
        stock = self._stock
        for o in reversed(self._item_orders[item]):
            if stock[item] >= 0:
                break
            if o in self._chosen:
                self._chosen.remove(o)
                self._units -= self.inst.order_units[o]
                for i, qty in self._order_items[o]:
                    stock[i] += qty
                    freed.add(i)
        return freed

    def _try_insert(self, orders: list[int]) -> None:
        """Inclui, na ordem dada, cada pedido que couber no estoque restante e no UB.

        Args:
            orders: pedidos ainda não escolhidos, em ordem de prioridade.
        """
        stock = self._stock
        units = self._units
        ub = self.inst.ub
        order_units = self.inst.order_units
        ub_blocked = self._ub_blocked
        for o in orders:
            items = self._order_items[o]
            # Item ausente nos corredores tem estoque 0, então o pedido é descartado aqui.
            if not all(stock[item] >= qty for item, qty in items):
                ub_blocked.discard(o)
                continue
            u = order_units[o]
            if units + u > ub:
                ub_blocked.add(o)
                continue
            for item, qty in items:
                stock[item] -= qty
            self._chosen.add(o)
            ub_blocked.discard(o)
            units += u
        self._units = units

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

from collections import defaultdict

from wop.instance import Instance
from wop.solution import Solution


class OrderFiller:
    """Escolhe, de forma gulosa, os pedidos atendidos por um conjunto de corredores.

    Os pedidos são percorridos por prioridade (mais unidades primeiro) e cada
    um entra se couber no estoque restante e no UB.

    Args:
        inst: instância do problema.
    """

    def __init__(self, inst: Instance) -> None:
        self.inst = inst
        # Mais unidades primeiro; o índice desempata para o resultado ser determinístico.
        # Com "menos unidades primeiro", em a/instance_0020 o pedido 4 pega a única
        # unidade do item 1 do corredor 4 antes do pedido 1 e a wave fica abaixo do LB.
        self._priority = sorted(range(inst.n_orders), key=lambda o: (-inst.order_units[o], o))

    def fill(self, aisles: set[int]) -> Solution:
        """Monta a melhor wave que o preenchimento encontrar para os corredores dados.

        Args:
            aisles: índices dos corredores visitados.

        Returns:
            Solução com esses corredores e os pedidos escolhidos. Pode ser
            infactível se não for possível atingir o LB.
        """
        inst = self.inst
        stock: defaultdict[int, int] = defaultdict(int)
        for a in aisles:
            for item, qty in inst.aisles[a].items():
                stock[item] += qty

        solution = Solution(aisles=set(aisles))
        units = 0
        for o in self._priority:
            order = inst.orders[o]
            if units + inst.order_units[o] > inst.ub:
                continue
            # Item ausente nos corredores tem estoque 0, então o pedido é descartado aqui.
            if all(stock.get(item, 0) >= qty for item, qty in order.items()):
                for item, qty in order.items():
                    stock[item] -= qty
                solution.orders.add(o)
                units += inst.order_units[o]
        return solution

"""Escolha de pedidos para um conjunto fixo de corredores. (A FAZER: issue de preenchimento)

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

from wop.instance import Instance
from wop.solution import Solution


class OrderFiller:
    """Escolhe, de forma gulosa, os pedidos atendidos por um conjunto de corredores.

    Args:
        inst: instância do problema.
    """

    def __init__(self, inst: Instance) -> None:
        self.inst = inst

    def fill(self, aisles: set[int]) -> Solution:
        """Monta a melhor wave que o preenchimento encontrar para os corredores dados.

        Args:
            aisles: índices dos corredores visitados.

        Returns:
            Solução com esses corredores e os pedidos escolhidos. Pode ser
            infactível se não for possível atingir o LB.
        """
        raise NotImplementedError("Preenchimento de pedidos ainda não implementado")

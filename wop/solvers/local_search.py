"""Busca local VND sobre os corredores. (A FAZER: issue #3)

Parte de uma solução e explora as vizinhanças, nesta ordem: remover um
corredor, trocar um visitado por um não visitado, adicionar um corredor. Os
pedidos de cada vizinho vêm de `OrderFiller.fill`. Aceita só vizinhos
factíveis e melhores e para no ótimo local ou quando o prazo acaba.

Contrato usado pelo ILS (não mudar sem combinar com o grupo):
    improve(inst, filler, solution, deadline) -> Solution
"""

from wop.filling import OrderFiller
from wop.instance import Instance
from wop.solution import Solution
from wop.solvers.base import Solver


def improve(inst: Instance, filler: OrderFiller, solution: Solution, deadline: float) -> Solution:
    """Aplica o VND até um ótimo local ou até o prazo.

    Args:
        inst: instância a resolver.
        filler: preenchedor de pedidos da mesma instância.
        solution: solução de partida.
        deadline: instante (`time.perf_counter()`) em que a busca deve parar.

    Returns:
        Solução factível nunca pior que `solution` (ou a própria, se nada melhorar).
    """
    raise NotImplementedError("Busca local ainda não implementada")


class LocalSearchSolver(Solver):
    """Construtiva gulosa seguida de `improve`."""

    name = "local_search"

    def solve(self, inst: Instance) -> Solution:
        """Constrói com a gulosa e melhora com o VND dentro do limite de tempo.

        Args:
            inst: instância a resolver.

        Returns:
            O ótimo local encontrado.
        """
        raise NotImplementedError("Busca local ainda não implementada")

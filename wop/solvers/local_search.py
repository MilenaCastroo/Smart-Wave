"""Busca local VND sobre os corredores. (A FAZER: issue #3)

Parte de uma solução e explora as vizinhanças, nesta ordem: remover um
corredor, trocar um visitado por um não visitado, adicionar um corredor. Os
pedidos de cada vizinho vêm de `OrderFiller.fill`. Aceita só vizinhos
factíveis e melhores e para no ótimo local ou quando o prazo acaba.

Contrato usado pelo ILS (não mudar sem combinar com o grupo):
    improve(inst, filler, solution, deadline) -> Solution
"""
import time
from wop.filling import OrderFiller
from wop.instance import Instance
from wop.solution import Solution
from wop.solvers.base import Solver


def _remove_aisle(inst: Instance, filler: OrderFiller, solution: Solution, deadline: float) -> Solution | None:
    """Vizinhança de remoção: tenta tirar um corredor visitado.

    Args:
        inst: instância a resolver.
        filler: preenchedor de pedidos da mesma instância.
        solution: solução atual.
        deadline: instante (`time.perf_counter()`) em que a busca deve parar.

    Returns:
        Primeiro vizinho factível com objetivo estritamente maior, ou None se
        nenhum melhorar ou se o prazo acabou.
    """
    current = solution.objective(inst)
    k = len(solution.aisles)
    # Poda: com k - 1 corredores o objetivo nunca passa de UB / (k - 1).
    if k <= 1 or inst.ub / (k - 1) <= current:
        return None
    for aisle in sorted(solution.aisles):
        if time.perf_counter() >= deadline:
            return None
        neighbor = filler.fill(solution.aisles - {aisle})
        if neighbor.is_feasible(inst) and neighbor.objective(inst) > current:
            return neighbor
    return None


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
    best = solution
    while time.perf_counter() < deadline:
        neighbor = _remove_aisle(inst, filler, best, deadline)
        if neighbor is None:
            break
        best = neighbor
    return best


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

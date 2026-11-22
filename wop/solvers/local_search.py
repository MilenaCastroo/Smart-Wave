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
from wop.solvers.baseline import BaselineSolver

MAX_CANDIDATES = 30
"""Máximo de corredores não visitados testados em cada troca ou adição."""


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

def _rank_aisles(inst: Instance) -> list[int]:
    """Ordena todos os corredores pelo estoque dos itens mais pedidos.

    Args:
        inst: instância a resolver.

    Returns:
        Índices dos corredores, do mais promissor ao menos promissor.
    """
    demand = [0] * inst.n_items
    for order in inst.orders:
        for item, quantity in order.items():
            demand[item] += quantity

    def score(aisle: int) -> int:
        return sum(quantity * demand[item] for item, quantity in inst.aisles[aisle].items())

    return sorted(range(inst.n_aisles), key=lambda aisle: (-score(aisle), aisle))


def _swap_aisle(
    inst: Instance, filler: OrderFiller, solution: Solution, ranking: list[int], deadline: float
) -> Solution | None:
    """Vizinhança de troca: substitui um corredor visitado por um não visitado.

    Args:
        inst: instância a resolver.
        filler: preenchedor de pedidos da mesma instância.
        solution: solução atual.
        ranking: corredores ordenados por `_rank_aisles`.
        deadline: instante (`time.perf_counter()`) em que a busca deve parar.

    Returns:
        Primeiro vizinho factível com objetivo estritamente maior, ou None se
        nenhum melhorar ou se o prazo acabou.
    """
    current = solution.objective(inst)
    # Poda: a troca mantém k corredores, então o objetivo nunca passa de UB / k.
    if inst.ub / len(solution.aisles) <= current:
        return None
    candidates = [a for a in ranking if a not in solution.aisles][:MAX_CANDIDATES]
    for leaving in sorted(solution.aisles):
        for entering in candidates:
            if time.perf_counter() >= deadline:
                return None
            neighbor = filler.fill((solution.aisles - {leaving}) | {entering})
            if neighbor.is_feasible(inst) and neighbor.objective(inst) > current:
                return neighbor
    return None

def _add_aisle(
    inst: Instance, filler: OrderFiller, solution: Solution, ranking: list[int], deadline: float
) -> Solution | None:
    """Vizinhança de adição: inclui um corredor não visitado.

    Args:
        inst: instância a resolver.
        filler: preenchedor de pedidos da mesma instância.
        solution: solução atual.
        ranking: corredores ordenados por `_rank_aisles`.
        deadline: instante (`time.perf_counter()`) em que a busca deve parar.

    Returns:
        Primeiro vizinho factível com objetivo estritamente maior, ou None se
        nenhum melhorar ou se o prazo acabou.
    """
    current = solution.objective(inst)
    # Poda: com k + 1 corredores o objetivo nunca passa de UB / (k + 1).
    if inst.ub / (len(solution.aisles) + 1) <= current:
        return None
    candidates = [a for a in ranking if a not in solution.aisles][:MAX_CANDIDATES]
    for entering in candidates:
        if time.perf_counter() >= deadline:
            return None
        neighbor = filler.fill(solution.aisles | {entering})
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
    ranking = _rank_aisles(inst)
    best = solution
    while time.perf_counter() < deadline:
        neighbor = _remove_aisle(inst, filler, best, deadline)
        if neighbor is None:
            neighbor = _swap_aisle(inst, filler, best, ranking, deadline)
        if neighbor is None:
            neighbor = _add_aisle(inst, filler, best, ranking, deadline)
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
        filler = OrderFiller(inst)
        # Enquanto a gulosa (issue #2) não estiver em development, parte do baseline.
        start = BaselineSolver().solve(inst)
        deadline = time.perf_counter() + self.time_left()
        return improve(inst, filler, start, deadline)

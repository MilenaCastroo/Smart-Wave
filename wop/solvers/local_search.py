"""Busca local VND sobre os corredores.

Parte de uma solução e explora as vizinhanças, nesta ordem: remover um
corredor, trocar um visitado por um não visitado, adicionar um corredor. Os
pedidos de cada vizinho vêm de `OrderFiller.fill`. Aceita só vizinhos
factíveis e melhores e para no ótimo local ou quando o prazo acaba.

Contrato usado pelo ILS (não mudar sem combinar com o grupo):
    improve(inst, filler, solution, deadline) -> Solution
"""

import random
import time
from collections.abc import Iterator

from wop.filling import OrderFiller
from wop.instance import Instance
from wop.solution import Solution
from wop.solvers.base import Solver
from wop.solvers.greedy import construct

MAX_CANDIDATES = 30
"""Máximo de corredores não visitados testados em cada troca ou adição."""

BEST_IMPROVEMENT = True
"""Se True, cada vizinhança escolhe o melhor vizinho; se False, o primeiro que melhora."""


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
        """Soma, nos itens do corredor, estoque x demanda total do item."""
        return sum(quantity * demand[item] for item, quantity in inst.aisles[aisle].items())

    return sorted(range(inst.n_aisles), key=lambda aisle: (-score(aisle), aisle))


def _remove_moves(inst: Instance, solution: Solution, ranking: list[int]) -> Iterator[set[int]]:
    """Gera os conjuntos de corredores da vizinhança de remoção.

    Args:
        inst: instância a resolver.
        solution: solução atual.
        ranking: corredores ordenados por `_rank_aisles` (não usado aqui).

    Yields:
        Os corredores da solução atual sem um deles.
    """
    k = len(solution.aisles)
    # Poda: com k - 1 corredores o objetivo nunca passa de UB / (k - 1).
    if k <= 1 or inst.ub / (k - 1) <= solution.objective(inst):
        return
    for aisle in sorted(solution.aisles):
        yield solution.aisles - {aisle}


def _swap_moves(inst: Instance, solution: Solution, ranking: list[int]) -> Iterator[set[int]]:
    """Gera os conjuntos de corredores da vizinhança de troca.

    Args:
        inst: instância a resolver.
        solution: solução atual.
        ranking: corredores ordenados por `_rank_aisles`.

    Yields:
        Os corredores da solução atual com um visitado trocado por um candidato.
    """
    k = len(solution.aisles)
    # Poda: a troca mantém k corredores, então o objetivo nunca passa de UB / k.
    if k == 0 or inst.ub / k <= solution.objective(inst):
        return
    candidates = [a for a in ranking if a not in solution.aisles][:MAX_CANDIDATES]
    for leaving in sorted(solution.aisles):
        for entering in candidates:
            yield (solution.aisles - {leaving}) | {entering}


def _add_moves(inst: Instance, solution: Solution, ranking: list[int]) -> Iterator[set[int]]:
    """Gera os conjuntos de corredores da vizinhança de adição.

    Args:
        inst: instância a resolver.
        solution: solução atual.
        ranking: corredores ordenados por `_rank_aisles`.

    Yields:
        Os corredores da solução atual mais um candidato.
    """
    # Poda: com k + 1 corredores o objetivo nunca passa de UB / (k + 1).
    if inst.ub / (len(solution.aisles) + 1) <= solution.objective(inst):
        return
    candidates = [a for a in ranking if a not in solution.aisles][:MAX_CANDIDATES]
    for entering in candidates:
        yield solution.aisles | {entering}


def _best_neighbor(
    inst: Instance,
    filler: OrderFiller,
    solution: Solution,
    moves: Iterator[set[int]],
    deadline: float,
    best_improvement: bool,
) -> Solution | None:
    """Avalia os vizinhos de uma vizinhança e devolve o escolhido.

    Todos os vizinhos de uma vizinhança têm o mesmo número de corredores (k').
    Como `fill` já respeita o estoque e o UB, um vizinho é factível se atinge o
    LB, e a checagem completa (`Solution.is_feasible`), que refaz demanda e
    estoque do zero, fica de fora: ela custava cerca de 85% do tempo da busca.

    Args:
        inst: instância a resolver.
        filler: preenchedor de pedidos da mesma instância.
        solution: solução atual.
        moves: conjuntos de corredores dos vizinhos a avaliar.
        deadline: instante (`time.perf_counter()`) em que a busca deve parar.
        best_improvement: True escolhe o melhor vizinho; False, o primeiro que melhora.

    Returns:
        Vizinho factível com objetivo estritamente maior que o atual, ou None
        se nenhum melhorar.
    """
    chosen = None
    chosen_value = solution.objective(inst)
    for aisles in moves:
        if time.perf_counter() >= deadline:
            break
        neighbor = filler.fill(aisles)
        units = neighbor.total_units(inst)
        # Os geradores nunca produzem conjunto vazio, então só falta o LB.
        if units < inst.lb:
            continue
        value = units / len(aisles)
        if value > chosen_value:
            chosen = neighbor
            chosen_value = value
            # Se o escolhido já alcança UB / k', nenhum outro vizinho o supera estritamente.
            if not best_improvement or chosen_value >= inst.ub / len(aisles):
                break
    return chosen


def improve(
    inst: Instance,
    filler: OrderFiller,
    solution: Solution,
    deadline: float,
    best_improvement: bool = BEST_IMPROVEMENT,
) -> Solution:
    """Aplica o VND até um ótimo local ou até o prazo.

    Args:
        inst: instância a resolver.
        filler: preenchedor de pedidos da mesma instância.
        solution: solução de partida.
        deadline: instante (`time.perf_counter()`) em que a busca deve parar.
        best_improvement: True escolhe o melhor vizinho de cada vizinhança; False,
            o primeiro que melhora.

    Returns:
        Solução nunca pior que `solution` (ou a própria, se nada melhorar).
        Factível se `solution` for factível.
    """
    ranking = _rank_aisles(inst)
    best = solution
    while time.perf_counter() < deadline:
        neighbor = None
        for generate_moves in (_remove_moves, _swap_moves, _add_moves):
            moves = generate_moves(inst, best, ranking)
            neighbor = _best_neighbor(inst, filler, best, moves, deadline, best_improvement)
            if neighbor is not None:
                break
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
        rng = random.Random(self.seed)
        deadline = time.perf_counter() + self.time_left()
        start = construct(inst, OrderFiller(inst), rng, alpha=0.0, deadline=deadline)
        # Filler novo: o incremental guarda o último candidato avaliado pela gulosa,
        # e o resultado de `fill` depende um pouco do histórico. No dataset a, essa
        # dependência mudou o objetivo da busca em até cerca de 2%, para mais ou para
        # menos (ruído, sem viés); o filler novo só deixa a busca independente da construção.
        return improve(inst, OrderFiller(inst), start, deadline)

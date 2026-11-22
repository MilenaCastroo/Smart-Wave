"""Heurística construtiva gulosa.

Adiciona corredores um a um pelo maior ganho, preenchendo os pedidos com
`OrderFiller.fill` a cada passo, e devolve a melhor razão unidades/corredores
vista no caminho. Com `alpha > 0`, sorteia entre os melhores candidatos e gera
soluções iniciais diferentes para o ILS (issue #4).

Contrato usado pela busca local e pelo ILS (não mudar sem combinar com o grupo):
    construct(inst, filler, rng, alpha, deadline) -> Solution
"""

import random
import time

from wop.filling import OrderFiller
from wop.instance import Instance
from wop.solution import Solution
from wop.solvers.base import Solver

MAX_CANDIDATES = 32
"""Máximo de corredores avaliados com o preenchimento em cada passo."""


def _candidate_aisles(inst: Instance, current: Solution) -> list[int]:
    """Pré-seleciona corredores pelo estoque útil aos pedidos ainda de fora.

    Args:
        inst: instância a resolver.
        current: solução do passo atual.

    Returns:
        Até `MAX_CANDIDATES` corredores, do mais promissor ao menos promissor.
    """
    item_weights = [0] * inst.n_items
    for order_index, order in enumerate(inst.orders):
        if order_index in current.orders:
            continue
        units = inst.order_units[order_index]
        for item, quantity in order.items():
            item_weights[item] += units * quantity

    remaining = set(range(inst.n_aisles)) - current.aisles

    def score(aisle: int) -> int:
        return sum(quantity * item_weights[item] for item, quantity in inst.aisles[aisle].items())

    ranked = sorted(remaining, key=lambda aisle: (-score(aisle), aisle))
    return ranked[:MAX_CANDIDATES]


def _deadline_reached(deadline: float | None) -> bool:
    """Indica se o prazo opcional da construção terminou."""
    return deadline is not None and time.perf_counter() >= deadline


def construct(
    inst: Instance,
    filler: OrderFiller,
    rng: random.Random,
    alpha: float = 0.0,
    deadline: float | None = None,
) -> Solution:
    """Constrói uma solução adicionando corredores pelo maior ganho.

    Args:
        inst: instância a resolver.
        filler: preenchedor de pedidos da mesma instância.
        rng: gerador aleatório com semente (só é usado se `alpha > 0`).
        alpha: 0 escolhe sempre o melhor candidato; 1 sorteia entre todos os candidatos.
        deadline: instante (`time.perf_counter()`) em que a construção deve parar; None para sem limite.

    Returns:
        A melhor solução vista durante a construção.
    """
    current = Solution()
    best = Solution()
    best_objective = 0.0
    found_feasible = False

    while len(current.aisles) < inst.n_aisles:
        if _deadline_reached(deadline):
            break

        next_aisle_count = len(current.aisles) + 1
        if found_feasible and inst.ub / next_aisle_count <= best_objective:
            break

        candidates = _candidate_aisles(inst, current)
        evaluated: list[tuple[int, Solution, float]] = []
        base_aisles = set(current.aisles)
        for aisle in candidates:
            if _deadline_reached(deadline):
                break
            # O preenchedor é incremental e guarda a chamada anterior. Voltar à
            # base impede que um candidato influencie a avaliação do seguinte.
            filler.fill(base_aisles)
            solution = filler.fill(base_aisles | {aisle})
            evaluated.append((aisle, solution, solution.objective(inst)))

        if not evaluated:
            break

        best_value = max(value for _, _, value in evaluated)
        worst_value = min(value for _, _, value in evaluated)
        threshold = best_value - alpha * (best_value - worst_value)
        restricted = [entry for entry in evaluated if entry[2] >= threshold]

        if alpha == 0.0:
            chosen = min(restricted, key=lambda entry: entry[0])
        else:
            chosen = rng.choice(restricted)

        _, current, current_objective = chosen
        if current.is_feasible(inst) and (not found_feasible or current_objective > best_objective):
            best = Solution(orders=set(current.orders), aisles=set(current.aisles))
            best_objective = current_objective
            found_feasible = True

    return best


class GreedySolver(Solver):
    """Construtiva gulosa pura (`alpha = 0`)."""

    name = "greedy"

    def solve(self, inst: Instance) -> Solution:
        """Executa `construct` com `alpha = 0` dentro do limite de tempo.

        Args:
            inst: instância a resolver.

        Returns:
            A melhor solução vista durante a construção.
        """
        filler = OrderFiller(inst)
        rng = random.Random(self.seed)
        deadline = time.perf_counter() + self.time_left()
        return construct(inst, filler, rng, alpha=0.0, deadline=deadline)

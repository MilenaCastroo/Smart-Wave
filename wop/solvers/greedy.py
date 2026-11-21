"""Heurística construtiva gulosa. (A FAZER: issue #2)

Adiciona corredores um a um pelo maior ganho, preenchendo os pedidos com
`OrderFiller.fill` a cada passo, e devolve a melhor razão unidades/corredores
vista no caminho. Com `alpha > 0`, sorteia entre os melhores candidatos e gera
soluções iniciais diferentes para o ILS (issue #4).

Contrato usado pela busca local e pelo ILS (não mudar sem combinar com o grupo):
    construct(inst, filler, rng, alpha, deadline) -> Solution
"""

import random

from wop.filling import OrderFiller
from wop.instance import Instance
from wop.solution import Solution
from wop.solvers.base import Solver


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
    raise NotImplementedError("Construtiva gulosa ainda não implementada")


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
        raise NotImplementedError("Construtiva gulosa ainda não implementada")

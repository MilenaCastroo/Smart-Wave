"""Iterated Local Search (ILS): a meta-heurística do grupo. (A FAZER: issue do ILS)

Repete até acabar o tempo: perturbar a melhor solução (retirar alguns
corredores aleatórios e reconstruir), aplicar a busca local e aceitar o
resultado conforme o critério de aceitação. Usa o gerador aleatório com
`self.seed` para que as execuções sejam reproduzíveis.
"""

from wop.instance import Instance
from wop.solution import Solution
from wop.solvers.base import Solver


class ILSSolver(Solver):
    """ILS com perturbação de corredores e busca local VND."""

    name = "ils"

    def solve(self, inst: Instance) -> Solution:
        """Executa o ILS até o limite de tempo.

        Args:
            inst: instância a resolver.

        Returns:
            A melhor solução encontrada.
        """
        raise NotImplementedError("ILS ainda não implementado")

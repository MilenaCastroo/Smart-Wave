"""Interface comum a todos os solvers.

Todo solver herda de `Solver`, implementa `solve` e é registrado em
`wop/solvers/__init__.py` para ficar disponível no `solve.py`.
"""

import time
from abc import ABC, abstractmethod

from wop.instance import Instance
from wop.solution import Solution

DEFAULT_TIME_LIMIT = 600.0
"""Limite de tempo por instância do desafio oficial, em segundos."""


class Solver(ABC):
    """Base de um solver: guarda os parâmetros comuns e controla o tempo.

    Args:
        time_limit: tempo máximo por instância, em segundos.
        seed: semente do gerador aleatório (para resultados reproduzíveis).
        verbose: se True, `log` imprime mensagens de progresso.
    """

    name: str = "base"

    def __init__(self, time_limit: float = DEFAULT_TIME_LIMIT, seed: int = 0, verbose: bool = False) -> None:
        self.time_limit = time_limit
        self.seed = seed
        self.verbose = verbose
        self._start = 0.0

    def run(self, inst: Instance) -> Solution:
        """Inicia o cronômetro e executa `solve`. Não sobrescrever.

        Args:
            inst: instância a resolver.

        Returns:
            A solução devolvida por `solve`.
        """
        self._start = time.perf_counter()
        return self.solve(inst)

    @abstractmethod
    def solve(self, inst: Instance) -> Solution:
        """Constrói a melhor solução que o solver encontrar dentro do limite de tempo.

        Args:
            inst: instância a resolver.

        Returns:
            A melhor solução encontrada.
        """

    def elapsed(self) -> float:
        """Segundos desde o início de `run`."""
        return time.perf_counter() - self._start

    def time_left(self) -> float:
        """Segundos restantes até o limite de tempo (negativo se estourou)."""
        return self.time_limit - self.elapsed()

    def log(self, msg: str) -> None:
        """Imprime uma mensagem com o tempo decorrido, se `verbose` estiver ligado.

        Args:
            msg: texto a imprimir.
        """
        if self.verbose:
            print(f"[{self.name} {self.elapsed():7.2f}s] {msg}")

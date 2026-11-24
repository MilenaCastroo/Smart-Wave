"""Solvers disponíveis para o `solve.py`. Ao criar um solver novo, registre-o em SOLVERS."""

from wop.solvers.base import Solver
from wop.solvers.baseline import BaselineSolver
from wop.solvers.exact import ExactSolver
from wop.solvers.greedy import GreedySolver
from wop.solvers.ils import ILSSolver
from wop.solvers.local_search import LocalSearchSolver

SOLVERS: dict[str, type[Solver]] = {
    cls.name: cls for cls in (BaselineSolver, GreedySolver, LocalSearchSolver, ILSSolver, ExactSolver)
}

__all__ = ["SOLVERS", "Solver"]

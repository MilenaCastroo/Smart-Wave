"""Solver trivial, usado só para testar o pipeline (leitura, solução, checker).

Visita TODOS os corredores e adiciona pedidos na ordem dos índices enquanto
couberem no UB e houver estoque. Não é a abordagem do grupo: serve como piso
de comparação e para garantir que os scripts funcionam de ponta a ponta.
"""

from collections import defaultdict

from wop.instance import Instance
from wop.solution import Solution
from wop.solvers.base import Solver


class BaselineSolver(Solver):
    """Todos os corredores e pedidos em ordem de índice, enquanto couberem."""

    name = "baseline"

    def solve(self, inst: Instance) -> Solution:
        """Constrói a solução trivial descrita no módulo.

        Args:
            inst: instância a resolver.

        Returns:
            Solução com todos os corredores; infactível se não atingir o LB.
        """
        stock: dict[int, int] = defaultdict(int)
        for aisle in inst.aisles:
            for item, qty in aisle.items():
                stock[item] += qty

        solution = Solution(aisles=set(range(inst.n_aisles)))
        units = 0
        for o, order in enumerate(inst.orders):
            if units + inst.order_units[o] > inst.ub:
                continue
            if all(stock[item] >= qty for item, qty in order.items()):
                for item, qty in order.items():
                    stock[item] -= qty
                solution.orders.add(o)
                units += inst.order_units[o]

        if units < inst.lb:
            self.log(f"não atingiu LB ({units} < {inst.lb}); solução infactível")
        return solution

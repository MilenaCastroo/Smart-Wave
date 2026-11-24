"""Solver exato: modelo de PLI resolvido pelo método de Dinkelbach com o HiGHS.

Modelo (x_o = 1 se o pedido o entra; y_a = 1 se o corredor a é visitado):

    max   sum_o u_o x_o / sum_a y_a
    s.a.  LB <= sum_o u_o x_o <= UB
          sum_o q_oi x_o <= sum_a s_ai y_a     para todo item i
          sum_a y_a >= 1

O objetivo é uma fração, então não cabe direto num PLI. O método de Dinkelbach
resolve uma sequência de PLIs lineares: para uma razão lambda, resolve
F(lambda) = max (sum u_o x_o - lambda * sum y_a). Se F(lambda) > 0, existe
solução com razão maior que lambda, e lambda passa a ser a razão dela; se
F(lambda) = 0, nenhuma solução supera lambda, e lambda é o ótimo provado.
"""

import random
import time

import highspy
import numpy as np

from wop.filling import OrderFiller
from wop.instance import Instance
from wop.solution import Solution
from wop.solvers.base import Solver
from wop.solvers.greedy import construct

GREEDY_TIME_SHARE = 0.1
"""Fração do limite de tempo dada à gulosa que fornece o lambda inicial."""


class ExactSolver(Solver):
    """Dinkelbach sobre o modelo de PLI completo, resolvido com o HiGHS.

    Depois de `run`, `proven_optimal` indica se a solução devolvida é ótima
    provada (o último subproblema mostrou que F(lambda) = 0).

    Args:
        time_limit: tempo máximo por instância, em segundos.
        seed: semente do gerador aleatório (usada só pela gulosa inicial).
        verbose: se True, imprime o progresso e o log do HiGHS.
    """

    name = "exact"

    def __init__(self, time_limit: float = 600.0, seed: int = 0, verbose: bool = False) -> None:
        super().__init__(time_limit=time_limit, seed=seed, verbose=verbose)
        self.proven_optimal = False

    def solve(self, inst: Instance) -> Solution:
        """Executa o Dinkelbach até provar o ótimo ou acabar o tempo.

        Args:
            inst: instância a resolver.

        Returns:
            A melhor solução factível encontrada (vazia se nenhuma foi encontrada).
        """
        self.proven_optimal = False
        orders = _usable_orders(inst)
        highs = self._build_model(inst, orders)

        best = self._initial_solution(inst)
        ratio = best.objective(inst) if best.orders else 0.0
        self.log(f"lambda inicial (gulosa) = {ratio:.4f}")

        n_orders = len(orders)
        aisle_cols = np.arange(n_orders, n_orders + inst.n_aisles, dtype=np.int32)
        iteration = 0
        while self.time_left() > 0:
            iteration += 1
            # Custo -lambda nos corredores; os custos dos pedidos (u_o) não mudam.
            highs.changeColsCost(inst.n_aisles, aisle_cols, np.full(inst.n_aisles, -ratio))
            self._run_subproblem(highs, _to_highs_solution(inst, orders, best) if best.orders else None)

            if highs.getModelStatus() == highspy.HighsModelStatus.kInfeasible:
                self.log("modelo infactível")
                break

            candidate = _from_highs_solution(inst, orders, highs)
            if candidate is not None and candidate.is_feasible(inst) and candidate.objective(inst) > ratio:
                best = candidate
                ratio = candidate.objective(inst)
                self.log(f"iteração {iteration}: lambda = {ratio:.4f}")
                continue

            # Nenhuma solução melhor: o ótimo está provado se o limite superior de
            # F(lambda) for menor que o menor valor positivo possível de F. Sendo
            # lambda = U*/K*, uma solução com U/K > lambda tem U·K* - U*·K >= 1
            # (são inteiros), logo F = U - lambda·K >= 1/K*. A tolerância é metade disso.
            dual_bound = highs.getInfo().mip_dual_bound
            tolerance = 0.5 / len(best.aisles) if best.aisles else 0.0
            self.proven_optimal = bool(best.orders) and dual_bound <= tolerance and _report_is_consistent(highs)
            self.log(f"iteração {iteration}: limite de F = {dual_bound:.6f}, provado = {self.proven_optimal}")
            break

        return best

    def _run_subproblem(self, highs: highspy.Highs, start: highspy.HighsSolution | None) -> None:
        """Resolve o subproblema atual no tempo restante, partindo de `start` se houver.

        A melhor solução tem F(lambda) = 0 e é um bom ponto de partida (na
        a/instance_0007 a prova caiu de mais de 30 s para 14 s). Mas, no HiGHS
        1.16, o ponto de partida às vezes faz o presolve informar objetivo e
        limite dual errados (a/instance_0002); nesse caso, resolve de novo sem ele.

        Args:
            highs: HiGHS com o modelo e os custos da iteração.
            start: solução inicial para o HiGHS, ou None.
        """
        highs.setOptionValue("time_limit", max(self.time_left(), 0.01))
        if start is not None:
            highs.setSolution(start)
        highs.run()
        if start is not None and not _report_is_consistent(highs) and self.time_left() > 0:
            self.log("relatório do HiGHS inconsistente; resolvendo sem ponto de partida")
            highs.clearSolver()
            highs.setOptionValue("time_limit", max(self.time_left(), 0.01))
            highs.run()

    def _initial_solution(self, inst: Instance) -> Solution:
        """Roda a gulosa por uma fração do tempo para obter o lambda inicial.

        Args:
            inst: instância a resolver.

        Returns:
            Solução da gulosa se for factível; senão, solução vazia (lambda = 0).
        """
        deadline = time.perf_counter() + GREEDY_TIME_SHARE * self.time_left()
        solution = construct(inst, OrderFiller(inst), random.Random(self.seed), 0.0, deadline)
        return solution if solution.is_feasible(inst) else Solution()

    def _build_model(self, inst: Instance, orders: list[int]) -> highspy.Highs:
        """Monta o PLI com uma coluna por pedido utilizável e uma por corredor.

        Linhas: uma por item pedido (demanda - estoque <= 0), a das unidades
        (LB <= U <= UB) e a dos corredores (sum y_a >= 1). Os custos dos
        corredores são preenchidos a cada iteração do Dinkelbach.

        Args:
            inst: instância a resolver.
            orders: pedidos que viram variáveis (os demais ficam fora da wave).

        Returns:
            O HiGHS com o modelo carregado.
        """
        item_row: dict[int, int] = {}
        for o in orders:
            for item in inst.orders[o]:
                item_row.setdefault(item, len(item_row))
        units_row = len(item_row)
        aisles_row = units_row + 1

        starts, index, value = [0], [], []
        for o in orders:
            for item, qty in inst.orders[o].items():
                index.append(item_row[item])
                value.append(qty)
            index.append(units_row)
            value.append(inst.order_units[o])
            starts.append(len(index))
        for aisle in inst.aisles:
            for item, qty in aisle.items():
                if item in item_row:
                    index.append(item_row[item])
                    value.append(-qty)
            index.append(aisles_row)
            value.append(1)
            starts.append(len(index))

        n_cols = len(orders) + inst.n_aisles
        lp = highspy.HighsLp()
        lp.num_col_ = n_cols
        lp.num_row_ = aisles_row + 1
        lp.sense_ = highspy.ObjSense.kMaximize
        lp.col_cost_ = np.array([inst.order_units[o] for o in orders] + [0.0] * inst.n_aisles, dtype=float)
        lp.col_lower_ = np.zeros(n_cols)
        lp.col_upper_ = np.ones(n_cols)
        lp.row_lower_ = np.array([-np.inf] * len(item_row) + [inst.lb, 1], dtype=float)
        lp.row_upper_ = np.array([0.0] * len(item_row) + [inst.ub, np.inf], dtype=float)
        lp.a_matrix_.format_ = highspy.MatrixFormat.kColwise
        lp.a_matrix_.start_ = np.array(starts, dtype=np.int32)
        lp.a_matrix_.index_ = np.array(index, dtype=np.int32)
        lp.a_matrix_.value_ = np.array(value, dtype=float)
        lp.integrality_ = [highspy.HighsVarType.kInteger] * n_cols

        highs = highspy.Highs()
        highs.setOptionValue("output_flag", self.verbose)
        highs.passModel(lp)
        return highs


def _usable_orders(inst: Instance) -> list[int]:
    """Pedidos que cabem no estoque de todos os corredores juntos e no UB.

    Os outros nunca entram numa solução factível; tirá-los diminui o modelo.

    Args:
        inst: instância do problema.

    Returns:
        Índices dos pedidos utilizáveis, em ordem crescente.
    """
    total_stock: dict[int, int] = {}
    for aisle in inst.aisles:
        for item, qty in aisle.items():
            total_stock[item] = total_stock.get(item, 0) + qty
    return [
        o
        for o in range(inst.n_orders)
        if inst.order_units[o] <= inst.ub
        and all(total_stock.get(item, 0) >= qty for item, qty in inst.orders[o].items())
    ]


def _report_is_consistent(highs: highspy.Highs) -> bool:
    """Confere se o objetivo informado pelo HiGHS bate com o recalculado da solução.

    No HiGHS 1.16, passar uma solução inicial com `setSolution` às vezes faz o
    presolve informar objetivo e limite dual errados (a/instance_0002). Como o
    limite dual prova o ótimo, só confiamos nele quando o relatório é consistente.

    Args:
        highs: HiGHS depois de `run`.

    Returns:
        True se o objetivo informado e o recalculado coincidem.
    """
    values = np.asarray(highs.getSolution().col_value)
    recomputed = float(values @ np.asarray(highs.getLp().col_cost_))
    return abs(recomputed - highs.getInfo().objective_function_value) <= 1e-6 * max(1.0, abs(recomputed))


def _to_highs_solution(inst: Instance, orders: list[int], solution: Solution) -> highspy.HighsSolution:
    """Converte uma `Solution` em valores das colunas do modelo.

    Args:
        inst: instância do problema.
        orders: pedidos que são colunas do modelo, na ordem das colunas.
        solution: solução a converter.

    Returns:
        Solução no formato do HiGHS, para ser usada como ponto de partida.
    """
    values = [1.0 if o in solution.orders else 0.0 for o in orders]
    values += [1.0 if a in solution.aisles else 0.0 for a in range(inst.n_aisles)]
    highs_solution = highspy.HighsSolution()
    highs_solution.col_value = values
    return highs_solution


def _from_highs_solution(inst: Instance, orders: list[int], highs: highspy.Highs) -> Solution | None:
    """Lê a solução corrente do HiGHS como uma `Solution`.

    Args:
        inst: instância do problema.
        orders: pedidos que são colunas do modelo, na ordem das colunas.
        highs: HiGHS depois de `run`.

    Returns:
        A solução, ou None se o HiGHS não encontrou nenhuma solução factível.
    """
    if not highs.getInfo().primal_solution_status:
        return None
    values = highs.getSolution().col_value
    chosen = {o for o, v in zip(orders, values) if v > 0.5}
    aisles = {a for a in range(inst.n_aisles) if values[len(orders) + a] > 0.5}
    # O modelo pode marcar corredores inúteis quando lambda = 0 (custo zero);
    # mantê-los é factível, e o Dinkelbach os elimina nas iterações seguintes.
    return Solution(orders=chosen, aisles=aisles)

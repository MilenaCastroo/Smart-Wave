"""Reotimiza os pedidos de uma solução mantendo seus corredores fixos."""

import highspy
import numpy as np

from wop.instance import Instance
from wop.solution import Solution


def refine(inst: Instance, solution: Solution, time_limit: float) -> Solution:
    """Maximiza as unidades dos pedidos para os corredores já escolhidos.

    Args:
        inst: instância do problema.
        solution: solução cujos corredores serão mantidos.
        time_limit: tempo máximo dado ao HiGHS, em segundos.

    Returns:
        Solução factível e melhor, quando encontrada; caso contrário, a
        solução original.
    """
    if not solution.aisles or time_limit <= 0:
        return solution

    stock = _stock_for_aisles(inst, solution.aisles)
    orders = _usable_orders(inst, stock)
    if not orders:
        return solution

    highs = _build_model(inst, orders, stock, time_limit)
    _set_initial_solution(highs, orders, solution)
    highs.run()

    candidate = _read_solution(highs, orders, solution.aisles)
    if candidate is None or not candidate.is_feasible(inst):
        return solution
    if candidate.objective(inst) <= solution.objective(inst):
        return solution
    return candidate


def _stock_for_aisles(inst: Instance, aisles: set[int]) -> dict[int, int]:
    """Soma o estoque disponível nos corredores fixados.

    Args:
        inst: instância do problema.
        aisles: corredores que permanecerão na solução.

    Returns:
        Quantidade disponível de cada item.
    """
    stock: dict[int, int] = {}
    for aisle in aisles:
        for item, qty in inst.aisles[aisle].items():
            stock[item] = stock.get(item, 0) + qty
    return stock


def _usable_orders(inst: Instance, stock: dict[int, int]) -> list[int]:
    """Seleciona pedidos que podem caber individualmente no estoque e no UB.

    Args:
        inst: instância do problema.
        stock: estoque somado dos corredores fixos.

    Returns:
        Índices dos pedidos que devem virar variáveis do modelo.
    """
    return [
        order
        for order in range(inst.n_orders)
        if inst.order_units[order] <= inst.ub
        and all(stock.get(item, 0) >= qty for item, qty in inst.orders[order].items())
    ]


def _build_model(
    inst: Instance,
    orders: list[int],
    stock: dict[int, int],
    time_limit: float,
) -> highspy.Highs:
    """Monta a PLI binária que escolhe pedidos para um estoque fixo.

    Args:
        inst: instância do problema.
        orders: pedidos que viram variáveis binárias.
        stock: estoque somado dos corredores fixos.
        time_limit: tempo máximo do HiGHS, em segundos.

    Returns:
        Modelo pronto para ser resolvido.
    """
    item_row: dict[int, int] = {}
    for order in orders:
        for item in inst.orders[order]:
            item_row.setdefault(item, len(item_row))
    units_row = len(item_row)

    starts, indices, values = [0], [], []
    for order in orders:
        for item, qty in inst.orders[order].items():
            indices.append(item_row[item])
            values.append(qty)
        indices.append(units_row)
        values.append(inst.order_units[order])
        starts.append(len(indices))

    lp = highspy.HighsLp()
    lp.num_col_ = len(orders)
    lp.num_row_ = units_row + 1
    lp.sense_ = highspy.ObjSense.kMaximize
    lp.col_cost_ = np.array([inst.order_units[order] for order in orders], dtype=float)
    lp.col_lower_ = np.zeros(len(orders))
    lp.col_upper_ = np.ones(len(orders))
    lp.row_lower_ = np.array([-np.inf] * len(item_row) + [inst.lb], dtype=float)
    lp.row_upper_ = np.array([stock[item] for item in item_row] + [inst.ub], dtype=float)
    lp.a_matrix_.format_ = highspy.MatrixFormat.kColwise
    lp.a_matrix_.start_ = np.array(starts, dtype=np.int32)
    lp.a_matrix_.index_ = np.array(indices, dtype=np.int32)
    lp.a_matrix_.value_ = np.array(values, dtype=float)
    lp.integrality_ = [highspy.HighsVarType.kInteger] * len(orders)

    highs = highspy.Highs()
    highs.setOptionValue("output_flag", False)
    highs.setOptionValue("time_limit", time_limit)
    highs.passModel(lp)
    return highs


def _set_initial_solution(highs: highspy.Highs, orders: list[int], solution: Solution) -> None:
    """Entrega os pedidos atuais ao HiGHS como ponto de partida.

    Args:
        highs: modelo que será resolvido.
        orders: pedidos representados pelas colunas, na mesma ordem.
        solution: solução original.
    """
    start = highspy.HighsSolution()
    start.col_value = [1.0 if order in solution.orders else 0.0 for order in orders]
    highs.setSolution(start)


def _read_solution(
    highs: highspy.Highs,
    orders: list[int],
    aisles: set[int],
) -> Solution | None:
    """Converte a melhor resposta do HiGHS para a representação do projeto.

    Args:
        highs: HiGHS depois da resolução.
        orders: pedidos representados pelas colunas, na mesma ordem.
        aisles: corredores que devem ser preservados.

    Returns:
        Solução encontrada, ou None quando não existe resposta factível.
    """
    if not highs.getInfo().primal_solution_status:
        return None
    values = highs.getSolution().col_value
    chosen = {order for order, value in zip(orders, values) if value > 0.5}
    return Solution(orders=chosen, aisles=set(aisles))

"""Testes de objetivo, validação e escrita de soluções."""

from checker import WaveOrderPicking

from wop import Instance, Solution
from wop.solvers.baseline import BaselineSolver


def test_best_known_solution_is_feasible(tiny_path):
    """Pedidos 1 e 2 no corredor 4 dão objetivo 5,0 (a referência oficial)."""
    inst = Instance.from_file(tiny_path)
    solution = Solution(orders={1, 2}, aisles={4})
    assert solution.is_feasible(inst)
    assert solution.objective(inst) == 5.0


def test_detects_infeasible_solutions(tiny_path):
    """Acusa falta de estoque, unidades abaixo do LB e ausência de corredores."""
    inst = Instance.from_file(tiny_path)
    assert not Solution(orders={0, 3}, aisles={4}).is_feasible(inst)  # corredor 4 não tem item 0
    assert not Solution(orders={4}, aisles={4}).is_feasible(inst)  # 1 unidade < LB
    assert not Solution(orders={1, 2}, aisles=set()).is_feasible(inst)


def test_write_and_read_round_trip(tmp_path):
    """Grava no formato oficial (índices ordenados) e lê de volta a mesma solução."""
    solution = Solution(orders={3, 1}, aisles={2})
    out = tmp_path / "sol.txt"
    solution.write(out)
    assert out.read_text() == "2\n1\n3\n1\n2\n"
    assert Solution.from_file(out) == solution


def test_agrees_with_official_checker(tiny_path, tmp_path):
    """Factibilidade e objetivo coincidem com os do checker oficial."""
    inst = Instance.from_file(tiny_path)
    solution = BaselineSolver().run(inst)
    out = tmp_path / "sol.txt"
    solution.write(out)

    checker = WaveOrderPicking()
    checker.read_input(str(tiny_path))
    orders, aisles = checker.read_output(str(out))
    assert checker.is_solution_feasible(orders, aisles) == solution.is_feasible(inst)
    assert abs(checker.compute_objective_function(orders, aisles) - solution.objective(inst)) < 1e-9

"""Testes unitários para a agregação de métricas no evaluate.py."""

from evaluate import summarize


def test_summarize_sums_objectives() -> None:
    """Verifica a soma bruta dos objetivos e das referências por dataset."""
    rows = [
        {"dataset": "a", "instance": "inst1", "feasible": "sim", "objective": 2.0, "reference": 4.0, "pct_of_reference": 50.0},
        {"dataset": "a", "instance": "inst2", "feasible": "sim", "objective": 3.0, "reference": 6.0, "pct_of_reference": 50.0},
    ]
    summary = summarize(rows)
    assert summary["a"]["sum_objective"] == 5.0
    assert summary["a"]["sum_reference"] == 10.0


def test_summarize_mean_pct() -> None:
    """Verifica o cálculo da média percentual em relação à referência."""
    rows = [
        {"dataset": "a", "instance": "inst1", "feasible": "sim", "objective": 2.0, "reference": 4.0, "pct_of_reference": 50.0},
        {"dataset": "a", "instance": "inst2", "feasible": "sim", "objective": 3.0, "reference": 6.0, "pct_of_reference": 50.0},
    ]
    summary = summarize(rows)
    assert summary["a"]["mean_pct"] == 50.0

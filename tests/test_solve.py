"""Testes do registro de tempos do solve.py."""

import csv
from pathlib import Path

from solve import TIMES_FIELDS, record_time


def _row(instance: str, elapsed: float) -> dict:
    """Monta uma linha de tempos com valores fixos, mudando só instância e tempo."""
    return {
        "dataset": "a",
        "instance": instance,
        "solver": "ils",
        "seed": 0,
        "time_limit": 600.0,
        "elapsed": elapsed,
        "objective": 1.0,
    }


def _read(path: Path) -> list[dict]:
    """Lê o CSV de tempos."""
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_record_time_creates_file(tmp_path: Path) -> None:
    """A primeira gravação cria o arquivo com cabeçalho e uma linha."""
    times_file = tmp_path / "tempos.csv"
    record_time(times_file, _row("instance_0001", 10.0))
    rows = _read(times_file)
    assert list(rows[0]) == TIMES_FIELDS
    assert len(rows) == 1


def test_record_time_replaces_same_instance(tmp_path: Path) -> None:
    """Gravar de novo a mesma instância substitui a linha e mantém as outras."""
    times_file = tmp_path / "tempos.csv"
    record_time(times_file, _row("instance_0001", 10.0))
    record_time(times_file, _row("instance_0002", 20.0))
    record_time(times_file, _row("instance_0001", 30.0))
    rows = _read(times_file)
    assert [(r["instance"], r["elapsed"]) for r in rows] == [("instance_0001", "30.0"), ("instance_0002", "20.0")]

"""Configuração comum dos testes: caminhos do projeto e instância pequena de exemplo."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))


@pytest.fixture
def tiny_path() -> Path:
    """Caminho da menor instância (5 pedidos, 5 itens, 5 corredores, LB=5, UB=12)."""
    return ROOT / "data" / "instances" / "a" / "instance_0020.txt"

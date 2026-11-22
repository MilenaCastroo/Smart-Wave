"""Configuração comum dos testes: caminhos do projeto e instância pequena de exemplo."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from wop import Instance  # noqa: E402 (depende do sys.path acima)


@pytest.fixture
def tiny_path() -> Path:
    """Caminho da menor instância (5 pedidos, 5 itens, 5 corredores, LB=5, UB=12)."""
    return ROOT / "data" / "instances" / "a" / "instance_0020.txt"


@pytest.fixture
def tiny(tiny_path) -> Instance:
    """Instância a/instance_0020 (5 pedidos, 5 corredores, LB=5, UB=12; ótimo 5,0)."""
    return Instance.from_file(tiny_path)

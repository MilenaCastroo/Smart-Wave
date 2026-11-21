"""Pacote do trabalho de APA: Wave Order Picking (desafio SBPO 2025).

Módulos:
    instance: leitura de uma instância do problema.
    solution: solução (pedidos e corredores), objetivo, validação e escrita.
    filling: escolha de pedidos para um conjunto fixo de corredores.
    solvers: algoritmos que constroem soluções (baseline, gulosa, busca local, ILS).
"""

from wop.instance import Instance
from wop.solution import Solution

__all__ = ["Instance", "Solution"]

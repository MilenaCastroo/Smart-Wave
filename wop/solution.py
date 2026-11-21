"""Representação, validação e escrita de uma solução.

Formato do arquivo de saída (exigido pelo checker oficial):

    n           nº de pedidos selecionados
    o_1 ...     índice de cada pedido (n linhas)
    m           nº de corredores visitados
    a_1 ...     índice de cada corredor (m linhas)

Função objetivo: total de unidades coletadas / nº de corredores visitados.
"""

from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from wop.instance import Instance


@dataclass
class Solution:
    """Uma wave: pedidos selecionados e corredores visitados.

    Attributes:
        orders: índices dos pedidos selecionados.
        aisles: índices dos corredores visitados.
    """

    orders: set[int] = field(default_factory=set)
    aisles: set[int] = field(default_factory=set)

    def total_units(self, inst: Instance) -> int:
        """Soma das unidades dos pedidos selecionados.

        Args:
            inst: instância à qual a solução se refere.

        Returns:
            Total de unidades coletadas.
        """
        return sum(inst.order_units[o] for o in self.orders)

    def objective(self, inst: Instance) -> float:
        """Valor da função objetivo (unidades / corredores), ou 0 se não há corredores.

        Args:
            inst: instância à qual a solução se refere.

        Returns:
            Valor do objetivo. Não verifica factibilidade.
        """
        if not self.aisles:
            return 0.0
        return self.total_units(inst) / len(self.aisles)

    def violations(self, inst: Instance) -> list[str]:
        """Lista as restrições violadas. Mesmas regras do checker oficial, porém mais rápido.

        Args:
            inst: instância à qual a solução se refere.

        Returns:
            Mensagens descrevendo cada violação; lista vazia se a solução é factível.
        """
        problems: list[str] = []

        units = self.total_units(inst)
        if not (inst.lb <= units <= inst.ub):
            problems.append(f"unidades={units} fora de [LB={inst.lb}, UB={inst.ub}]")
        if not self.aisles:
            problems.append("nenhum corredor visitado")

        demand: dict[int, int] = defaultdict(int)
        for o in self.orders:
            for item, qty in inst.orders[o].items():
                demand[item] += qty

        supply: dict[int, int] = defaultdict(int)
        for a in self.aisles:
            for item, qty in inst.aisles[a].items():
                supply[item] += qty

        for item, qty in demand.items():
            if qty > supply[item]:
                problems.append(f"item {item}: demanda {qty} > estoque {supply[item]}")

        return problems

    def is_feasible(self, inst: Instance) -> bool:
        """Indica se a solução respeita todas as restrições.

        Args:
            inst: instância à qual a solução se refere.

        Returns:
            True se não há violações.
        """
        return not self.violations(inst)

    def write(self, path: str | Path) -> None:
        """Grava a solução no formato oficial, criando as pastas necessárias.

        Args:
            path: caminho do arquivo de saída.
        """
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        lines = [str(len(self.orders)), *map(str, sorted(self.orders))]
        lines += [str(len(self.aisles)), *map(str, sorted(self.aisles))]
        path.write_text("\n".join(lines) + "\n")

    @classmethod
    def from_file(cls, path: str | Path) -> "Solution":
        """Lê uma solução no formato oficial.

        Args:
            path: caminho do arquivo de solução.

        Returns:
            A solução lida.
        """
        tokens = Path(path).read_text().split()
        n = int(tokens[0])
        orders = {int(t) for t in tokens[1 : 1 + n]}
        m = int(tokens[1 + n])
        aisles = {int(t) for t in tokens[2 + n : 2 + n + m]}
        return cls(orders, aisles)

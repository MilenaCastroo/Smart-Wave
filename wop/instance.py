"""Leitura e representação de uma instância do Wave Order Picking Problem.

Formato do arquivo de entrada (igual ao do desafio oficial):

    o i a                       nº de pedidos, nº de itens, nº de corredores
    k  item qtd  item qtd ...   uma linha por pedido (o linhas)
    l  item qtd  item qtd ...   uma linha por corredor (a linhas)
    LB UB                       limites inferior e superior de unidades da wave
"""

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Instance:
    """Dados de uma instância. Pedidos, itens e corredores são indexados a partir de 0.

    Attributes:
        name: nome do arquivo sem extensão (ex.: "instance_0001").
        n_orders: número de pedidos.
        n_items: número de itens distintos.
        n_aisles: número de corredores.
        orders: orders[o][item] = unidades do item pedidas pelo pedido o.
        aisles: aisles[a][item] = unidades do item disponíveis no corredor a.
        lb: limite inferior de unidades da wave.
        ub: limite superior de unidades da wave.
        order_units: total de unidades de cada pedido (calculado automaticamente).
    """

    name: str
    n_orders: int
    n_items: int
    n_aisles: int
    orders: list[dict[int, int]]
    aisles: list[dict[int, int]]
    lb: int
    ub: int
    order_units: list[int] = field(default_factory=list)

    def __post_init__(self) -> None:
        """Calcula o total de unidades de cada pedido, se não informado."""
        if not self.order_units:
            self.order_units = [sum(order.values()) for order in self.orders]

    @classmethod
    def from_file(cls, path: str | Path) -> "Instance":
        """Lê uma instância no formato oficial.

        Args:
            path: caminho do arquivo .txt da instância.

        Returns:
            A instância lida.
        """
        path = Path(path)
        lines = path.read_text().split("\n")
        n_orders, n_items, n_aisles = map(int, lines[0].split())

        orders = [_parse_item_line(lines[1 + j]) for j in range(n_orders)]
        aisles = [_parse_item_line(lines[1 + n_orders + j]) for j in range(n_aisles)]
        lb, ub = map(int, lines[1 + n_orders + n_aisles].split())

        return cls(path.stem, n_orders, n_items, n_aisles, orders, aisles, lb, ub)

    def __repr__(self) -> str:
        """Resumo legível da instância (sem listar pedidos e corredores)."""
        return (
            f"Instance({self.name}: {self.n_orders} pedidos, {self.n_items} itens, "
            f"{self.n_aisles} corredores, LB={self.lb}, UB={self.ub})"
        )


def _parse_item_line(line: str) -> dict[int, int]:
    """Converte uma linha "k item qtd item qtd ..." em um dicionário {item: qtd}."""
    values = list(map(int, line.split()))
    count = values[0]
    return {values[2 * j + 1]: values[2 * j + 2] for j in range(count)}

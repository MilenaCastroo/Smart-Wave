# CLAUDE.md

Trabalho final de APA: resolver o Wave Order Picking Problem (desafio Mercado Livre / SBPO 2025) em Python. Escolher pedidos e corredores para maximizar unidades coletadas / nº de corredores visitados, com unidades em `[LB, UB]` e estoque dos corredores cobrindo a demanda de cada item. Enunciado e critérios de avaliação: `docs/ENUNCIADO.md`. Prazo: 26/11/2026.

Convenções do grupo (commits, branches, docstrings, SOLID, YAGNI, textos): @CONTRIBUTING.md

## Abordagem decidida

Meta-heurística sobre os corredores (poucos, até 483) com preenchimento guloso de pedidos (muitos, até 68 mil): `OrderFiller` escolhe os pedidos para um conjunto de corredores; a gulosa constrói; a busca local VND (remover, trocar, adicionar corredor) melhora; o ILS (perturbação + busca local) é o solver final. PLI/Dinkelbach é melhoria opcional (issue #6), fora das 5 issues principais, usada para comparar com o ILS no mesmo tempo de execução. Não proponha outra abordagem sem pedido explícito.

## Comandos

- Testes: `python -m pytest`
- Resolver: `python solve.py --solver <baseline|greedy|local_search|ils> --dataset <a|b|x> [--instance instance_0001] [--time-limit 60] [--keep-best]`
- Avaliar com o checker oficial: `python evaluate.py [--dataset a]` (gera `results/resultados.csv`)
- Checar uma solução: `python tools/checker.py data/instances/a/instance_0001.txt solutions/a/instance_0001.txt`

Durante o desenvolvimento use `--time-limit` baixo (30 a 60 s) e uma pasta `--out` temporária; 600 s nas 50 instâncias levam cerca de 8 h. O professor confirmou que não há limite de tempo (o programa só precisa terminar): 600 s é o padrão do grupo, e rodadas mais longas com `--keep-best` são permitidas, desde que se registre o tempo usado em cada resultado.

## Arquitetura

- `wop/instance.py` lê a instância; `wop/solution.py` calcula objetivo, valida e grava no formato oficial.
- Contratos entre as issues (não mudar a assinatura sem combinar com o grupo): `OrderFiller(inst).fill(aisles) -> Solution` em `wop/filling.py`; `construct(inst, filler, rng, alpha, deadline)` em `wop/solvers/greedy.py`; `improve(inst, filler, solution, deadline)` em `wop/solvers/local_search.py`. Otimizações (ex.: incremental) ficam escondidas dentro de `fill`.
- `wop/solvers/`: cada solver herda de `Solver` (`base.py`), implementa `solve`, respeita `self.time_left()` e é registrado em `SOLVERS` (`__init__.py`). `baseline.py` só testa o pipeline.
- Dependências: `instance` ← `solution` ← `filling` ← `solvers`. Pacote `wop` não importa `solve.py`, `evaluate.py` nem `tools/`, e solvers não leem nem gravam arquivos.
- Dados oficiais: `data/instances/{a,b,x}/` e `data/best_objectives.csv`. Soluções entregues: `solutions/{a,b,x}/<instância>.txt`.

## Não fazer

- Não alterar `tools/checker.py` nem os arquivos em `data/` (são oficiais).
- Não gravar solução infactível em `solutions/` (vale zero); usar `--keep-best`.
- Não adicionar dependência sem necessidade real; se adicionar, registrar em `requirements.txt` na mesma mudança.
- Não commitar sem a aprovação explícita de quem pediu a tarefa, e nunca adicionar linha `Co-Authored-By` sem autorização expressa.
- Não usar travessão (—) em nenhum texto.

## Pronto

Uma tarefa está pronta quando `python -m pytest` passa, `python evaluate.py` não mostra solução infactível e os critérios de aceite da issue foram cumpridos.

# Wave Order Picking (SBPO 2025): Trabalho de APA

Trabalho final da disciplina de Análise e Projeto de Algoritmos: resolver o Problema de Separação de Pedidos por Ondas (*Wave Order Picking Problem*) do desafio Mercado Livre / SBPO 2025. O enunciado completo está em [docs/ENUNCIADO.md](docs/ENUNCIADO.md).

**Prazo de entrega:** 26/11/2026.

## O problema

Escolher um subconjunto de pedidos (a *wave*) e um subconjunto de corredores do armazém para **maximizar unidades coletadas / nº de corredores visitados**, respeitando:

- o total de unidades da wave entre `LB` e `UB`;
- para cada item, a soma pedida pelos pedidos escolhidos não pode exceder o estoque somado dos corredores visitados.

## Abordagem

As instâncias têm poucos corredores (até 483) e muitos pedidos (até 68 mil). Por isso, a busca é feita sobre os **corredores**, e os pedidos de cada conjunto de corredores são escolhidos por um preenchimento guloso (`wop/filling.py`). Sobre isso: heurística construtiva gulosa, busca local VND e a meta-heurística **ILS** (*Iterated Local Search*).

## Estrutura

```
.
├── data/instances/{a,b,x}/   instâncias oficiais do desafio
├── data/best_objectives.csv  valores de referência (melhores conhecidos)
├── docs/ENUNCIADO.md         enunciado do trabalho
├── tools/checker.py          checker OFICIAL (não modificar)
├── wop/
│   ├── instance.py           leitura da instância
│   ├── solution.py           solução: objetivo, validação e escrita
│   ├── filling.py            escolha de pedidos para corredores fixos
│   └── solvers/              baseline, gulosa, busca local e ILS
├── solutions/{a,b,x}/        soluções finais (entregável)
├── results/                  tabelas geradas pelo evaluate.py
├── tests/                    testes (pytest)
├── solve.py                  roda um solver e grava as soluções
└── evaluate.py               valida com o checker oficial e compara com as referências
```

## Como rodar

Requisito: Python 3.13 (ver [CONTRIBUTING.md](CONTRIBUTING.md) para preparar o ambiente).

```bash
python solve.py --solver baseline --dataset a                        # todas as instâncias do dataset a
python solve.py --solver ils --dataset b --instance instance_0003 -v # uma instância
python solve.py --solver ils --dataset x --time-limit 60 --keep-best # só grava se for melhor
python evaluate.py                                                   # checker oficial + comparação
python -m pytest                                                     # testes
```

As soluções vão para `solutions/<dataset>/<instância>.txt`. O `evaluate.py` gera `results/resultados.csv` com a porcentagem da referência atingida por instância e a média por dataset. Para validar uma solução isolada: `python tools/checker.py data/instances/a/instance_0001.txt solutions/a/instance_0001.txt`.

## Como contribuir

Fluxo de branches, padrão de commits, convenções de código e checklist de PR: [CONTRIBUTING.md](CONTRIBUTING.md).

## Referências

- Repositório oficial: [mercadolibre/challenge-sbpo-2025](https://github.com/mercadolibre/challenge-sbpo-2025)
- Descrição do problema: [pt_problem_description.pdf](https://github.com/mercadolibre/challenge-sbpo-2025/blob/master/docs/pt_problem_description.pdf)
- Resultados da fase final: [final_phase.pdf](https://github.com/mercadolibre/challenge-sbpo-2025/blob/master/results/final_phase.pdf)

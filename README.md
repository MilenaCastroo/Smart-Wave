<h1 align="center">SmartWave</h1>

<p align="center">
  <strong>Uma onda construída de forma inteligente.</strong><br>
  Separação de pedidos por ondas (<em>Wave Order Picking</em>) do desafio Mercado Livre / SBPO 2025.
</p>

<p align="center">
  <a href=".python-version"><img src="https://img.shields.io/badge/Python-3.13-0E6BA8?style=for-the-badge&amp;logo=python&amp;logoColor=white&amp;labelColor=0A2342" alt="Python 3.13"></a>
  <a href="requirements.txt"><img src="https://img.shields.io/badge/NumPy-2-0E6BA8?style=for-the-badge&amp;logo=numpy&amp;logoColor=white&amp;labelColor=0A2342" alt="NumPy 2"></a>
  <a href="requirements.txt"><img src="https://img.shields.io/badge/pytest-8-0E6BA8?style=for-the-badge&amp;logo=pytest&amp;logoColor=white&amp;labelColor=0A2342" alt="pytest 8"></a>
  <br>
  <a href="https://github.com/mercadolibre/challenge-sbpo-2025"><img src="https://img.shields.io/badge/Desafio-SBPO_2025-0E6BA8?style=for-the-badge&amp;labelColor=0A2342" alt="Desafio SBPO 2025"></a>
  <a href="#abordagem"><img src="https://img.shields.io/badge/Meta--heur%C3%ADstica-ILS-0E6BA8?style=for-the-badge&amp;labelColor=0A2342" alt="Meta-heurística ILS"></a>
</p>

<p align="center">
  <a href="#sobre-o-projeto">Sobre</a> ·
  <a href="#o-problema">O problema</a> ·
  <a href="#abordagem">Abordagem</a> ·
  <a href="#tecnologias">Tecnologias</a> ·
  <a href="#como-executar">Como executar</a> ·
  <a href="#documentação">Documentação</a> ·
  <a href="#membros-do-grupo">Equipe</a>
</p>

## Sobre o projeto

O SmartWave é o trabalho final da disciplina de Análise e Projeto de Algoritmos. O nome traduz a ideia central do projeto: montar uma onda (*wave*) de pedidos de forma inteligente, coletando o máximo de unidades com o mínimo de deslocamento pelo armazém.

O problema vem do desafio promovido pelo Mercado Livre em parceria com o Simpósio Brasileiro de Pesquisa Operacional (SBPO 2025). A nota do trabalho combina a qualidade das soluções, comparada entre os grupos da turma e com os valores de referência oficiais, e uma apresentação de ao menos 10 minutos e de até 20 minutos. O enunciado completo está em [docs/ENUNCIADO.md](docs/ENUNCIADO.md).

## O problema

Um armazém tem corredores com estoque de vários itens e recebe pedidos de clientes. Uma onda é um subconjunto de pedidos coletados juntos, visitando um subconjunto de corredores. O objetivo é **maximizar unidades coletadas / número de corredores visitados**, respeitando duas restrições:

- o total de unidades da onda fica entre os limites `LB` e `UB` da instância;
- para cada item, a soma pedida pelos pedidos da onda não passa do estoque somado dos corredores visitados.

Uma solução inválida vale zero na instância, por isso toda solução é conferida com o validador oficial (`tools/checker.py`). As 50 instâncias oficiais estão em três conjuntos: a (20 instâncias, até 12 mil pedidos), b (15, até 45 mil pedidos) e x (15, até 68 mil pedidos), sempre com no máximo 483 corredores.

## Abordagem

Como há poucos corredores e muitos pedidos, a busca é feita sobre os **corredores**, e os pedidos de cada conjunto de corredores são escolhidos por um preenchimento guloso. Sobre essa base, o projeto é montado em camadas; cada camada já entrega soluções válidas sozinha.

| Camada | Módulo | O que faz | Issue |
| --- | --- | --- | --- |
| Preenchimento de pedidos | [`wop/filling.py`](wop/filling.py) | Escolhe os pedidos para um conjunto fixo de corredores, de forma incremental | #1 |
| Construtiva gulosa | [`wop/solvers/greedy.py`](wop/solvers/greedy.py) | Adiciona corredores pelo maior ganho e guarda a melhor razão vista; versão aleatorizada para o ILS | #2 |
| Busca local VND | [`wop/solvers/local_search.py`](wop/solvers/local_search.py) | Remove, troca e adiciona corredores enquanto houver melhora | #3 |
| ILS (*Iterated Local Search*) | [`wop/solvers/ils.py`](wop/solvers/ils.py) | Perturba a solução atual (retira corredores sorteados e adiciona um), aplica a busca local, aceita o resultado se não for pior e repete até o tempo acabar | #4 |
| Comparação com PLI (opcional) | `wop/solvers/exact.py` | Método de Dinkelbach com HiGHS, para comparar com o ILS no mesmo tempo de execução | #6 |
| Refinamento com PLI (opcional) | [`wop/refine.py`](wop/refine.py) | Mantém os corredores da solução final e escolhe de novo os pedidos com HiGHS, para coletar mais unidades | #7 |

O tempo padrão é de 600 s por instância, o mesmo do desafio oficial. O professor confirmou que não há limite de tempo; rodadas mais longas são permitidas, desde que se registre o tempo usado em cada resultado.

## Base implementada

Todas as camadas principais estão prontas e testadas: a leitura de instâncias ([`wop/instance.py`](wop/instance.py)), a representação, validação e escrita de soluções ([`wop/solution.py`](wop/solution.py)), o preenchimento incremental de pedidos, a construtiva gulosa, a busca local VND e o ILS, com os parâmetros calibrados pelo [`calibrate_ils.py`](calibrate_ils.py) (`strength=2`, `accept_equal=True`). A pasta [`solutions/`](solutions/) tem uma solução válida para cada uma das 50 instâncias; cada rodada com `--keep-best` só substitui uma solução quando encontra outra factível e melhor.

## Tecnologias

| Parte | Tecnologias | Uso no projeto |
| --- | --- | --- |
| Linguagem | **Python 3.13** | Todo o código, com a versão padronizada em [.python-version](.python-version). |
| Validação oficial | **NumPy 2** e **checker.py** | O validador oficial do desafio, sem alterações, usado pelo [`evaluate.py`](evaluate.py). |
| Testes | **pytest 8** | Testes automáticos em [`tests/`](tests/), com instâncias pequenas e resultados conhecidos. |
| PLI | **HiGHS** (`highspy`) | Resolve o modelo exato no solver `exact` (método de Dinkelbach), usado para comparar com o ILS no mesmo tempo, e o refinamento dos pedidos das soluções finais. |
| Dados | Instâncias e referências oficiais | Os 3 conjuntos em [`data/instances/`](data/instances/) e os melhores valores conhecidos em [`data/best_objectives.csv`](data/best_objectives.csv). |

As dependências estão em [requirements.txt](requirements.txt). A issue de apresentação (#5) acrescenta `matplotlib` quando for feita.

## Como executar

É necessário ter Python 3.13. Execute os comandos a partir da raiz do repositório.

```sh
python -m venv .venv
.venv\Scripts\activate            # Windows; no Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python -m pytest                  # todos os testes devem passar
```

| Comando | O que faz | Saída |
| --- | --- | --- |
| `python solve.py --solver greedy --dataset a` | Resolve todas as instâncias de um conjunto (`a`, `b` ou `x`) | `solutions/<conjunto>/<instância>.txt` |
| `python solve.py --solver greedy --dataset b --instance instance_0003 -v` | Resolve uma instância, mostrando o progresso | Um arquivo de solução |
| `python solve.py --solver greedy --dataset x --time-limit 60 --keep-best` | Grava só se a nova solução for válida e melhor que a existente | Soluções atualizadas |
| `python solve.py --solver ils --dataset a --keep-best` | Rodada final: ILS com 600 s por instância (o padrão), mantendo só as soluções melhores | Soluções atualizadas e `solutions/tempos.csv` |
| `python solve.py --solver ils --dataset a --instance instance_0010 --time-limit 3600 --seed 1 --keep-best` | Rodada estendida numa instância, com mais tempo e outra semente | A solução, se melhorar, e a linha dela em `tempos.csv` |
| `python evaluate.py` | Valida todas as soluções com o checker oficial e compara com as referências | [`results/resultados.csv`](results/resultados.csv) e resumo por conjunto |
| `python tools/checker.py data/instances/a/instance_0001.txt solutions/a/instance_0001.txt` | Valida uma solução isolada com o checker oficial | Validade e valor do objetivo |
| `python compare_exact.py --time-limit 600` | Compara ILS e PLI (`exact`) com o mesmo limite de tempo no conjunto a e em 3 instâncias do b | Tabela no terminal e [`results/comparacao_exata.csv`](results/comparacao_exata.csv) |
| `python refine_solutions.py --time-limit 60` | Refina com PLI os pedidos de todas as soluções de `solutions/`, sem mudar os corredores, e grava só as melhores (mesma regra do `--keep-best`) | Soluções atualizadas e a linha delas em `tempos.csv` (solver `ils+refine`) |
| `python calibrate_ils.py` | Calibra os parâmetros do ILS (`strength` e `accept_equal`) em 23 instâncias | Tabela comparativa no terminal |

Os solvers disponíveis são `baseline` (só para testar o fluxo), `greedy`, `local_search`, `ils` e `exact` (PLI com Dinkelbach, que prova o ótimo nas instâncias pequenas). Durante o desenvolvimento, use `--time-limit` baixo (30 a 60 s) e uma pasta `--out` temporária, porque 600 s nas 50 instâncias levam cerca de 8 h. O `calibrate_ils.py` leva cerca de 1h40 (5 configurações, 23 instâncias, 60 s cada). O `compare_exact.py` com 600 s leva cerca de 5 h (23 instâncias; o ILS sempre usa o tempo todo e o PLI para antes quando prova o ótimo; a rodada registrada em `results/comparacao_exata.csv` levou 4 h 54 min).

**Registro do tempo.** Como não há limite de tempo, a apresentação precisa dizer qual tempo gerou cada resultado. Por isso, toda solução gravada pelo `solve.py` ganha uma linha em `tempos.csv`, na pasta de saída (`solutions/tempos.csv` por padrão), com solver, semente, limite de tempo, tempo usado e objetivo. Há uma linha por instância, sempre a da execução que gerou a solução que está na pasta: se uma rodada com `--keep-best` não melhora, a linha antiga fica. Em conflito de merge nesse arquivo, fique com a linha da solução que foi mantida.

### Estrutura do repositório

```
.
├── data/instances/{a,b,x}/   instâncias oficiais do desafio
├── data/best_objectives.csv  valores de referência (melhores conhecidos)
├── docs/ENUNCIADO.md         enunciado do trabalho
├── tools/checker.py          checker oficial (não modificar)
├── wop/
│   ├── instance.py           leitura da instância
│   ├── solution.py           solução: objetivo, validação e escrita
│   ├── filling.py            escolha de pedidos para corredores fixos
│   ├── refine.py             refinamento dos pedidos com PLI (corredores fixos)
│   └── solvers/              baseline, gulosa, busca local e ILS
├── solutions/{a,b,x}/        soluções entregues
├── solutions/tempos.csv      execução (solver, semente, tempo) que gerou cada solução
├── results/                  tabelas geradas pelo evaluate.py
├── tests/                    testes (pytest)
├── solve.py                  roda um solver e grava as soluções
├── refine_solutions.py       refina com PLI os pedidos das soluções entregues
├── calibrate_ils.py          calibra os parâmetros do ILS
└── evaluate.py               valida com o checker oficial e compara com as referências
```

## Como contribuir

O trabalho é dividido em issues, uma por integrante, acompanhadas no quadro do projeto. Cada pessoa trabalha na sua branch e abre PR para `development`; a `main` recebe a versão final. Padrão de commits, convenções de código e checklist de PR estão no [CONTRIBUTING.md](CONTRIBUTING.md).

## Documentação

- [Slides da apresentação](docs/apresentacao/SmartWave-apresentacao.pdf)
- [Enunciado do trabalho](docs/ENUNCIADO.md)
- [Guia de contribuição](CONTRIBUTING.md)
- [Instruções para o Claude Code](CLAUDE.md)
- [Repositório oficial do desafio](https://github.com/mercadolibre/challenge-sbpo-2025)
- [Descrição do problema (PDF oficial)](https://github.com/mercadolibre/challenge-sbpo-2025/blob/master/docs/pt_problem_description.pdf)
- [Resultados da fase final do desafio (PDF oficial)](https://github.com/mercadolibre/challenge-sbpo-2025/blob/master/results/final_phase.pdf)

## Membros do grupo

| Nome | E-mail |
| --- | --- |
| Rafaela Pacheco Nunes | rafaelanunes.aluno@unipampa.edu.br |
| Vitória Pereira Garcia | vitoriapg.aluno@unipampa.edu.br |
| Milena Castro Silva | milenacs2.aluno@unipampa.edu.br |
| Graziela Espindola Bitencourt | grazielabitencourt.aluno@unipampa.edu.br |
| Aira Namie Arima Coelho | airacoelho.aluno@unipampa.edu.br |

# Como contribuir

## Ambiente

Python **3.13** (versão padronizada em `.python-version`). Na raiz do repositório:

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
python -m pytest                # deve passar antes de qualquer alteração
```

## Fluxo de trabalho

```
branch pessoal  ──PR──▶  development  ──PR (entrega)──▶  main
```

- Cada pessoa escolhe a sua issue no projeto, se atribui (Assignees) e move o card conforme avança;
- Trabalhe na sua branch pessoal (ex.: `rafaela`); antes de começar, traga o que já foi integrado: `git fetch origin && git merge origin/development`;
- Abra o PR para `development` com `Closes #<nº da issue>` só se todos os itens da issue estiverem feitos; se faltar algo, use `Relacionado a #<nº>` e liste o que faltou. Pelo menos uma pessoa revisa o "Pronto quando" da issue antes do merge;
- Ninguém faz commit direto em `development` ou `main`.

## Commits

**Conventional Commits:** `<tipo>[escopo opcional]: <descrição curta>`, assunto de até 50 caracteres, com corpo e rodapé opcionais.

| Tipo | Uso |
|---|---|
| `feat` | nova funcionalidade |
| `fix` | correção de bug |
| `docs` | documentação |
| `style` | formatação, sem mudar comportamento |
| `refactor` | reestruturação, sem mudar comportamento |
| `test` | testes |
| `chore` | tarefas auxiliares (dependências, configuração) |

Mudança que quebra compatibilidade: `!` após o tipo (`feat!: ...`) ou rodapé `BREAKING CHANGE: ...`. Exemplos: `feat(filling): preencher pedidos de forma incremental (#1)`, `fix(ils): respeitar o limite de tempo na perturbação (#4)`.

**Commits atômicos:** cada commit é uma única mudança lógica completa, que passa nos testes sozinha. Não misture alterações sem relação no mesmo commit.

**Co-autoria:** não adicione linhas `Co-Authored-By` (inclusive as geradas por ferramentas de IA) sem autorização expressa do grupo.

## Código

- **Idioma:** nomes (variáveis, funções, classes, arquivos) em inglês; docstrings, comentários e mensagens impressas em português do Brasil.
- **Docstrings** (estilo Google, em pt-BR, claras e curtas) em todo módulo, pacote (`__init__.py`), classe, função e método:

  ```python
  def fill(self, aisles: set[int]) -> Solution:
      """Monta a melhor wave que o preenchimento encontrar para os corredores dados.

      Args:
          aisles: índices dos corredores visitados.

      Returns:
          Solução com esses corredores e os pedidos escolhidos.
      """
  ```
- **YAGNI:** implemente só o que a issue atual precisa. Nada de código "para o futuro"; abstraia só quando houver repetição real (2 ou 3 casos).
- **SOLID**, aplicado ao projeto:
  - *Responsabilidade única:* cada módulo faz uma coisa (`instance` lê, `solution` valida e grava, `filling` escolhe pedidos, cada solver busca);
  - *Aberto-fechado:* solver novo é uma classe nova registrada em `wop/solvers/__init__.py`, sem alterar os existentes;
  - *Substituição de Liskov:* todo solver respeita o contrato de `Solver.solve` (recebe `Instance`, devolve `Solution`, respeita o tempo);
  - *Segregação de interfaces:* interfaces pequenas (`OrderFiller` expõe só `fill`);
  - *Inversão de dependência:* solvers dependem de `Instance`, `Solution` e `OrderFiller`, nunca dos scripts (`solve.py`, `evaluate.py`) nem de arquivos.

## Textos

- Não use travessão (—); prefira vírgula, ponto e vírgula, parênteses ou reescreva a frase;
- Em Markdown, não quebre a linha no meio de um parágrafo; mantenha cada parágrafo em uma linha só.

## Checklist do pull request

- [ ] PR aberto para `development`, com `Closes #<nº>`;
- [ ] `python -m pytest` passando;
- [ ] `python evaluate.py` sem nenhuma solução infactível; cole o resumo no PR (antes e depois, se mudou alguma solução);
- [ ] `tools/checker.py` não foi alterado.

## Soluções (`solutions/`)

- Rode sempre com `--keep-best`: só uma solução factível e melhor substitui a existente;
- Commite mudanças em `solutions/` só quando o `evaluate.py` mostrar melhora;
- Em conflito de merge num arquivo de solução, fique com a de maior objetivo (confira com o checker).

## Regras importantes

- Não modifique `tools/checker.py`: é o checker oficial da avaliação;
- Solução infactível vale zero na instância: valide sempre antes de commitar;
- Todos precisam saber explicar o código na apresentação: comente as decisões não óbvias.

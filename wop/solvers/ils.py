"""Iterated Local Search (ILS): a meta-heurística do grupo.

Repete até acabar o tempo ou atingir `max_iterations`: perturba a solução
atual (retira corredores sorteados e adiciona um corredor não visitado),
reconstrói os pedidos com `OrderFiller.fill`, aplica a busca local VND e
decide se aceita o novo ótimo local para continuar a caminhada.
"""

import random
import time

from wop.filling import OrderFiller
from wop.instance import Instance
from wop.solution import Solution
from wop.solvers.base import Solver
from wop.solvers.greedy import construct
from wop.solvers.local_search import improve

EPSILON = 1e-9
"""Tolerância numérica para comparação de valores de ponto flutuante."""


class ILSSolver(Solver):
    """ILS com perturbação de corredores e busca local VND.

    Args:
        time_limit: tempo máximo por instância, em segundos.
        seed: semente do gerador aleatório.
        verbose: se True, imprime mensagens de progresso.
        strength: número máximo de corredores removidos na perturbação.
        accept_equal: se True, aceita soluções de mesmo valor objetivo (anda em platôs).
        max_iterations: limite opcional de iterações do laço principal.
    """

    name = "ils"

    def __init__(
        self,
        time_limit: float = 600.0,
        seed: int = 0,
        verbose: bool = False,
        strength: int = 2,
        accept_equal: bool = True,
        max_iterations: int | None = None,
    ) -> None:
        super().__init__(time_limit=time_limit, seed=seed, verbose=verbose)
        self.strength = strength
        self.accept_equal = accept_equal
        self.max_iterations = max_iterations

    def _perturb(self, inst: Instance, solution: Solution, rng: random.Random) -> set[int]:
        """Perturba os corredores de uma solução para escapar de ótimos locais.

        Retira até `self.strength` corredores sorteados da solução atual e
        adiciona 1 corredor sorteado dentre os que não estavam na solução.

        Args:
            inst: instância do problema.
            solution: solução atual a ser perturbada.
            rng: gerador aleatório com semente.

        Returns:
            Novo conjunto de índices de corredores perturbado.
        """
        current_aisles = set(solution.aisles)
        unvisited = sorted(set(range(inst.n_aisles)) - current_aisles)

        if current_aisles:
            n_remove = min(self.strength, len(current_aisles))
            # Evita esvaziar completamente o conjunto se não houver corredores não visitados.
            if not unvisited and n_remove == len(current_aisles):
                n_remove = max(0, len(current_aisles) - 1)
            if n_remove > 0:
                to_remove = set(rng.sample(sorted(current_aisles), n_remove))
                current_aisles -= to_remove

        if unvisited:
            added = rng.choice(unvisited)
            current_aisles.add(added)

        return current_aisles

    def _accept(self, inst: Instance, candidate: Solution, current: Solution) -> bool:
        """Decide se a solução candidata substitui a solução atual na caminhada.

        Args:
            inst: instância do problema.
            candidate: ótimo local obtido após perturbação e busca local.
            current: solução atual da caminhada do ILS.

        Returns:
            True se `candidate` for factível e atender ao critério de aceitação.
        """
        if not candidate.is_feasible(inst):
            return False

        cand_obj = candidate.objective(inst)
        curr_obj = current.objective(inst)

        if self.accept_equal:
            return cand_obj >= curr_obj - EPSILON
        return cand_obj > curr_obj + EPSILON

    def solve(self, inst: Instance) -> Solution:
        """Executa o ILS até o limite de tempo ou de iterações.

        Args:
            inst: instância a resolver.

        Returns:
            A melhor solução factível encontrada.
        """
        rng = random.Random(self.seed)
        deadline = time.perf_counter() + self.time_left()

        initial = construct(inst, OrderFiller(inst), rng, alpha=0.3, deadline=deadline)
        # Um único filler para a busca local e todo o laço: criar um OrderFiller custa
        # cerca de 0,2 s nas maiores instâncias, o que somava perto de 15% do tempo do
        # laço quando eram criados dois por iteração. O estado guardado no filler depende
        # só da sequência de chamadas, então a mesma semente continua dando a mesma solução.
        filler = OrderFiller(inst)
        current = improve(inst, filler, initial, deadline)
        best = Solution(orders=set(current.orders), aisles=set(current.aisles))
        best_obj = best.objective(inst) if best.is_feasible(inst) else 0.0

        self.log(f"inicial obj={best_obj:.4f} (corredores={len(best.aisles)})")

        iteration = 0
        while self.time_left() > 0:
            if self.max_iterations is not None and iteration >= self.max_iterations:
                break
            iteration += 1

            perturbed_aisles = self._perturb(inst, current, rng)
            reconstructed = filler.fill(perturbed_aisles)
            candidate = improve(inst, filler, reconstructed, deadline)

            if self._accept(inst, candidate, current):
                current = candidate

            if candidate.is_feasible(inst):
                cand_obj = candidate.objective(inst)
                if cand_obj > best_obj + EPSILON:
                    best = Solution(orders=set(candidate.orders), aisles=set(candidate.aisles))
                    best_obj = cand_obj
                    self.log(f"it {iteration}: novo melhor obj={best_obj:.4f} (corredores={len(best.aisles)})")

        return best

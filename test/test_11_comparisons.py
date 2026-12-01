# Copyright (c) 2026 Carlos Ortega Absil
# SPDX-License-Identifier: MPL-2.0

import unittest
from unittest.mock import patch

from treebo.comparison.base import BaseComparison
from treebo.comparison.comparison import Comparison
from treebo.comparison.mo import (
    EnergyComparison,
    MOComparison,
    ParetoComparison,
    RicciardiComparison,
)
from treebo.comparison.preshuffle import PreShuffleComparison
from treebo.node import Node


class TestPreShuffleComparison(unittest.TestCase):
    @staticmethod
    def make_nodes(values, key="fitness"):
        return [Node({key: value}) for value in values]

    def test_main_example_uses_multi_objective_comparison(self):
        comparison = PreShuffleComparison(MOComparison)

        self.assertTrue(comparison.is_mo())
        self.assertIs(comparison.get_comparison("fitness"), comparison)

    def test_preshuffled_base_sort_and_reverse(self):
        nodes = self.make_nodes([9, 1, 5, 3])
        comparison = PreShuffleComparison(BaseComparison)

        with patch("treebo.comparison.preshuffle.shuffle", side_effect=lambda values: values.reverse()):
            comparison.sort(nodes)

        self.assertEqual([node["fitness"] for node in nodes], [1, 3, 5, 9])

        result = comparison.sorted(nodes=[Node({"fitness": 7}), Node({"fitness": 2})], reverse=True)
        self.assertEqual([node["fitness"] for node in result], [7, 2])

    def test_preshuffled_base_selected_and_pop_best(self):
        nodes = self.make_nodes([3, 1, 4, 2])
        comparison = PreShuffleComparison(BaseComparison)

        with patch("treebo.comparison.preshuffle.shuffle", side_effect=lambda values: values.reverse()):
            selected = comparison.selected(nodes, n=2)

        self.assertEqual([node["fitness"] for node in selected], [1, 2])

        with patch("treebo.comparison.preshuffle.shuffle", side_effect=lambda values: values.reverse()):
            popped = comparison.pop_best(nodes, n=2)

        self.assertEqual([node["fitness"] for node in popped], [1, 2])
        self.assertEqual([node["fitness"] for node in nodes], [3, 4])

    def test_preshuffled_mo_comparison(self):
        nodes = self.make_nodes([[1, 4], [4, 1], [3, 3], [2, 2]])
        comparison = PreShuffleComparison(MOComparison)

        result = comparison.sorted(nodes)

        self.assertEqual(len(result), 4)
        reference = comparison.reference(nodes)
        reference_values = {tuple(node["fitness"]) for node in reference}
        self.assertEqual(reference_values, {(1, 4), (4, 1), (2, 2)})

    def test_preshuffled_pareto_reference_and_prune(self):
        nodes = self.make_nodes([[1, 1], [2, 2], [1, 3], [3, 1]])
        comparison = PreShuffleComparison(ParetoComparison)

        reference = comparison.reference(nodes)
        reference_values = {tuple(node["fitness"]) for node in reference}
        self.assertEqual(reference_values, {(1, 1)})

        with patch("treebo.comparison.preshuffle.shuffle", side_effect=lambda values: values.reverse()):
            comparison.prune(nodes, n=2)

        self.assertEqual(len(nodes), 2)
        self.assertIn([1, 1], [node["fitness"] for node in nodes])

    def test_base_comparison_sort_prune_and_pop(self):
        nodes = self.make_nodes([7, 2, 9, 1, 5])

        BaseComparison.sort(nodes)
        self.assertEqual([node["fitness"] for node in nodes], [1, 2, 5, 7, 9])

        BaseComparison.prune(nodes, n=3)
        self.assertEqual([node["fitness"] for node in nodes], [1, 2, 5])

        popped = BaseComparison.pop_best(nodes, n=2)
        self.assertEqual([node["fitness"] for node in popped], [1, 2])
        self.assertEqual([node["fitness"] for node in nodes], [5])

    def test_mo_comparison_sorted_selected_and_reference(self):
        nodes = self.make_nodes([[1, 4], [4, 1], [3, 3], [2, 2]])

        sorted_nodes = MOComparison.sorted(nodes)
        self.assertEqual(len(sorted_nodes), 4)

        selected = MOComparison.selected(nodes, n=2)
        self.assertEqual(len(selected), 2)

        reference = MOComparison.reference(nodes)
        reference_values = {tuple(node["fitness"]) for node in reference}
        self.assertEqual(reference_values, {(1, 4), (4, 1), (2, 2)})

    def test_pareto_comparison_sorted_selected_and_reference(self):
        nodes = self.make_nodes([[1, 1], [2, 2], [1, 3], [3, 1]])

        sorted_nodes = ParetoComparison.sorted(nodes)
        self.assertEqual(len(sorted_nodes), 4)
        self.assertEqual(sorted_nodes[0]["fitness"], [1, 1])

        selected = ParetoComparison.selected(nodes, n=2)
        self.assertEqual(len(selected), 2)

        reference = ParetoComparison.reference(nodes)
        reference_values = {tuple(node["fitness"])
                            for node in reference}
        self.assertEqual(reference_values, {(1, 1)})

    def test_ricciardi_comparison_selects_from_partial_front_with_duplicate_fitness(self):
        first_front = Node({"fitness": [0, 0]})
        second_front = self.make_nodes([[1, 5], [2, 4], [3, 3], [4, 2], [5, 1], [3, 3]])
        nodes = [first_front, *second_front]

        selected = RicciardiComparison.selected(nodes, n=5)

        self.assertEqual(len(nodes), 7)
        self.assertEqual(
            [node["fitness"] for node in selected],
            [[0, 0], [1, 5], [5, 1], [3, 3], [2, 4]],
        )

    def test_ricciardi_comparison_sorts_the_same_nodes_by_front(self):
        first_front = Node({"fitness": [0, 0]})
        second_front = self.make_nodes([[1, 5], [2, 4], [3, 3], [4, 2], [5, 1], [3, 3]])
        nodes = [*second_front, first_front]

        sorted_nodes = RicciardiComparison.sorted(nodes)

        self.assertEqual(
            [node["fitness"] for node in sorted_nodes],
            [[0, 0], [1, 5], [5, 1], [3, 3], [2, 4], [4, 2], [3, 3]],
        )

    def test_energy_comparison_selects_from_partial_front_with_duplicate_fitness(self):
        first_front = Node({"fitness": [0, 0]})
        second_front = self.make_nodes([[1, 5], [2, 4], [3, 3], [4, 2], [5, 1], [3, 3]])
        nodes = [first_front, *second_front]

        selected = EnergyComparison.selected(nodes, n=5)

        self.assertEqual(
            [node["fitness"] for node in selected],
            [[0, 0], [1, 5], [5, 1], [3, 3], [2, 4]],
        )

    def test_energy_comparison_sorts_the_same_nodes_by_front(self):
        first_front = Node({"fitness": [0, 0]})
        second_front = self.make_nodes([[1, 5], [2, 4], [3, 3], [4, 2], [5, 1], [3, 3]])
        nodes = [*second_front, first_front]

        sorted_nodes = EnergyComparison.sorted(nodes)

        self.assertEqual(
            [node["fitness"] for node in sorted_nodes],
            [[0, 0], [1, 5], [5, 1], [3, 3], [2, 4], [4, 2], [3, 3]],
        )

    def test_named_comparisons_resolve_through_comparison(self):
        scalar = Comparison(fitness="so")
        multi_objective = Comparison(fitness="mo")
        pareto = Comparison(fitness="pareto")
        preshuffled = Comparison(fitness="preshuffled")
        
        scalar_nodes = self.make_nodes([4, 1, 3])
        scalar.sort(scalar_nodes)
        self.assertEqual([node["fitness"] for node in scalar_nodes], [1, 3, 4])

        self.assertIs(multi_objective.get_comparison("fitness"), MOComparison)
        self.assertIs(pareto.get_comparison("fitness"), ParetoComparison)
        self.assertIsInstance(preshuffled.get_comparison("fitness"), PreShuffleComparison)


if __name__ == "__main__":
    unittest.main()

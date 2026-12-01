# Copyright (c) 2026 Carlos Ortega Absil
# SPDX-License-Identifier: MPL-2.0

import numpy as np
from treebo.node import Node


class TSPNode(Node):
    DISTANCE_MATRIX = np.array([
            [0, 2451, 713, 1018, 1631, 1374, 2408, 213, 2571, 875, 1420, 2145, 1972],
            [2451, 0, 1745, 1524, 831, 1240, 959, 2596, 403, 1589, 1374, 357, 579],
            [713, 1745, 0, 355, 920, 803, 1737, 851, 1858, 262, 940, 1453, 1260],
            [1018, 1524, 355, 0, 700, 862, 1395, 1123, 1584, 466, 1056, 1280, 987],
            [1631, 831, 920, 700, 0, 663, 1021, 1769, 949, 796, 879, 586, 371],
            [1374, 1240, 803, 862, 663, 0, 1681, 1551, 1765, 547, 225, 887, 999],
            [2408, 959, 1737, 1395, 1021, 1681, 0, 2493, 678, 1724, 1891, 1114, 701],
            [213, 2596, 851, 1123, 1769, 1551, 2493, 0, 2699, 1038, 1605, 2300, 2099],
            [2571, 403, 1858, 1584, 949, 1765, 678, 2699, 0, 1744, 1645, 653, 600],
            [875, 1589, 262, 466, 796, 547, 1724, 1038, 1744, 0, 679, 1272, 1162],
            [1420, 1374, 940, 1056, 879, 225, 1891, 1605, 1645, 679, 0, 1017, 1200],
            [2145, 357, 1453, 1280, 586, 887, 1114, 2300, 653, 1272, 1017, 0, 504],
            [1972, 579, 1260, 987, 371, 999, 701, 2099, 600, 1162, 1200, 504, 0],
        ])
        
    def _give_birth(self, br):
        non_visited_cities = list(self['non_visited_cities'])
        # if all cities are visited but we are not still home, come back home as only option
        if not non_visited_cities and self['visited_cities'][0] != self['visited_cities'][-1]:
            non_visited_cities = [self['visited_cities'][0]]
        reduced_distance_array = self.DISTANCE_MATRIX[self['visited_cities'][-1], non_visited_cities]
        sort_idx_on_reduced_array = np.argsort(reduced_distance_array)[:br]
        return zip(np.array(non_visited_cities)[sort_idx_on_reduced_array],
                   reduced_distance_array[sort_idx_on_reduced_array])
        
    def _instantiate_children(self, candidates):
        children = []
        for candidate in candidates:
            non_visited_cities = self['non_visited_cities'].copy()
            non_visited_cities.discard(candidate[0])
            visited_cities = self['visited_cities']+[candidate[0]]
            new_node = TSPNode(data={
                'visited_cities': visited_cities,
                'non_visited_cities': non_visited_cities,
                'fitness': self['fitness']+candidate[1],
                'hash_idx': (frozenset(visited_cities), candidate[0])
            })
            new_node.compute()
            children.append(new_node)
        return children
    
    @classmethod
    def init_at_city(cls, city):
        non_visited_cities = set(range(len(cls.DISTANCE_MATRIX)))
        non_visited_cities.discard(city)
        new_node = cls(data={
            'visited_cities': [city],
            'non_visited_cities': non_visited_cities,
            'fitness': 0,
            'hash_idx': (frozenset([city]), city)
        })
        new_node.compute()
        return new_node


def main():
    from treebo.tree import Tree
    from treebo.algorithms.beam_search import BeamSearch

    root = TSPNode.init_at_city(0)
    tree = Tree([root], archive_size=1)
    algorithm = BeamSearch(br=5, be=100)
    algorithm.grow(tree)

    best = tree.archive.best
    tour = " -> ".join(str(city) for city in best['visited_cities'])
    print(f"Tour: {tour}")
    print(f"Distance: {best['fitness']}")


if __name__ == '__main__':
    main()
    
# Copyright (c) 2026 Carlos Ortega Absil
# SPDX-License-Identifier: MPL-2.0

import numpy as np
import pygmo as pg
from scipy.spatial.distance import cdist
from treebo.node import Node
import os

class KroAB100Node(Node):
    dir_path = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'data')
    A_XY = np.loadtxt(os.path.join(dir_path, 'kroA100.tsp'))[:, 1:]
    B_XY = np.loadtxt(os.path.join(dir_path, 'kroB100.tsp'))[:, 1:]
    REF_SET = np.loadtxt(os.path.join(dir_path, 'RefSetAB100.txt'))
    
    # A_DIST = np.round(cdist(A_XY, A_XY))
    # B_DIST = np.round(cdist(B_XY, B_XY))
    A_DIST = cdist(A_XY, A_XY)
    B_DIST = cdist(B_XY, B_XY)
    
    N_CITIES = 100
    
    def _give_birth(self, br=None):
        non_visited_cities = list(self['non_visited_cities'])
        # if all cities are visited but we are not still home, come back home as only option
        if not non_visited_cities and self['visited_cities'][0] != self['visited_cities'][-1]:
            non_visited_cities = [self['visited_cities'][0]]
        reduced_distance_arrays = np.hstack(
            [self.A_DIST[self['visited_cities'][-1], non_visited_cities].reshape((-1,1)),
             self.B_DIST[self['visited_cities'][-1], non_visited_cities].reshape((-1,1))])
        if br is not None:
            sort_idx_on_reduced_array = pg.select_best_N_mo(reduced_distance_arrays, br)
            return zip(np.array(non_visited_cities)[sort_idx_on_reduced_array],
                       reduced_distance_arrays[sort_idx_on_reduced_array, :])
        else:
            return zip(non_visited_cities, reduced_distance_arrays)
    
    def _instantiate_children(self, candidates):
        children = []
        for candidate in candidates:
            non_visited_cities = self['non_visited_cities'].copy()
            non_visited_cities.discard(candidate[0])
            visited_cities = self['visited_cities']+[candidate[0]]
            new_node = self.__class__(data={
                'visited_cities': visited_cities,
                'non_visited_cities': non_visited_cities,
                'AB': self['AB'] + candidate[1],
                'hash_idx': (frozenset(visited_cities), candidate[0])
            })
            new_node.compute()
            children.append(new_node)
        return children
    
    def compute(self):
        self.fitness = self['AB']
    
    @classmethod
    def init_at_city(cls, city):
        non_visited_cities = set(range(cls.N_CITIES))
        non_visited_cities.discard(city)
        new_node = cls(data={
            'visited_cities': [city],
            'non_visited_cities': non_visited_cities,
            'AB': np.zeros(2),
            'hash_idx': (frozenset([city]), city)
        })
        new_node.compute()
        return new_node

def main():
    from treebo.tree import Tree
    from treebo.algorithms.beam_search import BeamSearch, BeamSearchLowMem
    from treebo.comparison import Comparison
  
    node0 = KroAB100Node.init_at_city(0)
    br = 10
    be = 100
    show_frequency = 10
    comparison = Comparison(fitness='Pareto_preshuffled')
    tree = Tree([node0],
                archive_size=100,
                comparison=comparison)
    algo = BeamSearch(br=br, be=be)

    def callback(tree, dep):
        if dep % show_frequency == 0:
            print(f'Depth {dep} : {len(tree.nodes)} nodes in tree')
        
    algo.set_callback(callback)
    algo.grow(tree)

    print("Search finished!")
    print("Archive non-dominated fitnesses:")
    for node in tree.archive.reference:
        print(tuple(int(f) for f in node.fitness))

if "__main__" == __name__:
    main()

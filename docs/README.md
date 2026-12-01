# treebo documentation

`treebo` is a framework for prototyping combinatorial tree searches such as beam
search and lazy-race tree search. You describe your problem as a `Node`
subclass. `treebo` provides the tree that holds the search population, the
archive of best solutions, the comparison rules and the search algorithms.

## Contents

1. [Installation](installation.md)
2. [Basic usage](basic-usage.md): define a node, run a first search and read
   the results.
3. [Setting a comparison](comparisons.md): single-objective, lexicographic and
   multi-objective ordering.
4. [Creating a tree](trees.md): initial nodes, archive and hashing options.
5. [Running a search](searches.md): beam search, its low-memory variant and
   lazy-race tree search.
6. [Setting a callback](callbacks.md): monitor or plot a search while it runs.
7. [Restarting a search](restarting.md): save a tree to JSON with
   `dump_to_file` and resume the search from that file.

## Conventions used in these pages

- Lower is better. Every built-in comparison minimizes, so to maximize a value
  store its negation.
- Most pages reuse the `SumNode` class defined in
  [Basic usage](basic-usage.md#defining-a-node).
- Run the examples from the repository root. The `example/` and `test/`
  folders are not installed with the package.

## More examples

- [`example/beam_sum.py`](../example/beam_sum.py): the smallest complete
  beam search.
- [`example/tsp/tsp.py`](../example/tsp/tsp.py): a travelling-salesman node,
  used by `test/test_04_tsp_search.py`.
- [`example/kro/kroAB100.py`](../example/kro/kroAB100.py): a two-objective
  TSP benchmark, used by `test/test_06_mo_tsp_search.py` and
  `test/test_07_mo_tsp_lrts.py`.

---

Copyright (c) 2026 Carlos Ortega Absil

SPDX-License-Identifier: MPL-2.0

# Setting a comparison

A comparison decides which nodes are better. The tree uses it to:

- prune the population to the beam width, using the `fitness` field;
- rank the archive, using the `archive_key` field (`fitness` by default);
- keep the best nodes of each hash bucket, using the `hash_comp_key` field
  (`fitness` by default; see [Creating a tree](trees.md#hashing)).

Comparisons are set per node field, so one search can use different rules for
different fields.

## Default: single-objective and lexicographic

Without a `comparison` argument every field uses the single-objective rule:
smaller values are better. Tuples are compared element by element, so
`fitness = (violations, cost)` ranks nodes with fewer violations first and
breaks ties by cost.

```python
from treebo import Tree

tree = Tree([SumNode.root()])           # same as comparison=Comparison(fitness="so")
```

To maximize a value, store its negation, for example `self.fitness = -profit`.

## Choosing a comparison per field

Create a `Comparison` that maps node fields to comparison names and pass it to
the tree:

```python
from treebo import Tree
from treebo.comparison import Comparison

comparison = Comparison(fitness="mo", jay="mo")
tree = Tree([SumNode.root()], comparison=comparison)
```

Fields that you don't list keep the default single-objective rule. Names are
case-insensitive:

| Name                        | Comparison            | Rule                                                        |
|-----------------------------|-----------------------|-------------------------------------------------------------|
| `"so"`, `"lexicographic"`   | `BaseComparison`      | smaller is better; tuples compare element by element (the default) |
| `"mo"`, `"nsga"`            | `MOComparison`        | NSGA-II style: non-dominated rank, then crowding distance   |
| `"pareto"`                  | `ParetoComparison`    | non-dominated rank only                                     |
| `"ricciardi"`, `"energy"`   | `RicciardiComparison`, `EnergyComparison` | non-dominated rank, then energy-based spreading of the selection (Ricciardi and Vasile, 2019) |
| `"preshuffled"`             | shuffled `BaseComparison` | randomizes the order of equally good nodes              |
| any name + `"_preshuffled"` | shuffled version      | for example `"pareto_preshuffled"`                          |

The multi-objective rules expect each value to be a sequence of numbers, one per
objective, all minimized.

## Multi-objective example

This node has two conflicting objectives: the sum of the values, and a "time"
that is lower for large values:

```python
from treebo import Tree
from treebo.algorithms.beam_search import BeamSearch
from treebo.comparison import Comparison


class TradeOffNode(SumNode):
    def compute(self):
        path = self["path"]
        self.fitness = [sum(path), sum(12 / v for v in path)]


tree = Tree([TradeOffNode.root()],
            archive_size=10,
            comparison=Comparison(fitness="mo"))
BeamSearch(br=4, be=20).grow(tree)

front = sorted(tuple(node.fitness) for node in tree.archive.reference)
print(len(front), "non-dominated solutions, from", front[0], "to", front[-1])
```

Output:

```text
10 non-dominated solutions, from (5, 60.0) to (60, 5.0)
```

With a multi-objective comparison, `tree.archive.reference` returns the whole
non-dominated set, and `tree.archive.best` returns one node from it. This behavior 
can be re-implemented in custom comparison classes.

The KRO benchmark tests in `test/test_06_mo_tsp_search.py` and
`test/test_07_mo_tsp_lrts.py` use the same pattern on a 100-city problem.

## Breaking ties randomly

Single-objective searches often contain many equally good nodes, and the plain
comparison keeps whichever comes first. A preshuffled comparison shuffles the
nodes before each sort, so ties are broken at random. `test/test_04_tsp_search.py`
uses it like this:

```python
comparison = Comparison(fitness="preshuffled")
```

Results of preshuffled searches change from run to run unless you seed
Python's `random` module.

## One comparison per process!

The comparison is registered globally in the `NodeContainer` class and affects 
all trees and containers in the process. Every new `Tree` replaces it, including 
a `Tree` created  without a `comparison` argument. If you build several trees in 
one script, create each tree right before you search it, and pass the same `comparison` 
every time you rebuild a tree (see [Restarting a search](restarting.md)).

Next: [Creating a tree](trees.md).

---

Copyright (c) 2026 Carlos Ortega Absil

SPDX-License-Identifier: MPL-2.0

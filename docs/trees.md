# Creating a tree

A `Tree` holds two things:

- the **population**: the active nodes that the algorithm branches and prunes;
- the **archive**: a bounded set of the best nodes found so far.

```python
from treebo import Tree

tree = Tree(nodes, comparison=None, **options)
```

`nodes` is the initial population, usually one or more root nodes.
`comparison` is described in [Setting a comparison](comparisons.md). The
keyword options below set the archive and the population layout.

## Initial nodes

Start from a single root, or from several roots when there's no natural
starting point. The KRO benchmark starts one tour from every city:

```python
from example.tsp.tsp import TSPNode

tree = Tree([TSPNode.init_at_city(city) for city in range(13)], archive_size=10)
print(len(tree.nodes), "roots")
```

Output:

```text
13 roots
```

## Archive options

| Option              | Default     | Meaning                                                      |
|---------------------|-------------|--------------------------------------------------------------|
| `archive_size`      | `1`         | maximum number of archived nodes; `-1` disables the archive (`tree.archive` is `None`) |
| `archive_key`       | `"fitness"` | node field used to rank the archive, for example `"jay"`     |
| `archive_condition` | `None`      | name of a node field; when set, only nodes whose field is true are archived |

For example, this archive ranks solutions by `jay` and only accepts nodes with
`archivable` set to `True`, such as complete solutions:

```python
tree = Tree([SumNode.root()],
            archive_size=5,
            archive_key="jay",
            archive_condition="archivable")
```

Your node's `compute()` must then set `self.jay` and `self.archivable`.
[Running a search](searches.md#lazy-race-tree-search) has a complete example.

Which nodes reach the archive, and when, depends on the algorithm's archive
settings. See [Running a search](searches.md#archiving).

## Hashing

Hashing groups the population into buckets by the value of a node field and
keeps only the best `hash_size` nodes of each bucket. Use it when nodes with the
same key are interchangeable, so only the best of them is worth expanding.

| Option          | Default     | Meaning                                                    |
|-----------------|-------------|------------------------------------------------------------|
| `hash_idx`      | `None`      | node field whose value is the bucket key; it must be hashable |
| `hash_size`     | `1`         | nodes kept per bucket                                      |
| `hash_comp_key` | `"fitness"` | node field used to rank nodes inside a bucket              |

The TSP example stores `hash_idx = (frozenset(visited_cities), current_city)`.
Two partial tours that visited the same cities and stand on the same city have
the same possible continuations, so only the shorter one needs to be kept.
The test `test/test_04_tsp_search.py` runs this search:

```python
from treebo.algorithms.beam_search import BeamSearch

tree = Tree([TSPNode.init_at_city(0)], archive_size=10, hash_idx="hash_idx")
BeamSearch(br=10, be=1000).grow(tree)
print("Best tour length:", tree.archive.best.fitness)
```

Output:

```text
Best tour length: 7293
```

Each bucket keeps its best `hash_size` nodes as children are added. The beam
then keeps the best `be` nodes over all buckets.

## Passing options as a `TreeStorage`

You can pass tree storage options as instantiation keyword options or
as fields of the `TreeStorage` dataclass. You can build it once and 
reuse it, which helps when you rebuild trees with the same settings:

```python
from treebo.tree import TreeStorage

storage = TreeStorage(archive_size=10, hash_idx="hash_idx")
tree = Tree([TSPNode.init_at_city(0)], storage=storage)
```

## Slots

Lazy-race tree search groups the population into slots by a node field. The
algorithm does this itself when it starts, using its `slot_idx` argument
(`"lazy_slot"` by default). You can set this argument as `slot_idx` storage
option to keep the tree organized by slots also outside a lazy-race tree search.
See [Running a search](searches.md#lazy-race-tree-search).

## Inspecting a tree

- `len(tree.nodes)` and `for node in tree.nodes` give the population.
- `tree.archive`, `tree.archive.best` and `tree.archive.reference` give the
  archived results.
- `tree.node_count` is the number of nodes added to the tree.
- `tree.pretty()` and `tree.dump()` format the population.
- `tree.dump_to_file("nodes", dated=False)` writes the population to
  `nodes.json`, and `tree.archive.dump_to_file("results", dated=False)` writes
  the archive to `results.json`. Every node field must be JSON-serializable.
  [Restarting a search](restarting.md) uses these files to resume a search.

Next: [Running a search](searches.md).

---

Copyright (c) 2026 Carlos Ortega Absil

SPDX-License-Identifier: MPL-2.0

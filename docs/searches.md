# Running a search

An algorithm takes a tree and grows it in place. Every algorithm has a `grow`
method that changes the tree and returns that same tree:

```python
tree = algo.grow(tree)
```

The algorithms are in `treebo.algorithms`. This page covers beam search, its
low-memory variant and lazy-race tree search.

## Beam search

```python
from treebo.algorithms.beam_search import BeamSearch

algo = BeamSearch(br=3, be=4)
```

Each step of `BeamSearch` processes one level of the tree:

1. **Branch**: every active node is replaced by `node.branch(br)`.
2. **Beam**: the new level is pruned to the best `be` nodes, using `fitness`
   and the tree's comparison.
3. **Archive**: the surviving nodes are offered to the archive.

| Argument          | Default | Meaning                                              |
|-------------------|---------|------------------------------------------------------|
| `br`              | `1`     | branching factor passed to `Node.branch`             |
| `be`              | `1`     | beam width: nodes kept after each level              |
| `archive_levels`  | `False` | keep archived nodes from earlier levels (see [Archiving](#archiving)) |
| `archive_branch`  | `False` | archive all generated children before pruning; requires `archive_levels=True` |
| `nproc`           | `1`     | number of worker processes (see [Parallel branching](#parallel-branching)) |
| `chunksize`       | `1`     | nodes sent to a worker at a time                     |

`br=1, be=1` is a greedy search. A very large `be` turns beam search into
breadth-first search.

### How long the search runs

`grow(tree, depth=None, initial_depth=0)` stops when there are no active nodes
left, or when its level counter reaches `depth`. The counter starts at
`initial_depth`.

```python
from treebo import Tree

tree = Tree([SumNode.root()], archive_size=3)
BeamSearch(br=3, be=4).grow(tree, depth=2)
print([node["path"] for node in tree.nodes])
```

Output:

```text
[[1, 1], [1, 4], [4, 1], [1, 7]]
```

`depth` is a target level, not a number of extra levels.
[Restarting a search](restarting.md) uses `initial_depth` to continue from
where a search stopped.

## Archiving

With the default `archive_levels=False`, the archive is cleared and refilled
after every level. At the end it holds the best nodes of the last level that
had nodes. That suits problems where every complete solution is at the same
depth, such as `SumNode`.

With `archive_levels=True`, nodes from every level compete for the archive. A
partial solution often looks better than a complete one, so combine this with
an `archive_condition` that admits only complete solutions:

```python
class CompleteSumNode(SumNode):
    def compute(self):
        super().compute()
        self.archivable = len(self["path"]) == self.LENGTH


for archive_condition in (None, "archivable"):
    tree = Tree([CompleteSumNode.root()], archive_size=3,
                archive_condition=archive_condition)
    BeamSearch(br=3, be=4, archive_levels=True).grow(tree)
    print(archive_condition, [node["path"] for node in tree.archive.nodes])
```

Output:

```text
None [[1], [1, 1], [1, 1, 1]]
archivable [[1, 1, 1, 1, 1], [1, 1, 1, 1, 4], [1, 1, 1, 4, 1]]
```

With `archive_branch=True`, every generated child is offered to the archive
before pruning, so solutions that the beam drops can still be archived. With a
narrow beam, this archives more solutions than the default:

```python
for archive_branch in (False, True):
    tree = Tree([CompleteSumNode.root()], archive_size=3,
                archive_condition="archivable")
    BeamSearch(br=3, be=1, archive_levels=archive_branch,
               archive_branch=archive_branch).grow(tree)
    print(archive_branch, [node["path"] for node in tree.archive.nodes])
```

Output:

```text
False [[1, 1, 1, 1, 1]]
True [[1, 1, 1, 1, 1], [1, 1, 1, 1, 4], [1, 1, 1, 1, 7]]
```

## Low-memory beam search

`BeamSearch` creates all children of a level before pruning. When `be` and
`br` are large, that can mean `be * br` nodes in memory at once.
`BeamSearchLowMem` branches the level a few nodes at a time and prunes back to
`be` whenever the tree grows past `be_max`:

```python
from treebo.algorithms.beam_search import BeamSearchLowMem

tree = Tree([SumNode.root()], archive_size=3)
BeamSearchLowMem(br=3, be=4, be_max=8).grow(tree)
print(tree.archive.best["path"], tree.node_count)
```

Output:

```text
[1, 1, 1, 1, 1] 48
```

Set `be_max` to at least `be`. The default is `1`, which prunes after every
batch. Nodes are branched by batches of size `batchsize`, which also defaults
to `1` in sequential branching.

## Lazy-race tree search

`LazyRaceTreeSearch` doesn't advance level by level. It groups the active nodes
into **slots** by the value of a node field (`lazy_slot` by default) and, at
each step, expands only the slot with the lowest key. After each step, every
slot is pruned to `be` nodes. Promising nodes can therefore race ahead to
complete solutions while the others wait.

Because one slot can contain nodes of different depths, `fitness` must compare
partial solutions of different lengths fairly. This node uses the average value
as `fitness`, the total as `jay`, and puts nodes into slots by total:

```python
from treebo.algorithms.lazy_race_tree_search import LazyRaceTreeSearch


class RaceSumNode(SumNode):
    def compute(self):
        path = self["path"]
        self.jay = sum(path)                          # objective of the full problem
        self.fitness = self.jay / max(len(path), 1)   # fair across depths
        self["lazy_slot"] = self.jay // 5             # slot key: lower slots run first
        self.archivable = len(path) == self.LENGTH    # archive complete sequences only


tree = Tree([RaceSumNode.root()],
            archive_size=3,
            archive_key="jay",
            archive_condition="archivable")
LazyRaceTreeSearch(br=3, be=2).grow(tree)
print([(node["path"], node.jay) for node in tree.archive.nodes])
```

Output:

```text
[([1, 1, 1, 1, 1], 5), ([1, 1, 1, 1, 4], 8), ([1, 1, 1, 1, 7], 11)]
```

| Argument         | Default       | Meaning                                         |
|------------------|---------------|-------------------------------------------------|
| `br`             | `1`           | branching factor passed to `Node.branch`        |
| `be`             | `1`           | nodes kept per slot                             |
| `slot_idx`       | `"lazy_slot"` | node field used as the slot key                 |
| `archive_levels` | `True`        | keep archived nodes from earlier steps          |

The tree is grouped into slots when `grow` starts and returned to a plain
population when it ends. The search finishes when every slot is used up, or
after `depth` steps. `test/test_07_mo_tsp_lrts.py` runs this search on the
two-objective KRO benchmark.

## Parallel executions

Pass `nproc` to branch nodes in worker processes. Use parallel branching when
`branch` is expensive. For cheap nodes, the cost of sending nodes to the
workers outweighs the gain.

```python
from treebo import Tree
from treebo.algorithms.beam_search import BeamSearch
from mynodes import SumNode    # node classes must be importable by the workers


if __name__ == "__main__":
    tree = Tree([SumNode.root()], archive_size=3)
    BeamSearch(br=3, be=4, nproc=4, chunksize=8).grow(tree)
```

- Define node classes in an importable module, not in an interactive session.
- Keep the `if __name__ == "__main__":` guard, which is needed on Windows and
  macOS.

Lazy-race tree search algorithms also provide parallel beaming by slots, using
the same multiprocessing pool. You can set a different `beam_chunksize`. Set 
`chunksize=0` for sequential branching or `beam_chunksize=0` for sequential 
beaming. Note that all parallel executions use `imap_unordered`, which might
compromise the reproducibility of results.

## Other algorithms

`treebo.algorithms` also contains branch-and-bound (`BnB`) and channeled
variants of beam search and lazy-race tree search. The
[Search Frameworks](../README.md#search-frameworks) section of the main README
describes them.

Next: [Setting a callback](callbacks.md).

---

Copyright (c) 2026 Carlos Ortega Absil

SPDX-License-Identifier: MPL-2.0

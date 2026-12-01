# Basic usage

A `treebo` search has three parts:

- **`Node`**: a partial solution. You subclass it to describe your problem.
- **`Tree`**: the active population of nodes plus an archive of the best ones
  found.
- **An algorithm**, such as `BeamSearch`: it repeatedly branches the active
  nodes, compares them, prunes them and archives them.

## Defining a node

A node is a dictionary (`treebo.Node` subclasses `collections.UserDict`), so
problem state is stored as ordinary fields. Two methods hold the
problem-specific logic:

- `compute()` derives the node's objective values from its state. Set at least
  `self.fitness`.
- `branch(br)` returns the evaluated child nodes. `br` is the branching factor
  requested by the algorithm, and the node decides what it means, for example
  "the `br` most promising children". Return an empty list when the node can't
  be extended.

This node builds a sequence of `LENGTH` values and looks for the lowest sum:

```python
from treebo import Node


class SumNode(Node):
    """Partial sequence of values; the goal is the lowest-sum full sequence."""
    VALUES = (1, 4, 7, 12)
    LENGTH = 5

    @classmethod
    def root(cls):
        root = cls(path=[])
        root.compute()
        return root

    def compute(self):
        self.fitness = sum(self["path"])

    def branch(self, br=None):
        if len(self["path"]) == self.LENGTH:
            return []                                        # complete: no children
        values = self.VALUES if br is None else self.VALUES[:br]
        children = []
        for value in values:
            child = type(self)(path=self["path"] + [value])  # new list, not the parent's
            child.compute()
            children.append(child)
        return children
```

Always give each child its own copies of mutable fields such as lists and sets.
If a child shares a container with its parent, a change to one changes the
other.

## Running a search

```python
from treebo import Tree
from treebo.algorithms.beam_search import BeamSearch

tree = Tree([SumNode.root()], archive_size=3)
algo = BeamSearch(br=3, be=4)    # 3 children per node, keep the 4 best nodes per level
tree = algo.grow(tree)           # grow until no node can be branched

best = tree.archive.best
print(f"Best of {tree.node_count} generated nodes: {best['path']} (sum {best.fitness})")
print("Archive:", sorted(node.fitness for node in tree.archive.nodes))
print(best.pretty())
```

Output:

```text
Best of 48 generated nodes: [1, 1, 1, 1, 1] (sum 5)
Archive: [5, 8, 8]
{
    "id": 36,
    "path": [1, 1, 1, 1, 1],
    "fitness": 5,
}
```

## Reading the results

| Attribute                 | Contents                                                        |
|---------------------------|-----------------------------------------------------------------|
| `tree.archive.best`       | the best archived node, or `None` if the archive is empty       |
| `tree.archive.nodes`      | all archived nodes (at most `archive_size`)                     |
| `tree.archive.reference`  | the best node as a one-element list or, for multi-objective comparisons, the non-dominated nodes |
| `tree.nodes`              | the current population; empty after a search that ran to the end |
| `tree.node_count`         | the number of nodes added to the tree so far                    |
| `node.id`                 | the order in which the tree received the node                   |
| `node.pretty()`, `node.dump()` | a readable string or a dictionary with the node fields     |

## Built-in node fields

| Field        | Property          | Meaning                                                        |
|--------------|-------------------|----------------------------------------------------------------|
| `fitness`    | `node.fitness`    | the value used to compare nodes during the search; a number, a tuple or an objective vector |
| `jay`        | `node.jay`        | the main problem objective, often used to rank the archive; defaults to `fitness` when unset |
| `archivable` | `node.archivable` | whether the node may enter an archive created with `archive_condition="archivable"` |

`fitness` and `jay` can differ. For example, partial solutions of different
lengths can be compared by an average cost while the archive is ranked by total
cost. [Running a search](searches.md#lazy-race-tree-search) shows this.

## Another way to write `branch`

The default `Node.branch(br)` calls two hooks, which
[`example/tsp/tsp.py`](../example/tsp/tsp.py) implements:

- `_give_birth(br)` returns lightweight candidates, for example the `br`
  nearest unvisited cities and their distances.
- `_instantiate_children(candidates)` turns those candidates into evaluated
  child nodes.

This split keeps candidate selection separate from node construction. Either
style works with every algorithm.

Next: [Setting a comparison](comparisons.md).

---

Copyright (c) 2026 Carlos Ortega Absil

SPDX-License-Identifier: MPL-2.0

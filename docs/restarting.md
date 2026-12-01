# Restarting a search

To restart a search, save the tree to a JSON file with `tree.dump_to_file`, then
build a new tree from that file. You can then stop a long search and resume it
later, in another process or with different algorithm settings.

## Saving the tree

`tree.dump_to_file(filename, dirname=".", dated=True)` writes the active nodes
to a JSON file. `tree.archive.dump_to_file` does the same for the archive. Each
node is written as a dictionary from `node.dump()`, which contains the node's
`id` (if any) followed by its fields.

By default the date and time are added to the file name, so every save creates
a new file. With `dated=False` the file is `<filename>.json` and each save
replaces the previous one.

To save checkpoints while the search runs, call `dump_to_file` from a
[callback](callbacks.md):

```python
from treebo import Tree
from treebo.algorithms.beam_search import BeamSearch


def save_checkpoint(tree, dep):
    if tree.nodes:                         # the last call has nothing left to resume
        tree.dump_to_file(filename="checkpoint", dated=False)
        tree.archive.dump_to_file(filename="checkpoint_archive", dated=False)


tree = Tree([SumNode.root()], archive_size=3)
algo = BeamSearch(br=3, be=4)
algo.set_callback(save_checkpoint)
algo.grow(tree, depth=3)                   # stop early, as if interrupted

with open("checkpoint.json") as f:
    print(f.read())
```

Output:

```text
[{"id": 12, "path": [1, 1, 1], "fitness": 3}, {"id": 13, "path": [1, 1, 4], "fitness": 6}, {"id": 15, "path": [1, 4, 1], "fitness": 6}, {"id": 18, "path": [4, 1, 1], "fitness": 6}]
```

This example saves after every level. Writing the files takes time, so for
long searches save every few levels, for example `if dep % 10 == 0`. Pass
`breaklines=True` to put each node on its own line.

## Restarting from the file

Rebuild the nodes from their dictionaries and create a new tree with them:

```python
import json

from treebo import Tree
from treebo.algorithms.beam_search import BeamSearch


def load_nodes(filename):
    with open(filename) as f:
        dumps = json.load(f)
    nodes = []
    for data in dumps:
        node_id = data.pop("id")     # restore it as the node id, not as a node field
        node = SumNode(data)
        node.id = node_id
        node.compute()               # rebuild fields that JSON can't store exactly
        nodes.append(node)
    return nodes


nodes = load_nodes("checkpoint.json")
archive = load_nodes("checkpoint_archive.json")
tree = Tree(nodes,
            initial_archive=archive,
            node_count_init=max(node.id for node in nodes + archive) + 1,
            archive_size=3)
BeamSearch(br=3, be=4).grow(tree, initial_depth=3)

best = tree.archive.best
print(best["path"], best.fitness)
print(sorted(node.fitness for node in tree.archive.nodes))
```

Output:

```text
[1, 1, 1, 1, 1] 5
[5, 8, 8]
```

The result is the same as an uninterrupted search.

- `initial_archive` restores the archive. This matters when the algorithm keeps
  archived nodes across levels: `archive_levels=True`, which is the default for
  lazy-race tree search. With the default beam search settings, the next level
  refills the archive anyway.
- `node_count_init` makes the tree number new nodes after the saved ones, so
  ids stay unique.
- The file doesn't store the depth. Pass `initial_depth` if your callbacks or
  your `depth` limit use the level number. For `SumNode` the depth is the
  length of `path`.
- Create the tree with the same options and `comparison` as the original
  search. Creating a tree sets the comparison for the whole process (see
  [Setting a comparison](comparisons.md#one-comparison-per-process)).
- The algorithm can be different. For example, you can resume with a wider or
  narrower beam.

## Making nodes JSON-friendly

`dump_to_file` uses Python's `json` module, so every field returned by
`node.dump()` must be JSON-serializable. Sets and NumPy numbers are not. For
example, dumping `example/tsp/tsp.py` nodes raises
`TypeError: Object of type int64 is not JSON serializable`. JSON also turns
tuples into lists.

For such nodes, override `dump()` to return only plain values, such as lists
and Python numbers, that are enough to rebuild the node. Then rebuild the rest
in `compute()`, which `load_nodes` calls after loading. Keep the `id` entry
that `Node.dump()` adds:

```python
def dump(self):
    return {"id": self.id, "path": list(self["path"])}
```

## Continuing in the same process

A tree that stopped at a `depth` limit can also be grown again directly. Pass
the depth reached as `initial_depth`:

```python
tree = Tree([SumNode.root()], archive_size=3)
algo = BeamSearch(br=3, be=4)

algo.grow(tree, depth=2)                   # levels 1 and 2
print(len(tree.nodes), "active nodes at depth 2")

algo.grow(tree, initial_depth=2)           # level 3 to the end
print(tree.archive.best["path"], tree.node_count)
```

Output:

```text
4 active nodes at depth 2
[1, 1, 1, 1, 1] 48
```

`initial_depth` is where the level counter starts, so `depth` is still an
absolute target and callbacks see the true depth.

Back to the [documentation index](README.md).

---

Copyright (c) 2026 Carlos Ortega Absil

SPDX-License-Identifier: MPL-2.0

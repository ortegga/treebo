# Setting a callback

A callback is a function that the algorithm calls after every step of a search.
Use it to report progress, record statistics, save results or plot the tree.

```python
def callback(tree, dep):
    ...

algo.set_callback(callback)
```

- `tree` is the tree being grown, as it is after the step.
- `dep` is the step counter. For beam search it's the depth just reached. For
  lazy-race tree search it's the number of slot expansions. The counter
  continues from `initial_depth` when a search is
  [restarted](restarting.md).
- The return value is ignored.

The callback stays set on the algorithm object for later `grow` calls.
`algo.set_callback(None)` removes it.

## Reporting progress

This callback prints the population size and the best archived node after each
level. `test/test_07_mo_tsp_lrts.py` uses a similar progress line,
`f"{dep} : {len(tree.nodes)} / {len(tree.archive.nodes)}"`.

```python
from treebo import Tree
from treebo.algorithms.beam_search import BeamSearch


def print_progress(tree, dep):
    best = tree.archive.best
    print(f"depth {dep}: {len(tree.nodes)} nodes, "
          f"best so far {best['path'] if best else None}")


tree = Tree([SumNode.root()], archive_size=3)
algo = BeamSearch(br=3, be=4)
algo.set_callback(print_progress)
algo.grow(tree)
```

Output:

```text
depth 1: 3 nodes, best so far [1]
depth 2: 4 nodes, best so far [1, 1]
depth 3: 4 nodes, best so far [1, 1, 1]
depth 4: 4 nodes, best so far [1, 1, 1, 1]
depth 5: 4 nodes, best so far [1, 1, 1, 1, 1]
depth 6: 0 nodes, best so far [1, 1, 1, 1, 1]
```

The search ends with an extra call in which `tree.nodes` is empty. That's the
step where the complete sequences were branched and returned no children. The
archive is unchanged by that step.

## Recording a history

A callback can keep data in a list or any other object it can reach, such as a
closure or a bound method:

```python
history = []
algo = BeamSearch(br=3, be=4)
algo.set_callback(lambda tree, dep: history.append(
    (dep, min((node.fitness for node in tree.nodes), default=None))))

algo.grow(Tree([SumNode.root()], archive_size=3))
print(history)
```

Output:

```text
[(1, 1), (2, 2), (3, 3), (4, 4), (5, 5), (6, None)]
```

## Plotting at the end of a search

The tree's plot methods need the `plot` extra (see
[Installation](installation.md#optional-extras)). `tree.show_jay()` draws a
histogram of the `jay` values of the population and of the archive. For two
objectives, `tree.show_jay(n_obj=2)` draws a scatter plot instead, and the
optional `ref` argument adds a reference front. Since the last call sees an
empty population, it's a convenient moment to plot the final result.
`test/test_07_mo_tsp_lrts.py` plots its two-objective archive this way:

```python
def plot_at_end(tree, dep):
    if not tree.nodes:
        tree.show_jay()

algo = BeamSearch(br=3, be=4)
algo.set_callback(plot_at_end)
algo.grow(Tree([SumNode.root()], archive_size=3))
```

`tree.show_fitness()` plots the `fitness` values in the same way. To plot after
every step, call the plot method without the `if`. Each call opens a figure
window.

## Callbacks in lazy-race tree search

During a lazy-race tree search the population is grouped into slots.
`len(tree.nodes)` and `for node in tree.nodes` still work on all active nodes,
and `tree.nodes.keys()` gives the keys of the remaining slots:

```python
from treebo.algorithms.lazy_race_tree_search import LazyRaceTreeSearch

algo = LazyRaceTreeSearch(br=3, be=2)
algo.set_callback(lambda tree, dep: print(dep, len(tree.nodes), sorted(tree.nodes.keys())))
algo.grow(Tree([RaceSumNode.root()], archive_size=3,
               archive_key="jay", archive_condition="archivable"))
```

Output (first lines):

```text
1 3 [0, 1]
2 4 [0, 1, 2]
3 4 [0, 1, 2]
4 5 [0, 1, 2]
```

`RaceSumNode` is defined in
[Running a search](searches.md#lazy-race-tree-search).

## Keep callbacks light

The callback runs in the main process between steps, even when `nproc > 1`.
Anything slow it does, such as plotting or writing files, adds to every step.
Do slow work only every few steps or only at the end.
[Restarting a search](restarting.md) shows a callback that saves checkpoints
with `tree.dump_to_file`.

Next: [Restarting a search](restarting.md).

---

Copyright (c) 2026 Carlos Ortega Absil

SPDX-License-Identifier: MPL-2.0

# treebo

`treebo` is a library for combinatorial tree searches. It is designed to
make it quick to prototype algorithms whose search state can be compared using
several kinds of logic, including single-objective (SO) and multi-objective
(MO) comparisons.

The main algorithmic frameworks are beam search and its derived lazy-race tree
search modules. A smaller branch-and-bound module is also available and
is still under development. The library provides the containers, comparison
strategies, tree/archive infrastructure, and extension points needed to design
and test new search algorithms.

## Installation

`treebo` requires Python 3.12 or newer. From the repository root, install it
in editable mode inside a virtual environment:

```bash
pip install -e .
```

Optional extras are available for plotting (`plot`), the repository examples
(`examples`), the test suite (`test`), or all of them (`dev`):

```bash
pip install -e ".[dev]"    # equivalent to: pip install -r requirements.txt
```

The repository is organised as follows:

- `src/treebo/`: the installable library.
- `docs/`: the user guide (not installed).
- `example/`: runnable examples (not installed).
- `test/`: the test suite (not installed).

Run the tests from the repository root with either of:

```bash
pytest
python -m unittest discover -s test -t .
```

## Documentation

The [user guide](docs/README.md) covers
[installation](docs/installation.md), [basic usage](docs/basic-usage.md),
[setting a comparison](docs/comparisons.md),
[creating a tree](docs/trees.md), [running a search](docs/searches.md),
[setting a callback](docs/callbacks.md) and
[restarting a search](docs/restarting.md).

## Core Model

A problem is expressed through a `Node` subclass. A node stores the current
state and its objective values, and implements how children are generated.
`Tree` owns the active population and optional archive. An `Algorithm` expands,
compares, prunes, and archives those nodes.

The main problem-specific business logic lives in two node methods: `branch`
creates the next candidate states, while `compute` derives the partial solution
objective values and other state-dependent fields used by the search. A small
`root` classmethod is often useful for constructing and evaluating the tree
roots fed to the search.

The two conventional objective fields are:

- `fitness`: the objective value used to evaluate a search node internally during
  the search. It may be a scalar or an objective vector.
- `jay`: the main problem objective, often used as the archive sorting key. When it
  is not set explicitly, it falls back to `fitness`. To archive by `jay`, configure
  `TreeStorage(archive_key="jay")` when constructing the tree.

Comparison rules are configured through `Comparison` and can be selected by
node field. This lets one search use ordinary scalar ordering for one field and
multi-objective or Pareto logic for another.

## Atomic Beam Search

The following complete example searches for the lowest-sum sequence of six
values. Each node represents a partial sequence; beam search expands one level
at a time and keeps only the four best partial sequences.

```python
from treebo.algorithms.beam_search import BeamSearch
from treebo import Node, Tree


class SumNode(Node):
    VALUES = (1, 4, 7, 12)

    @classmethod
    def root(cls, first_value):
        root = cls(path=[first_value])
        root.compute()
        return root

    def compute(self):
        self["depth"] = len(self["path"])
        self.fitness = sum(self["path"])

    def branch(self, br=None):
        values = self.VALUES if br is None else self.VALUES[:br]
        children = []
        for value in values:
            child = SumNode(path=self["path"] + [value])
            child.compute()
            children.append(child)
        return children


root = SumNode.root(first_value=1)
tree = Tree([root], archive_size=1)
algorithm = BeamSearch(br=3, be=4)
tree = algorithm.grow(tree, depth=5)

print(f"Best solution found after {tree.node_count} evaluations:\n", 
      tree.archive.best.pretty())
```

The same example is available as
[`example/beam_sum.py`](example/beam_sum.py). Once `treebo` is installed, it
can be run from the repository root with:

```bash
python example/beam_sum.py
```

The detailed guides are indexed in [docs/README.md](docs/README.md).

The important boundary is the node subclass: the framework does not need to
know what a partial solution means. The node's `branch` and `compute`
methods contain the problem-specific business logic, while `Tree` and
`BeamSearch` handle population management, comparison, pruning, and archiving.

## Search Frameworks

### Beam search

`BeamSearch` expands the entire active population by one depth, optionally
archives the branch or the pruned level, and retains the configured beam. The
low-memory variant performs prune-add-prune steps while branching so that large
intermediate levels do not all remain live at once. Besides space complexity,
this can also reduce the time complexity of searches with expensive pruning, e.g.
with MO fitness.

Channeled beam search temporarily groups candidates by a channel field and
prunes each channel independently. This is useful when diversity or resource
classes should be preserved during selection.

All beam search variants allow for parallel branching, while pruning remains 
sequential.

### Lazy-race tree search

`LazyRaceTreeSearch` groups nodes into slots and expands one slot at a time.
By default it selects the minimum slot key. Pruning is also independent within
each slot.

Slots often represent solution timeline slices. Lazy-race tree search mitigates the 
unfair comparison of same-depth partial solutions of different duration incurred by 
beam searches.

Its multi-index mode can select among non-dominated slot keys, making it suitable
for searches where the exploration rhythm must be controlled over budgets other than
time. Channeled and low-memory variants are also provided.

Lazy-race tree search variants allow for parallel branching and pruning steps. The 
same multiprocessing pool is used for both.

### Branch and bound

`BnB` is a smaller branch-and-bound framework that relies on the node subclass
to implement `branch_and_bound`, which takes the entire tree as argument.
It is useful for experimentation, but its API and behavior are less mature than
the beam search and lazy-race tree search modules.

## Containers and Comparisons

The core containers include:

- `NodeList`: flat list storage.
- `NodeSet`: identity-based storage with fast membership checks.
- `NodeDict`: buckets nodes by a node field. Values can be any container.
- `Archive`: bounded storage that retains selected nodes.
- `MultiHashed`: synchronized capacity-bounded indexes over several node
  fields (experimental).

Tree hashing means that nodes are grouped into bounded buckets by a hash/index
field, so pruning can preserve representation across categories instead of
selecting only from one global population. Experimental multi-hashing applies
that idea across several fields at once; a node is retained only while it
survives every configured index.

Comparison strategies include scalar/lexicographic ordering, multi-objective
ordering, Pareto selection, and preshuffled variants. Custom comparison classes
can implement the common sorting, selection, pruning, and reference interface.

## Repository Examples

- [`example/tsp/tsp.py`](example/tsp/tsp.py): compact
  combinatorial TSP node model.
- [`example/beam_sum.py`](example/beam_sum.py): atomic
  beam-search walkthrough.
- [`example/kro/`](example/kro/): a KRO/TSP-style benchmark example.

The test suite under `test/` contains smaller examples of tree
hashing, channeling, slots, comparisons, archives, and multi-hash containers.

## License

This project is licensed under the Mozilla Public License 2.0. See the
[`LICENSE`](LICENSE) file for the full text.

## Copyright

Copyright © 2026 Carlos Ortega Absil.

For copyright and attribution information, see [NOTICE.md](NOTICE.md).

## Citation

If you use this software in academic research, scientific publications, or other scholarly work, please cite it using its DOI.

[![DOI](https://zenodo.org/badge/github/1479887177.svg)](https://doi.org/10.5281/zenodo.24731900)

For the recommended citation format, see [NOTICE.md](NOTICE.md).

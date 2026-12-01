# Installation

## Requirements

- Python 3.12 or newer.
- `numpy`, `pandas` and `pygmo`, which are installed automatically.

`pygmo` publishes pip wheels for Linux only. On other platforms, install it from
conda-forge before installing `treebo`:

```bash
conda install -c conda-forge pygmo
```

## Installing from the repository

Create a virtual environment and install the package from the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

Leave out `-e` if you don't need an editable install.

## Optional extras

| Extra      | Adds                    | Needed for                                  |
|------------|-------------------------|---------------------------------------------|
| `plot`     | `matplotlib`, `seaborn` | `Tree.show_jay`, `Tree.show_fitness` and the other plot methods |
| `examples` | `scipy`                 | the KRO benchmark in `example/kro/`         |
| `test`     | `pytest`, `scipy`       | running the test suite                      |
| `dev`      | all of the above        | development                                 |

```bash
pip install -e ".[plot]"
pip install -e ".[dev]"     # equivalent to: pip install -r requirements.txt
```

## Checking the installation

```bash
python -c "import treebo; print(treebo.__version__)"
```

Run the examples and the tests from the repository root:

```bash
python example/beam_sum.py
pytest
```

The installed package contains only the `treebo` library. The `example/` and
`test/` folders are not installed, so use a repository checkout to run them.

---

Copyright (c) 2026 Carlos Ortega Absil

SPDX-License-Identifier: MPL-2.0

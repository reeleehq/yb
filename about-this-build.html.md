# About this build

This documentation was built on **2026-12-23 00:12 UTC** from commit 58b4208 on branch main, for **yb 0.1.55** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.1.55) is behind the latest release on PyPI (0.1.56): `pip install yb` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 58b4208749f3229cc7874cf741ad29a0bb2f73d6 |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/reeleehq/yb           |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | reeleehq/yb                                                                   |
| Run          | 51205241515                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 58b4208749f3229cc7874cf741ad29a0bb2f73d6 (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.26  |
| Sphinx   | 9.1.1   |
| docutils | 0.22.4  |
| Python   | 3.12.16 |

## Configuration as resolved

|               |                           |
|---------------|---------------------------|
| theme         | auto (Sphinx theme furo)  |
| accent        | #006787                   |
| api_generator | autosummary               |
| ignore        | tests/, scrap/, examples/ |
| agent_outputs | true                      |
| aggregates    | md                        |
| ai_artifacts  | true                      |

## Package on PyPI

Latest release: 0.1.56, newer than the documented version (0.1.55).

## Reproduce

```bash
git clone https://github.com/reeleehq/yb && cd yb
git checkout 58b4208749f3229cc7874cf741ad29a0bb2f73d6
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).

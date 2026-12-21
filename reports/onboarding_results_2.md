| Library | Predicted (confidence) | Outcome | Docs folder | Pages | Words | Tag (how) |
|---|---|---|---|---|---|---|
| astral-sh/ruff | registered (80%) | registered | docs | 16 | 27994 | 0.17.8 (strict) |
| astral-sh/uv | registered (80%) | registered | docs | 81 | 74337 | 0.14.0 (strict) |
| tiangolo/sqlmodel | registered (60%) | registered | docs | 65 | 72057 | 0.0.51 (strict) |
| scrapy/scrapy | registered (85%) | registered | docs | 60 | 145989 | 2.20.0 (strict) |
| networkx/networkx | registered (75%) | registered | doc | 175 | 80074 | networkx-3.7 (repo) |
| mkdocs/mkdocs | registered (80%) | registered | docs | 19 | 39391 | 1.6.1 (strict) |
| pre-commit/pre-commit.com | refused (70%) | refused |  |  |  |  () |
| expressjs/express | refused (70%) | refused |  |  |  |  () |
| gin-gonic/gin | refused (50%) | refused |  |  |  |  () |
| tokio-rs/tokio | refused (65%) | refused |  |  |  |  () |
| huggingface/datasets | registered (80%) | registered | docs/source | 58 | 56756 | 5.2.0 (strict) |
| pydantic/pydantic-settings | registered (50%) | refused |  |  |  |  () |
| sympy/sympy | registered (50%) | registered | doc/src | 292 | 177658 | 1.14.0 (strict) |
| docker/compose | refused (50%) | registered | docs/reference | 46 | 10056 | v5.8.1 (strict) |
| nodejs/node | registered (55%) | registered | doc | 158 | 1563625 | v26.15.1 (strict) |
| cli/cli | refused (60%) | registered | docs | 28 | 24672 | v2.108.0 (strict) |

Refusal reasons:

- **pre-commit/pre-commit.com**: REFUSED (nothing registered): no stable release tag found (looked for 1.2.3, v1.2.3, rel_1_2_3, <repo>-1.2.3, <repo>@1.2.3); pass --tag, or, for a docs-only repository with no releases, --ref <branch> to pin the docs to that branch's current commit (a dated sn
- **expressjs/express**: REFUSED (nothing registered): no docs folder found (no docs/, doc/, documentation/ ... holding text files, and no top-level folder with 10+ documents). The docs may be generated from code, in another repository, or in an unsupported format.
- **gin-gonic/gin**: REFUSED (nothing registered): found a docs-like folder 'docs' but no document type is common enough in it ({'.md': 1})
- **tokio-rs/tokio**: REFUSED (nothing registered): refused: 'docs/contributing' holds only 6 pages / 4682 words (minimum 5 pages and 5000 words); too small to answer from
- **pydantic/pydantic-settings**: REFUSED (nothing registered): found a docs-like folder 'docs' but no document type is common enough in it ({'.md': 1})

| Library | Predicted (confidence) | Outcome | Docs folder | Pages | Words | Tag (how) |
|---|---|---|---|---|---|---|
| pallets/jinja | registered (90%) | registered | docs | 13 | 17621 | 3.1.6 (strict) |
| pytest-dev/pluggy | registered (50%) | refused |  |  |  |  () |
| python-poetry/poetry | registered (85%) | registered | docs | 16 | 33376 | 2.5.3 (strict) |
| pypa/pip | registered (80%) | registered | docs/html | 91 | 62917 | 26.3.1 (strict) |
| encode/django-rest-framework | registered (85%) | registered | docs | 69 | 108906 | 3.18.3 (strict) |
| fastify/fastify | registered (90%) | registered | docs | 42 | 79572 | v5.12.10 (strict) |
| vitejs/vite | registered (80%) | registered | docs | 58 | 71944 | v8.4.4 (strict) |
| axios/axios | refused (60%) | registered | docs | 142 | 102645 | v1.22.0 (strict) |
| expressjs/express | refused (85%) | refused |  |  |  |  () |
| sveltejs/svelte | registered (60%) | registered | site/content/tutorial | 88 | 11215 | v3.59.2 (strict) |
| traefik/traefik | registered (80%) | registered | docs/content | 175 | 200431 | v3.8.3 (strict) |
| prometheus/prometheus | registered (70%) | registered | docs | 30 | 80520 | v3.17.0 (strict) |
| spf13/cobra | registered (55%) | registered | site/content | 13 | 11013 | v1.10.2 (strict) |
| rust-lang/mdBook | registered (70%) | registered | guide/src | 35 | 15964 | v0.5.4 (strict) |
| tokio-rs/axum | refused (80%) | registered | axum/src/docs | 16 | 5315 | v0.4.0 (strict) |
| spring-projects/spring-boot | refused (85%) | refused |  |  |  |  () |
| rails/rails | registered (75%) | registered | guides/source | 75 | 383142 | v8.1.4.1 (strict) |

Refusal reasons:

- **pytest-dev/pluggy**: REFUSED (nothing registered): found a docs-like folder 'docs' but no document type is common enough in it ({'.rst': 2, '.txt': 1})
- **expressjs/express**: REFUSED (nothing registered): no docs folder found (no docs/, doc/, documentation/ ... holding text files, and no top-level folder with 10+ documents). The docs may be generated from code, in another repository, or in an unsupported format.
- **spring-projects/spring-boot**: REFUSED (nothing registered): found a docs-like folder 'documentation/spring-boot-docs/src/docs/dokka' but no document type is common enough in it ({'.md': 1})

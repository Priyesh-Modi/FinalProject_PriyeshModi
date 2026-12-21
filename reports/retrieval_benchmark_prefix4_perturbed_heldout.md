# Retrieval benchmark: variant `prefix4`

| Library | Set | Scored | hit@6 | hit@10 | hit@20 | MRR | Chunks | Build s | ms/query |
|---|---|---|---|---|---|---|---|---|---|
| aiohttp | held_out | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 417 | 0.02 | 2.4 |
| axum | held_out | 2 | 1.00 | 1.00 | 1.00 | 0.75 | 83 | 0.0 | 0.5 |
| django | held_out | 1 | 1.00 | 1.00 | 1.00 | 0.33 | 5684 | 0.28 | 20.3 |
| fastify | held_out | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 583 | 0.03 | 2.9 |
| mdbook | held_out | 2 | 0.50 | 1.00 | 1.00 | 0.56 | 131 | 0.01 | 0.9 |
| numpy | held_out | 3 | 0.67 | 0.67 | 0.67 | 0.68 | 2750 | 0.12 | 9.5 |
| poetry | held_out | 0 | 0.00 | 0.00 | 0.00 | 0.00 | 240 | 0.01 | 0.0 |
| pytest | held_out | 3 | 0.67 | 0.67 | 1.00 | 0.52 | 1891 | 0.1 | 7.7 |
| scikit-learn | held_out | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 2460 | 0.12 | 12.5 |
| sphinx | held_out | 2 | 0.50 | 1.00 | 1.00 | 0.57 | 1301 | 0.06 | 6.9 |
| tornado | held_out | 4 | 0.75 | 0.75 | 1.00 | 0.45 | 384 | 0.01 | 2.0 |
| typer | held_out | 4 | 1.00 | 1.00 | 1.00 | 0.50 | 420 | 0.02 | 1.6 |
| uvicorn | held_out | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 97 | 0.0 | 1.0 |

| Group | Libraries | Questions | macro hit@6 | macro hit@10 | macro hit@20 | micro hit@6 | hit@6 on low-overlap questions |
|---|---|---|---|---|---|---|---|
| all | 13 | 29 | 0.776 | 0.853 | 0.897 | 0.828 | 0.6 (n=5) |
| tuning | 0 | 0 | None | None | None | 0.0 | 0.0 (n=0) |
| held_out | 13 | 29 | 0.776 | 0.853 | 0.897 | 0.828 | 0.6 (n=5) |

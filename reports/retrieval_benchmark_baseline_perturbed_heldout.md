# Retrieval benchmark: variant `baseline`

| Library | Set | Scored | hit@6 | hit@10 | hit@20 | MRR | Chunks | Build s | ms/query |
|---|---|---|---|---|---|---|---|---|---|
| aiohttp | held_out | 3 | 1.00 | 1.00 | 1.00 | 0.83 | 417 | 0.02 | 0.5 |
| axum | held_out | 2 | 1.00 | 1.00 | 1.00 | 0.50 | 83 | 0.0 | 0.1 |
| django | held_out | 1 | 0.00 | 0.00 | 1.00 | 0.07 | 5684 | 0.27 | 10.8 |
| fastify | held_out | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 583 | 0.03 | 1.0 |
| mdbook | held_out | 2 | 1.00 | 1.00 | 1.00 | 0.27 | 131 | 0.0 | 0.2 |
| numpy | held_out | 3 | 0.67 | 0.67 | 0.67 | 0.68 | 2750 | 0.13 | 4.6 |
| poetry | held_out | 0 | 0.00 | 0.00 | 0.00 | 0.00 | 240 | 0.01 | 0.0 |
| pytest | held_out | 3 | 0.67 | 0.67 | 0.67 | 0.45 | 1891 | 0.1 | 2.6 |
| scikit-learn | held_out | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 2460 | 0.12 | 7.1 |
| sphinx | held_out | 2 | 1.00 | 1.00 | 1.00 | 0.67 | 1301 | 0.06 | 2.0 |
| tornado | held_out | 4 | 0.75 | 1.00 | 1.00 | 0.57 | 384 | 0.01 | 0.5 |
| typer | held_out | 4 | 0.75 | 1.00 | 1.00 | 0.79 | 420 | 0.02 | 0.5 |
| uvicorn | held_out | 2 | 1.00 | 1.00 | 1.00 | 0.75 | 97 | 0.0 | 0.1 |

| Group | Libraries | Questions | macro hit@6 | macro hit@10 | macro hit@20 | micro hit@6 | hit@6 on low-overlap questions |
|---|---|---|---|---|---|---|---|
| all | 13 | 29 | 0.756 | 0.795 | 0.872 | 0.828 | 0.8 (n=5) |
| tuning | 0 | 0 | None | None | None | 0.0 | 0.0 (n=0) |
| held_out | 13 | 29 | 0.756 | 0.795 | 0.872 | 0.828 | 0.8 (n=5) |

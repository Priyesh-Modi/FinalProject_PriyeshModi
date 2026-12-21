# Retrieval benchmark: variant `baseline`

| Library | Set | Scored | hit@6 | hit@10 | hit@20 | MRR | Chunks | Build s | ms/query |
|---|---|---|---|---|---|---|---|---|---|
| aiohttp | held_out | 14 | 0.79 | 0.79 | 0.93 | 0.55 | 417 | 0.02 | 0.6 |
| axum | held_out | 7 | 1.00 | 1.00 | 1.00 | 0.83 | 83 | 0.0 | 0.1 |
| django | held_out | 15 | 0.80 | 0.87 | 0.93 | 0.56 | 5684 | 0.26 | 9.8 |
| fastify | held_out | 14 | 0.93 | 0.93 | 1.00 | 0.90 | 583 | 0.03 | 0.9 |
| mdbook | held_out | 15 | 0.73 | 0.80 | 0.87 | 0.60 | 131 | 0.0 | 0.2 |
| numpy | held_out | 15 | 0.93 | 1.00 | 1.00 | 0.77 | 2750 | 0.12 | 4.3 |
| poetry | held_out | 13 | 0.85 | 0.92 | 0.92 | 0.70 | 240 | 0.01 | 0.4 |
| pytest | held_out | 15 | 0.67 | 0.73 | 0.73 | 0.50 | 1891 | 0.1 | 2.4 |
| scikit-learn | held_out | 15 | 0.87 | 0.93 | 0.93 | 0.56 | 2460 | 0.12 | 4.0 |
| sphinx | held_out | 15 | 0.93 | 0.93 | 0.93 | 0.75 | 1301 | 0.06 | 1.7 |
| tornado | held_out | 13 | 0.69 | 1.00 | 1.00 | 0.63 | 384 | 0.01 | 0.5 |
| typer | held_out | 15 | 0.93 | 1.00 | 1.00 | 0.72 | 420 | 0.02 | 0.5 |
| uvicorn | held_out | 5 | 1.00 | 1.00 | 1.00 | 0.77 | 97 | 0.0 | 0.1 |

| Group | Libraries | Questions | macro hit@6 | macro hit@10 | macro hit@20 | micro hit@6 | hit@6 on low-overlap questions |
|---|---|---|---|---|---|---|---|
| all | 13 | 171 | 0.855 | 0.916 | 0.942 | 0.842 | 0.66 (n=53) |
| tuning | 0 | 0 | None | None | None | 0.0 | 0.0 (n=0) |
| held_out | 13 | 171 | 0.855 | 0.916 | 0.942 | 0.842 | 0.66 (n=53) |

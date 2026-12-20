# Retrieval benchmark: variant `prefix4`

| Library | Set | Scored | hit@6 | hit@10 | hit@20 | MRR | Chunks | Build s | ms/query |
|---|---|---|---|---|---|---|---|---|---|
| aiohttp | held_out | 14 | 0.64 | 0.71 | 0.93 | 0.50 | 417 | 0.02 | 2.4 |
| axum | held_out | 7 | 1.00 | 1.00 | 1.00 | 0.91 | 83 | 0.0 | 0.7 |
| django | held_out | 15 | 0.73 | 0.73 | 1.00 | 0.54 | 5684 | 0.27 | 20.8 |
| fastify | held_out | 14 | 0.93 | 0.93 | 1.00 | 0.83 | 583 | 0.03 | 3.0 |
| mdbook | held_out | 15 | 0.87 | 0.93 | 0.93 | 0.71 | 131 | 0.01 | 0.8 |
| numpy | held_out | 15 | 0.93 | 0.93 | 0.93 | 0.78 | 2750 | 0.12 | 10.4 |
| poetry | held_out | 13 | 0.92 | 0.92 | 0.92 | 0.61 | 240 | 0.01 | 1.3 |
| pytest | held_out | 15 | 0.67 | 0.67 | 0.73 | 0.48 | 1891 | 0.1 | 7.3 |
| scikit-learn | held_out | 15 | 0.87 | 0.87 | 0.93 | 0.51 | 2460 | 0.12 | 11.8 |
| sphinx | held_out | 15 | 0.80 | 0.93 | 0.93 | 0.66 | 1301 | 0.06 | 5.3 |
| tornado | held_out | 13 | 0.85 | 0.92 | 0.92 | 0.69 | 384 | 0.01 | 1.9 |
| typer | held_out | 15 | 0.93 | 1.00 | 1.00 | 0.59 | 420 | 0.02 | 1.4 |
| uvicorn | held_out | 5 | 1.00 | 1.00 | 1.00 | 0.90 | 97 | 0.0 | 1.0 |

| Group | Libraries | Questions | macro hit@6 | macro hit@10 | macro hit@20 | micro hit@6 | hit@6 on low-overlap questions |
|---|---|---|---|---|---|---|---|
| all | 13 | 171 | 0.857 | 0.889 | 0.942 | 0.842 | 0.717 (n=53) |
| tuning | 0 | 0 | None | None | None | 0.0 | 0.0 (n=0) |
| held_out | 13 | 171 | 0.857 | 0.889 | 0.942 | 0.842 | 0.717 (n=53) |

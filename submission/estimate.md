# Cost and latency estimate

Figures from [`cost_report.md`](cost_report.md) and [`cost_report.csv`](cost_report.csv) (`python -m twenty.report --runs 20`).

## The run

- **Model:** gpt-6-luna
- **Date of the run:** 3 December 2026
- **Games played:** 20, all won (each a fixed script of 18 questions, 1 hint and a final correct guess: 20 moves and
  19 paid model calls per game)
- **Prices used:** $0.10 per million input tokens and $0.50 per million output tokens (OpenAI's standard list price for
  gpt-6-luna, checked on 3 December 2026)

## Latency: how long the player waits

- **Average AI response time per question:** 1.18 s (95th percentile: 1.87 s; slowest single move: 3.62 s), from the
  *Model move* row.
- **What that feels like:** a short pause, like the host taking a breath before answering. Most answers arrive in
  about a second, which the host's "thinking" animation covers; only about 1 move in 20 takes close to 2 seconds, and
  a rare one takes 3–4 seconds, which starts to feel slow but is still fine for a guessing game.
- **A whole game (20 moves):** about 22.5 s of waiting in total (*Game* row; 95th percentile 25.4 s), so almost all
  of a game's time is the player's own thinking, not the model.
- No reply was unreadable: 0 retries in 380 calls.

## Cost

| | US dollars |
|---|---|
| Average cost of one game | $0.00069 |
| 100 games (average × 100) | $0.069 (about 7 cents) |
| 1,000 games (average × 1,000) | $0.69 |

Tokens per game (average): 2,943 input and 783 output. Output tokens are five times more expensive, so although there
are almost four times fewer of them, they are the larger part of the bill: about $0.00039 of output against $0.00029
of input per game (57% / 43%). The whole 20-game run cost $0.014.

## One idea to make it cheaper or faster

**Cap the reply length and turn the model's reasoning down.** The host only has to return a short JSON answer such as
`{"answer": "yes"}`, which is a handful of tokens, yet each call averages about 41 output tokens. The extra is most
likely the model's internal reasoning, which is billed as output. Asking for minimal reasoning effort and setting
`max_completion_tokens` to a small limit in `twenty/llm.py` should cut output tokens per game roughly in half. Since
output is 57% of the cost, I expect the cost per game to drop by about a quarter to a third (to roughly $0.0005), and
each answer to come back a little faster because fewer tokens are generated. The risk is a less careful answer on
tricky questions, so I would re-run this report and check that all 20 games are still won before keeping the change.

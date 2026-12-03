# Cost and latency estimate

> **To fill in** after running `python -m twenty.report --runs 20` (see DEVELOPING.md → *Cost and speed report*).
> Copy the two report files here as `cost_report.md` and `cost_report.csv`, then replace every `[…]` below with the
> figures from `cost_report.md`.

## The run

- **Model:** gpt-4o-mini
- **Date of the run:** […]
- **Games played:** […] (each a fixed script of 18 questions, 1 hint and a final correct guess: 20 moves and 19
  paid model calls per game)
- **Prices used:** $0.15 per million input tokens and $0.60 per million output tokens (OpenAI's list price for
  gpt-4o-mini, checked on 3 December 2026)

## Latency: how long the player waits

- **Average AI response time per question:** […] s (95th percentile: […] s), from the *Model move* row.
- **What that feels like:** […]. For example: under about 1 second feels instant, like talking to someone; 1–2
  seconds is a short pause that the host's "thinking" animation covers; much more than 3 seconds starts to feel slow.
- **A whole game (20 moves):** about […] s of waiting in total (*Game* row), so most of a game's time is the
  player's own thinking, not the model.

## Cost

| | US dollars |
|---|---|
| Average cost of one game | $[…] |
| 100 games (average × 100) | $[…] |
| 1,000 games (average × 1,000) | $[…] |

Tokens per game (average): […] input, […] output. Input tokens are most of the cost: every question resends the
host's instructions and the secret's facts.

## One idea to make it cheaper or faster

**A shorter host prompt plus OpenAI's JSON mode.** Every call resends the same instructions and the secret's nine
facts before the player's question, so input tokens are most of the bill, while the reply is only a few tokens.
Trimming the instructions and keeping only the facts the host needs should cut input tokens by roughly a third.
Because the cost is almost all input, I expect the cost per game to drop by about the same share.
Asking for JSON through the API's `response_format` (instead of only in the prompt) should also stop
unreadable replies, so the retries counted in the report (each one doubles that move's cost and waiting time) go to
zero. I expect a slightly shorter wait per question and the same answers. (A cheaper or faster model would lower cost
too, but could answer less reliably.)

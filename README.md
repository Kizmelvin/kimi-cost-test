# Kimi on Chutes: cost per completed task

This is the test behind the article "Kimi API guide: which Kimi model to call on Chutes" (ADD LINK ONCE PUBLISHED).

It gives the same bug-fix task to each Kimi model on Chutes, three times each, and reports
pass rate, input / cached / output tokens, time, retries, cost per run and cost per completed task.

## The task

`task/cart.py` is a small shopping cart module with four bugs. Its docstring lists the pricing rules.
At the start, 3 of the 10 tests in `task/test_cart.py` fail.

The model gets the prompt in `PROMPT.md` and three tools (`read_file`, `write_file`, `run_tests`).
It may only change `cart.py`. When it stops calling tools, the script runs the 10 visible tests
plus 4 hidden tests (`hidden_tests.py`) that the model never sees. A run counts as completed
only if all 14 pass.

## Run it

```bash
pip install openai pytest
export CHUTES_API_KEY="cpk_..."
python run_test.py                                   # 3 runs per model
python run_test.py --runs 1                          # quick check
python run_test.py --models moonshotai/Kimi-K3-TEE   # one model
```

You need a Chutes account with credit. Our full run (9 runs) cost about $0.28.
Before you run it, update `PRICES` in `run_test.py` from https://llm.chutes.ai/v1/models.

Settings: temperature 1.0, up to 16,384 output tokens per call, up to 20 turns per run,
up to 3 retries per request.

## Our results (November 30, 2026)

| Model | Passed | Avg time per run | Avg tokens (input / output) | Input billed at cached rate | Cost per completed task |
| --- | --- | --- | --- | --- | --- |
| Kimi-K2.7-Code | 3/3 | 59 s | 15,071 / 5,862 | 56% | $0.0274 |
| Kimi-K2.6-TEE | 3/3 | 281 s | 27,884 / 11,596 | 4% | $0.0314 |
| Kimi-K3-TEE | 3/3 | 104 s | 10,283 / 3,149 | 78% | $0.0356 |

This is one task with three runs per model, not a benchmark. Raw output is in `results_2026-11-30/`:
`results.csv` (one row per run), `test_output.txt` (the script's printed log) and
`kimi_models.json` (the Kimi entries from the Chutes model list on the test day).

## Files

- `PROMPT.md`: the exact prompt every run started with
- `run_test.py`: runs the test and prints the results table
- `task/cart.py`, `task/test_cart.py`: the broken starting code and the visible tests
- `hidden_tests.py`: the 4 tests the model never sees
- `kimi_tool_call.py`: the tool-calling example from the article
- `results_2026-11-30/`: our raw results

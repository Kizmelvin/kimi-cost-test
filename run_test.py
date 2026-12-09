"""Run the same coding task on each Kimi model on Chutes and report
pass/fail, tokens, time, retries and cost per completed task.

Usage:
    pip install openai pytest
    export CHUTES_API_KEY="cpk_..."
    python run_test.py               # 3 runs per model
    python run_test.py --runs 1      # quick check

The model gets three tools: read_file, write_file and run_tests.
It may only change cart.py. When it stops calling tools (or hits the
turn limit), we run the visible tests plus four hidden tests it never
saw. "Completed" means all 14 pass.
"""

import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from openai import OpenAI, APIError, APIConnectionError, RateLimitError

HERE = Path(__file__).parent
BASE_URL = "https://llm.chutes.ai/v1"

# USD per 1M tokens: (input, output, cached input).
# Chutes prices on December 8, 2026. Re-check against https://llm.chutes.ai/v1/models before you run.
PRICES = {
    "moonshotai/Kimi-K2.6-TEE": (0.54, 2.28, 0.054),
    "moonshotai/Kimi-K2.7-Code": (0.832, 3.50, 0.167),
    "moonshotai/Kimi-K3-TEE": (1.85, 9.50, 0.14),
}

MAX_TURNS = 20
MAX_TOKENS = 16384
TEMPERATURE = 1.0

PROMPT = """You are working in a small Python project with two files:
cart.py and test_cart.py. Some tests in test_cart.py fail.

Fix cart.py so that it follows every rule in its docstring and the
tests pass. Do not edit test_cart.py. Use the tools to read files,
write cart.py and run the tests. When you are done, reply with one
short sentence and no tool call."""

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a file in the project.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Replace the full contents of cart.py.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "content": {"type": "string"},
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_tests",
            "description": "Run pytest on test_cart.py and return the output.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
]


def pytest(workdir, files):
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *files],
        cwd=workdir, capture_output=True, text=True, timeout=60,
    )
    return proc.returncode == 0, (proc.stdout + proc.stderr)[-4000:]


def run_tool(workdir, name, args):
    if name == "read_file":
        p = workdir / Path(args.get("path", "")).name
        return p.read_text() if p.exists() else "No such file."
    if name == "write_file":
        if Path(args.get("path", "")).name != "cart.py":
            return "Only cart.py can be changed."
        (workdir / "cart.py").write_text(args.get("content", ""))
        return "Wrote cart.py."
    if name == "run_tests":
        return pytest(workdir, ["test_cart.py"])[1]
    return f"Unknown tool {name}."


def call(client, model, messages, stats):
    for attempt in range(4):
        try:
            return client.chat.completions.create(
                model=model, messages=messages, tools=TOOLS,
                max_tokens=MAX_TOKENS, temperature=TEMPERATURE,
            )
        except (RateLimitError, APIConnectionError, APIError) as e:
            stats["retries"] += 1
            print(f"    retry {attempt + 1}: {e}", file=sys.stderr)
            time.sleep(5 * (attempt + 1))
    raise RuntimeError("request kept failing")


def one_run(client, model):
    workdir = Path(tempfile.mkdtemp())
    for f in ("cart.py", "test_cart.py"):
        shutil.copy(HERE / "task" / f, workdir / f)

    stats = {"input": 0, "cached": 0, "output": 0, "reasoning": 0,
             "turns": 0, "retries": 0, "finish": ""}
    messages = [{"role": "user", "content": PROMPT}]
    start = time.time()

    for _ in range(MAX_TURNS):
        resp = call(client, model, messages, stats)
        stats["turns"] += 1
        u = resp.usage
        stats["input"] += u.prompt_tokens or 0
        stats["output"] += u.completion_tokens or 0
        ptd = getattr(u, "prompt_tokens_details", None)
        stats["cached"] += (getattr(ptd, "cached_tokens", 0) or 0) if ptd else 0
        ctd = getattr(u, "completion_tokens_details", None)
        stats["reasoning"] += (getattr(ctd, "reasoning_tokens", 0) or 0) if ctd else 0

        choice = resp.choices[0]
        stats["finish"] = choice.finish_reason
        # Keep the whole assistant message, including any reasoning field,
        # so the model sees its own earlier thinking on the next turn.
        messages.append(choice.message.model_dump(exclude_none=True))

        if not choice.message.tool_calls:
            break
        for tc in choice.message.tool_calls:
            try:
                args = json.loads(tc.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}
            messages.append({
                "role": "tool", "tool_call_id": tc.id,
                "content": run_tool(workdir, tc.function.name, args),
            })

    stats["seconds"] = round(time.time() - start, 1)
    shutil.copy(HERE / "hidden_tests.py", workdir / "hidden_tests.py")
    passed, out = pytest(workdir, ["test_cart.py", "hidden_tests.py"])
    stats["passed"] = passed
    stats["test_summary"] = out.strip().splitlines()[-1] if out.strip() else ""

    p_in, p_out, p_cache = PRICES[model]
    uncached = stats["input"] - stats["cached"]
    stats["cost"] = (uncached * p_in + stats["cached"] * p_cache
                     + stats["output"] * p_out) / 1_000_000
    shutil.rmtree(workdir, ignore_errors=True)
    return stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--models", nargs="*", default=list(PRICES))
    a = ap.parse_args()

    client = OpenAI(base_url=BASE_URL, api_key=os.environ["CHUTES_API_KEY"],
                    timeout=600)
    rows = []
    for model in a.models:
        for i in range(1, a.runs + 1):
            print(f"{model} run {i} ...", flush=True)
            s = one_run(client, model)
            s.update(model=model, run=i)
            rows.append(s)
            print(f"  {'PASS' if s['passed'] else 'FAIL'}  {s['test_summary']}  "
                  f"in={s['input']} cached={s['cached']} out={s['output']} "
                  f"turns={s['turns']} {s['seconds']}s ${s['cost']:.4f}")

    with open(HERE / "results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    print("\n| Model | Passed | Avg input | Avg cached | Avg output | Avg time | "
          "Retries | Cost per run | Cost per completed task |")
    print("| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for model in a.models:
        r = [x for x in rows if x["model"] == model]
        n, ok = len(r), sum(x["passed"] for x in r)
        total = sum(x["cost"] for x in r)
        avg = lambda k: sum(x[k] for x in r) / n
        per_pass = f"${total / ok:.4f}" if ok else "no pass"
        print(f"| {model} | {ok}/{n} | {avg('input'):,.0f} | {avg('cached'):,.0f} | "
              f"{avg('output'):,.0f} | {avg('seconds'):.1f} s | "
              f"{sum(x['retries'] for x in r)} | ${total / n:.4f} | {per_pass} |")


if __name__ == "__main__":
    main()

# The prompt

Every run started with this one user message. The model also got three tools: `read_file`, `write_file` and `run_tests` (defined in `run_test.py`).

```text
You are working in a small Python project with two files:
cart.py and test_cart.py. Some tests in test_cart.py fail.

Fix cart.py so that it follows every rule in its docstring and the
tests pass. Do not edit test_cart.py. Use the tools to read files,
write cart.py and run the tests. When you are done, reply with one
short sentence and no tool call.
```

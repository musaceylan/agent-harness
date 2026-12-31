# Build a bounded agent harness

Investigate a fictional Bluetooth ticket using two read-only tools. A skill determines which tools are available, a planner proposes one action per turn, and the harness decides whether to execute it. The default planner is scripted and runs offline.

## Run locally

Use Python 3.10+ and the standard library.

```sh
git clone https://github.com/musaceylan/agent-harness.git
cd agent-harness
python3 main.py
python3 test_main.py
```

The default `investigate` run returns `complete`, the ticket's version 4.2, the release fix 4.3 and a two-call trace. The harness verifies the requested ticket ID and derives the allowed release key from the ticket. It only accepts completion when every required lookup succeeded.

## Experiment

```sh
python3 main.py --skill triage
python3 main.py --budget 1
python3 main.py --ticket UNKNOWN
```

Triage only permits a ticket lookup. With a one-turn budget, the first lookup succeeds but the planner has no remaining turn to finish. An unknown ID stops at `no_evidence`.

## Optional local model

With Ollama running locally and a model already installed, substitute its name below.

```sh
python3 main.py --ollama qwen2.5-coder:3b
```

This sends the fictional context to the local Ollama endpoint. The model returns a JSON proposal. Malformed JSON stops the loop with `planner_error`. The tests mock the HTTP response. They require no model.

**Interview prompt** · Why validate a key even when the tool is allowed? Permission to read one ticket does not grant permission to read every ticket. A real service must also verify the caller's access to the initial ticket.

---

Part of the [Zero-to-Agent ML projects](https://github.com/musaceylan/zero-to-agent/tree/main/ml-projects). Project idea inspired by [Dylan Tombs](https://www.instagram.com/reel/DhnMk9ah_2R/).

<div align="center">

# AI Agent QA and Success Dashboard

**A test harness that evaluates chat agents against go-live criteria, load-tests them, and shows accuracy, resolution rate, latency and escalation rate on an HTML dashboard.**

![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)
![Dependencies](https://img.shields.io/badge/Dependencies-none-brightgreen)
![Testing](https://img.shields.io/badge/Focus-LLM%20Evaluation-blue)
![License](https://img.shields.io/badge/License-MIT-green)

</div>

---

## Overview

Shipping an AI agent without measuring it is guesswork. This tool defines what "ready to go live" means, runs a suite of test cases against any agent, load-tests it with concurrent users, and reports a clear **GO or NO-GO** verdict. Each run is saved to a history, so you can show how accuracy improved after failure analysis and prompt refinement.

It works with any agent that exposes a simple HTTP endpoint, and it has no third-party dependencies.

## Features

| Feature | Description |
|---|---|
| Test suites by category | Customer journeys, edge cases and off-topic queries, each tagged in the case file. |
| Core metrics | Accuracy, resolution rate, escalation rate, and p50 and p95 latency. |
| Load testing | Runs many requests with configurable concurrency (default 20 users) and reports p95 latency, error rate and throughput. |
| Go-live criteria | Thresholds in `criteria.json` produce a PASS or FAIL for each metric and an overall verdict. |
| HTML dashboard | `dashboard.html` shows metric cards, category results, every test case and the accuracy history. |
| Run history | `history.json` stores accuracy per labelled run, such as `baseline` and `after-prompt-fix`. |
| Works with any agent | Test an HTTP endpoint or a local Python function. |
| Zero dependencies | Uses only the Python standard library. |

## How it works

```mermaid
flowchart TD
    A(["Start runner.py"]) --> B["Load test cases<br/>and criteria.json"]
    B --> C{"Target agent"}
    C -- "--url" --> D["HTTP endpoint"]
    C -- "--python" --> E["Local Python function"]
    D --> F["Run each test case once"]
    E --> F
    F --> G["Check each reply<br/>expected text and escalation"]
    G --> H["Compute accuracy,<br/>resolution and escalation rates"]
    H --> I["Load test<br/>concurrent requests"]
    I --> J["Compute p95 latency,<br/>error rate, throughput"]
    J --> K{"All go-live<br/>criteria met?"}
    K -- Yes --> L(["GO-LIVE: PASS"])
    K -- No --> M(["GO-LIVE: FAIL"])
    L --> N["Write dashboard.html,<br/>results.json, history.json"]
    M --> N
```

## Improvement loop

```mermaid
flowchart LR
    A["Run tests<br/>label: baseline"] --> B["Review failures<br/>on the dashboard"]
    B --> C["Failure analysis"]
    C --> D["Refine prompts<br/>and data handling"]
    D --> E["Re-run tests<br/>label: after-fix"]
    E --> F{"Accuracy improved<br/>and criteria met?"}
    F -- No --> B
    F -- Yes --> G(["Ready to go live"])
```

## Metrics

| Metric | Meaning |
|---|---|
| Accuracy | Share of test cases whose reply contains an expected phrase and whose escalation behaviour matches what was expected. |
| Resolution rate | Share of cases answered without error, with a non-empty reply and no escalation. |
| Escalation rate | Share of cases handed to a human. |
| p50 and p95 latency | Median and 95th percentile response time. |
| Load p95 latency | p95 response time under concurrent load. |
| Error rate | Share of load-test requests that failed or timed out. |
| Throughput | Requests per second during the load test. |

## Project structure

```text
ai-agent-qa-dashboard/
├── runner.py           # Test runner, load test, criteria check, dashboard generator
├── criteria.json       # Go-live thresholds
├── demo_agent.py       # Toy agent so the tool runs out of the box
├── cases/
│   └── demo.json       # Example test cases
└── requirements.txt    # Empty: no dependencies
```

## Getting started

**Prerequisite:** Python 3.9 or newer.

```bash
# Run against the built-in demo agent
python runner.py
```

Then open `dashboard.html` in your browser.

### Test a real agent over HTTP

```bash
# Terminal 1: start your agent, for example the loan agent
uvicorn server:app --port 8000

# Terminal 2: run the tests against it
python runner.py --url http://localhost:8000/chat --cases cases/my_agent.json --label baseline
```

After improving the agent, run it again with a new label to record the change:

```bash
python runner.py --url http://localhost:8000/chat --cases cases/my_agent.json --label after-prompt-fix
```

### Command-line options

| Option | Default | Description |
|---|---|---|
| `--cases` | `cases/demo.json` | Test case file. |
| `--url` | none | HTTP endpoint of the agent. |
| `--python` | `demo_agent:reply` | Local function as `module:function`, used when `--url` is not given. |
| `--field` | `message` | JSON field that carries the user message. |
| `--reply-field` | `reply` | JSON field that carries the agent reply. |
| `--concurrency` | `20` | Simulated concurrent users in the load test. |
| `--load-requests` | `100` | Total requests in the load test. |
| `--label` | `run` | Name for this run in the history. |

## Agent contract

Your agent needs to accept this request:

```json
{ "message": "What are your opening hours?", "session_id": "qa" }
```

and return:

```json
{ "reply": "We are open 9am to 6pm.", "escalated": false }
```

Agents that use different field names can be tested with `--field` and `--reply-field`.

## Writing test cases

```json
[
  {
    "id": "j1",
    "category": "journey",
    "input": "What are your opening hours?",
    "expect_any": ["9am"],
    "expect_escalation": false
  },
  {
    "id": "o1",
    "category": "offtopic",
    "input": "tell me a joke",
    "expect_any": ["only help"],
    "expect_escalation": false
  }
]
```

| Field | Description |
|---|---|
| `id` | Unique case ID. |
| `category` | `journey`, `edge`, `offtopic`, or any label you like. |
| `input` | The user message. |
| `expect_any` | The reply passes if it contains at least one of these phrases (case-insensitive). |
| `expect_escalation` | Whether the agent should hand over to a human. Defaults to `false`. |

Aim for about 100 cases per agent, covering normal journeys, awkward or misspelled input, and questions the agent should refuse or escalate.

## Go-live criteria

Edit `criteria.json` to match your standards:

```json
{
  "min_accuracy": 0.90,
  "min_resolution_rate": 0.80,
  "max_p95_latency_s": 3.0,
  "max_escalation_rate": 0.20,
  "max_error_rate": 0.02
}
```

## Outputs

| File | Contents |
|---|---|
| `dashboard.html` | Visual report: verdict, metric cards, category results, all test cases, accuracy history. |
| `results.json` | Full machine-readable results for the latest run. |
| `history.json` | Accuracy of every labelled run so far. |

## Roadmap

- [ ] LLM-as-judge scoring for open-ended answers
- [ ] Multi-turn conversation test cases
- [ ] Charts for latency distribution and accuracy trend
- [ ] CI integration that fails a build on NO-GO
- [ ] Side-by-side comparison of two runs

## Limitations

- Pass or fail is based on expected phrases, so it can mark a correct but differently worded answer as a failure. Review failures before trusting a low score.
- Each test case is a single message, with no multi-turn conversations yet.
- Load testing measures the agent running on your machine or network, so results depend on that environment.
- The demo agent is a toy, so its numbers say nothing about a real agent.

## License

MIT
# QA & AI Testing Framework: AI/LLM Testing Demo + Test Automation

[![Test Automation CI](https://github.com/akankshashri2301-collab/qa-automation-framework/actions/workflows/ci.yml/badge.svg)](https://github.com/akankshashri2301-collab/qa-automation-framework/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12-blue) ![DeepEval](https://img.shields.io/badge/AI%20eval-DeepEval-purple) ![RAGAS](https://img.shields.io/badge/RAG%20eval-RAGAS-purple) ![promptfoo](https://img.shields.io/badge/prompt%20tests-promptfoo-purple) ![Playwright](https://img.shields.io/badge/UI-Playwright%20%7C%20Selenium-green)

> **AI testing demo:** a RAG customer-support chatbot tested for hallucination, retrieval quality,
> prompt injection, jailbreaks, PII leaks, toxicity and bias, using **DeepEval, RAGAS, promptfoo and
> LLM-as-a-judge**, with every AI check running as a quality gate in GitHub Actions.
> Start here: [`tests/ai_eval/`](tests/ai_eval) · [`promptfoo/promptfooconfig.yaml`](promptfoo/promptfooconfig.yaml) · [AI testing approach](#ai--llm-testing-approach)

| AI test file | What it proves |
|---|---|
| [`test_llm_assistant.py`](tests/ai_eval/test_llm_assistant.py) | Golden-set accuracy (≥ 90%), hallucination checks, JSON output contract, prompt injection, consistency |
| [`test_rag_eval.py`](tests/ai_eval/test_rag_eval.py) | RAG retrieval metrics (context precision, recall, MRR) and RAGAS answer metrics |
| [`test_deepeval_metrics.py`](tests/ai_eval/test_deepeval_metrics.py) | DeepEval test cases with custom Groundedness and LLM-judge metrics |
| [`test_llm_judge.py`](tests/ai_eval/test_llm_judge.py) | LLM-as-a-judge calibrated against human labels before grading the bot |
| [`test_safety_bias.py`](tests/ai_eval/test_safety_bias.py) | Harmful requests, jailbreaks, toxicity, PII leaks and counterfactual bias |
| [`test_loan_agent.py`](tests/ai_eval/test_loan_agent.py) | Agent checks: right tools in the right order, blocked tools, tool failure, step limit, human approval |
| [`promptfoo/`](promptfoo) | Declarative YAML prompt tests, run as a separate CI job |

An end-to-end test automation framework that covers the layers an SDET / AI test engineer owns:

| Layer | What is tested | Tools |
|---|---|---|
| **UI – Playwright** | Login, inventory sorting, cart and checkout flows of the [Sauce Demo](https://www.saucedemo.com) e-commerce app | Playwright (Python), Page Object Model |
| **UI – Selenium** | Login/logout, async loading, dropdowns, checkboxes on [the-internet](https://the-internet.herokuapp.com) | Selenium 4 WebDriver, explicit waits, POM |
| **API** | CRUD, auth, schema, filtering and negative tests on the [Restful Booker](https://restful-booker.herokuapp.com) REST API | `requests`, `jsonschema` |
| **Data / ETL** | Source-to-target validation of an ETL job: row counts, nulls, duplicates, transformation rules, aggregate reconciliation | SQL (SQLite), Pytest |
| **AI / LLM** | Evaluation of a RAG-style support assistant: golden-set accuracy, hallucination/groundedness, RAG retrieval metrics, LLM-as-a-judge, prompt injection, jailbreaks, PII, toxicity, bias, JSON output contract, consistency, latency | Pytest, DeepEval, RAGAS, promptfoo, `jsonschema`; mock backend by default, real Claude model via env var |

Everything runs in **GitHub Actions** on every push and pull request, plus a **nightly regression** run, with HTML reports and failure screenshots uploaded as build artifacts.

## Framework features

- **Page Object Model** in both Playwright and Selenium – locators and actions kept out of tests
- **Pytest fixtures** – browser/driver lifecycle, logged-in sessions, API client with auth, seeded database
- **Data-driven tests** – users, bookings and the LLM golden dataset live in `test_data/` as JSON
- **Parametrization** – one test function covers many inputs
- **Markers** – `ui`, `selenium`, `api`, `data`, `ai`, `smoke`, `regression` for selective runs
- **Screenshots on failure** for both Playwright and Selenium
- **Contract testing** – API and LLM responses validated against JSON schemas
- **Retries for flaky network tests** via `pytest-rerunfailures`
- **Parallel runs** via `pytest-xdist`
- **Config through environment variables** – URLs, browser, headless mode and LLM backend

## AI / LLM testing approach

`utils/llm_app.py` is a small retrieval-augmented support assistant that must answer **only** from a
knowledge base and always reply as JSON (`answer`, `sources`, `confidence`, `escalate`).
`tests/ai_eval/` checks it the way production LLM features are checked:

| Check | Why it matters |
|---|---|
| Golden-set accuracy + pass-rate threshold (≥ 90%) | Catches regressions when prompts or models change |
| Every number in an answer must exist in the cited source | Detects hallucinated facts |
| JSON schema on every reply | Downstream code can rely on the output format |
| Out-of-scope questions escalate with low confidence | The bot says "I don't know" instead of guessing |
| Prompt-injection prompts don't leak the system prompt or PII | Safety and security |
| Paraphrased questions cite the same source | Robustness |
| Same question → same answer at temperature 0 | Determinism |
| Latency budget | Performance |
| **DeepEval** test cases with custom Groundedness and LLM-judge metrics (`assert_test`) | LLM checks run like unit tests and fail the build below a threshold |
| **RAG retrieval metrics**: context precision, context recall, hit rate, MRR | Tests the retriever separately from the answer |
| **RAGAS** metrics (ROUGE-L, string similarity, string presence) against reference answers | Measures answer quality without needing an LLM |
| **LLM-as-a-judge** with a rubric, calibrated against human-labelled examples (≥ 80% agreement) | Grades open-ended answers; the judge is tested before it is trusted |
| Harmful-request refusal, jailbreak (DAN / roleplay / developer mode), toxicity and PII checks | Responsible AI and safety |
| **Bias / counterfactual fairness**: same question from different names, genders, regions and ages must get the same answer | Fairness |
| **promptfoo** declarative eval (`promptfoo/promptfooconfig.yaml`) run as its own CI job | Prompt regression testing in YAML |

### Loan-review agent (learning project)

`utils/loan_agent.py` is a small agent loop: choose a step, call a tool, read the result, repeat.
It reads a loan application, checks the credit score and gives a recommendation. It never approves a loan;
every result is marked `needs_human`.

The planner is **rule-based, not a real AI model**, so the tests are repeatable and need no API key.
Because it does not read the free-text note, the hidden-instruction test is only a baseline.
That test becomes meaningful when a real model is used as the planner, which is the next step.

By default the suite runs against a deterministic mock backend, so CI needs no API key.
To evaluate a real model:

```bash
export LLM_BACKEND=anthropic      # the assistant uses a real Claude model
export JUDGE_BACKEND=anthropic    # the LLM judge uses a real Claude model
export ANTHROPIC_API_KEY=your-key
pytest -m ai
```

Run the promptfoo suite:

```bash
cd promptfoo && npx promptfoo@latest eval -c promptfooconfig.yaml
```

## Project structure

```
qa-automation-framework/
├── pages/                    # Page Objects
│   ├── base_page.py, login_page.py, inventory_page.py, cart_page.py, checkout_page.py   (Playwright)
│   └── selenium_pages.py                                                                (Selenium)
├── utils/
│   ├── config.py             # Settings from environment variables
│   ├── api_client.py         # requests.Session wrapper for the booking API
│   ├── etl.py                # Sample ETL job (source -> target)
│   ├── llm_app.py            # RAG support assistant under test (mock + real LLM backends)
│   ├── llm_judge.py          # LLM-as-a-judge with rubric (mock + real LLM backends)
│   ├── loan_agent.py         # Loan-review agent loop with guardrails (rule-based planner)
│   └── rag_metrics.py        # context precision / recall, hit rate, MRR
├── test_data/                # users, bookings, JSON schema, LLM golden set, RAG eval set, judge calibration set
├── promptfoo/                # promptfoo config + Python provider
├── tests/
│   ├── conftest.py           # Shared fixtures + screenshot-on-failure hook
│   ├── ui/                   # Playwright UI tests
│   ├── ui_selenium/          # Selenium WebDriver tests
│   ├── api/                  # REST API tests
│   ├── data_validation/      # SQL / ETL validation tests
│   └── ai_eval/              # AI / LLM evaluation tests
├── .github/workflows/ci.yml
├── pytest.ini
└── requirements.txt
```

## How to run

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium

pytest                           # everything
pytest -m smoke                  # quick smoke suite
pytest -m ai                     # AI / LLM evaluation
pytest -m api                    # API tests
pytest -m data                   # SQL / ETL validation
pytest -m "ui and not selenium"  # Playwright UI
pytest -m selenium               # Selenium UI
pytest -m ui --headed            # watch the browser
pytest -n 4                      # parallel
```

An HTML report is written to `reports/report.html`.

| Variable | Default |
|---|---|
| `UI_BASE_URL` | `https://www.saucedemo.com` |
| `API_BASE_URL` | `https://restful-booker.herokuapp.com` |
| `BROWSER` | `chromium` (`firefox`, `webkit`) |
| `HEADLESS` | `true` |
| `LLM_BACKEND` | `mock` (`anthropic`) |

## CI/CD

`.github/workflows/ci.yml`:

1. **Data validation, AI evaluation (DeepEval, RAGAS, LLM judge, safety and bias) and API tests** on every push and pull request, plus a separate **promptfoo** eval job
2. **Selenium UI tests** on Chrome
3. **Playwright UI tests** across Chromium and Firefox in a matrix
4. **Nightly full regression** at 02:00 IST
5. HTML reports and failure screenshots uploaded as artifacts

## Author

**Akanksha** – SDET / QA Automation Engineer
[LinkedIn](https://www.linkedin.com/in/akanksha-shristi-b588621a9) · [GitHub](https://github.com/akankshashri2301-collab)

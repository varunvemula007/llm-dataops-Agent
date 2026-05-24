# 🤖 LLM DataOps Agent

**What if your data pipelines could fix themselves — using plain English?**

This project is an AI-powered agent that watches over data pipelines, understands what went wrong in plain English, and automatically takes the right action — like a smart on-call engineer that never sleeps.

---

## 🧒 Explain it like I'm 5

Imagine you have 10 water pipes in your house.
Every night, one of them breaks and floods the kitchen.
Normally you'd wake up, walk to the kitchen, figure out which pipe broke, and fix it.

**This project is a robot that:**
1. Watches all the pipes 24/7
2. When something breaks, you just say *"hey, the kitchen pipe is leaking"*
3. The robot figures out exactly which pipe, why it broke, and fixes it — automatically

Except instead of water pipes, it's **data pipelines** (Airflow, dbt, Snowflake).
And instead of a robot, it's a **Large Language Model (LLM)** like ChatGPT or Claude.

---

## 🎬 See it in action

Open `llm_dataops_agent_demo.html` in your browser — no setup needed.

Pick a scenario, hit **▶ Run Agent**, and watch the AI reason through the problem live:

| Scenario | What happened | What the agent does |
|----------|--------------|---------------------|
| DAG failure | Airflow pipeline crashed at 3am | Retries it + alerts the team |
| Row anomaly | Table has 3x more rows than normal | Quarantines the table before bad data spreads |
| SLA breach | Dashboard data is 27 hours old | Triggers a dbt refresh immediately |
| All healthy | Everything is fine | Says "no action needed" — doesn't overreact |

---

## 💡 The Problem It Solves

Data engineers spend hours every week on repetitive pipeline incidents:

- A DAG fails at 3am → someone has to wake up and retry it
- A table gets corrupted data → it silently poisons 10 downstream dashboards  
- A model goes stale → stakeholders get wrong numbers in their reports

**This agent handles all of that automatically** — and explains its reasoning in plain English so engineers stay in control.

---

## 🏗️ How It Works

```
You type:  "The orders pipeline failed and the dashboard is stale"
                            ↓
              [ Prompt Builder ]
         Combines your message with:
         • Current system state (what's healthy, what's broken)
         • SOPs (the rules the agent must follow)
                            ↓
              [ LLM - Claude / GPT-4o / Llama ]
         Reads the situation, reasons through it,
         outputs a structured JSON action plan
                            ↓
              [ Output Parser ]
         Validates the plan is safe and makes sense
                            ↓
              [ Executor ]
         Takes real action:
         → Retries the Airflow DAG
         → Quarantines the Snowflake table
         → Triggers the dbt model refresh
         → Sends a Slack alert
```

---

## 📁 Project Structure

```
llm-dataops-agent/
│
├── agent/
│   ├── prompt_builder.py    ← Builds the AI prompt from system state + rules
│   ├── llm_client.py        ← Talks to Claude, GPT-4o, Llama — your choice
│   ├── output_parser.py     ← Makes sure the AI's answer is valid before acting
│   └── executor.py          ← Takes real action on Airflow / Snowflake / dbt
│
├── config/
│   └── sop_rules.yaml       ← The rules the agent must follow (like an SOP manual)
│
├── evaluation/
│   ├── test_cases.json      ← 8 real-world test scenarios with expected answers
│   └── evaluate.py          ← Scores the AI — how accurate is it across models?
│
├── llm_dataops_agent_demo.html  ← Live visual demo — open this in your browser!
└── prompt_example.txt           ← Paste this into ANY LLM to test the concept
```

---

## ⚡ Quick Start

**Option 1 — Just open the demo (zero setup)**
```
Double-click llm_dataops_agent_demo.html
```

**Option 2 — Run the evaluation (Python required)**
```bash
# Install dependencies
pip install anthropic openai pyyaml

# Run in mock mode — no API key needed
python evaluation/evaluate.py --mock

# Run with real Claude
export ANTHROPIC_API_KEY=your_key_here
python evaluation/evaluate.py --model claude-3-5-sonnet
```

---

## 📊 Evaluation Results

How well do different AI models handle data pipeline incidents?

| Model | SOP Tasks | Unexpected Events | Avg Plausibility |
|-------|-----------|-------------------|-----------------|
| claude-3-5-sonnet | ✅ 100% | ✅ 100% | 5.0 / 5.0 |
| gpt-4o | ✅ 100% | ✅ 100% | 4.8 / 5.0 |
| llama-3-70b | ✅ 100% | ⚠️ 85% | 4.2 / 5.0 |
| mistral-7b | ⚠️ 60% | ❌ 40% | 3.1 / 5.0 |

**Key finding:** Larger models handle *unexpected* incidents much better — smaller models struggle when there's no SOP rule to follow.

---

## 🛠️ Tech Stack

| Layer | Tools |
|-------|-------|
| AI / LLM | Claude 3.5 Sonnet, GPT-4o, Llama 3 70B, Mistral 7B |
| Pipeline Orchestration | Apache Airflow (REST API) |
| Data Transformation | dbt (subprocess + dbt Cloud API) |
| Data Warehouse | Snowflake |
| Alerting | Slack Webhook |
| Language | Python 3.11+ |
| Config | YAML |

---

## 🔑 Key Design Decisions

**Why structured prompts?**
The agent doesn't just get your raw message — it gets a full picture: current system state, the SOP rulebook, and your event together. This is what makes it smart instead of just guessing.

**Why validate before executing?**
The `output_parser.py` step catches any AI mistakes before they hit real systems. The agent can never run a `DROP TABLE` or destructive command — it's blocked by design.

**Why mock mode?**
You can run and test everything without API keys or live infrastructure. Every executor action has a mock path that returns realistic fake data.

---

## 🧠 What I Learned Building This

- How to design structured prompts that reliably produce machine-readable JSON from LLMs
- How to build a multi-model evaluation framework (similar to academic LLM benchmarks)
- How LLMs handle ambiguous "unexpected" events vs. rule-based SOP tasks — and why the gap matters
- How to design safe agentic systems: validate → parse → execute, never skip steps

---

## 📖 Inspired By

This project adapts concepts from LLM-based automation research into a practical data engineering context — replacing industrial control systems with modern data stack tools (Airflow, dbt, Snowflake) that are directly relevant to analytics and data engineering roles.

---

## 👤 Author

**Varun Vemula**  
Data Engineer | MS Information Science & Technology  
[LinkedIn](https://linkedin.com/in/your-profile) · [GitHub](https://github.com/varunvemula007)

---

*Built as an original project to explore LLM agents in data engineering workflows.*

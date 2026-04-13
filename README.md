# AgentDB

An agent-native database runtime. One endpoint, zero backend code. The LLM reads your Postgres schema and executes multi-step business operations from natural language goals.

Instead of building dozens of REST endpoints, controllers, and service layers — connect your database and let the agent figure out the rest.

## The Idea

Traditional backends are built around human UI flows: one endpoint per action, orchestration glue everywhere. AgentDB replaces that orchestration layer with an LLM that reads your SQL schema and dynamically plans + executes operations.

**What this means in practice:**

A single request like:

> "Create a campaign called Summer Blowout with $2k budget, two ad sets targeting different demographics, and write ad copy for each"

Results in the agent:
1. Creating the campaign
2. Creating two ad sets with structured JSONB targeting (parallelized)
3. Creating two ads with generated headlines and body copy (parallelized)
4. Returning a full audit trail of everything it did

No routes. No controllers. No services. The agent reads the schema, understands the table relationships and constraints, and orchestrates the right operations.

## POC Results

We tested across three completely different business domains with the **same codebase** — zero domain-specific backend code:

| Domain | Goal | What the agent did |
|--------|------|--------------------|
| **Marketing** | "Launch a campaign for yoga mats targeting women in Texas" | Created campaign, ad set with targeting, linked everything via foreign keys |
| **Ecommerce** | "Order for Bob: 1 Water Bottle + 3 Totes" | Looked up customer + products, calculated correct total ($74.96), created order + 2 line items, updated inventory on both products |
| **CRM** | "Evan Park had a great demo, create a $75k deal, log a meeting note" | Updated contact stage, created deal directly at proposal stage (skipping unnecessary state transitions), logged activity with deal linked |

Key observations:
- The agent **parallelizes independent operations** (creating two ad sets in the same step, updating two product inventories simultaneously)
- The agent **optimizes its own execution** — creating a deal directly at "proposal" stage instead of creating at "discovery" then updating (a human-written backend would have separate endpoints for each)
- The agent **does math correctly** — 1 x $29.99 + 3 x $14.99 = $74.96

## Project Structure

```
idea/
├── README.md
├── plan.md
├── supabase/
│   ├── config.toml
│   └── migrations/
│       └── 20260316185945_base_migration.sql   # Schema + seed data
└── agent-backend/
    ├── pyproject.toml
    ├── .env.example
    ├── app/
    │   ├── main.py              # FastAPI: POST /execute_goal, GET /runs/{id}, GET /health
    │   ├── config.py            # Environment config via pydantic-settings
    │   ├── agent/
    │   │   ├── loop.py          # ReAct agent loop (core engine)
    │   │   ├── prompt.py        # System prompt builder (injects schema)
    │   │   └── tools.py         # Tool definitions for the LLM
    │   ├── guardrails/
    │   │   └── engine.py        # Business isolation guardrails
    │   ├── db/
    │   │   ├── client.py        # Supabase client
    │   │   └── executor.py      # Translates tool calls to DB operations
    │   └── models/
    │       ├── requests.py      # Request models (goal, auth context)
    │       └── responses.py     # Response models (execution result, audit entries)
    └── tests/
```

## Prerequisites

- Python 3.11+
- [Supabase CLI](https://supabase.com/docs/guides/cli/getting-started)
- An OpenAI API key (GPT-4o)
- Docker (required by Supabase CLI)

## Setup

### 1. Start Supabase locally

From the project root:

```bash
supabase start
```

This starts a local Supabase instance and automatically runs the migration file which creates all tables and seed data. You'll see output with your local URLs and keys.

You can verify the schema in Supabase Studio at http://127.0.0.1:54323

### 2. Set up the backend

```bash
cd agent-backend

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -e .
```

### 3. Configure environment

Copy the example env file and add your keys:

```bash
cp .env.example .env
```

Edit `.env`:

```
SUPABASE_URL=http://127.0.0.1:54321
SUPABASE_KEY=<your-publishable-key-from-supabase-start-output>
OPENAI_API_KEY=sk-your-openai-key
OPENAI_MODEL=gpt-4o
MAX_AGENT_ITERATIONS=15
```

### 4. Start the server

```bash
uvicorn app.main:app --reload
```

Server runs at http://localhost:8000. Verify with:

```bash
curl http://localhost:8000/health
```

## Usage

### Marketing — Create a full campaign stack

```bash
curl -s -X POST http://localhost:8000/execute_goal \
  -H "Content-Type: application/json" \
  -d '{
    "goal": "Create a campaign called Summer Blowout with budget 2000. Add two ad sets: one targeting men 18-35 in California interested in surfing, another targeting women 25-40 in New York interested in fashion. Create one ad per ad set with relevant headlines and body copy.",
    "auth": {
      "user_id": "user-001",
      "role": "manager",
      "business_id": "b0000000-0000-0000-0000-000000000001",
      "business_type": "marketing"
    }
  }' | python3 -m json.tool
```

### Ecommerce — Multi-product order with inventory

```bash
curl -s -X POST http://localhost:8000/execute_goal \
  -H "Content-Type: application/json" \
  -d '{
    "goal": "Bob Smith wants to buy 1 Bamboo Water Bottle and 3 Organic Cotton Totes. Create the order with the correct total, and update the inventory for both products.",
    "auth": {
      "user_id": "user-001",
      "role": "manager",
      "business_id": "b0000000-0000-0000-0000-000000000002",
      "business_type": "ecommerce"
    }
  }' | python3 -m json.tool
```

### CRM — Pipeline progression with activity logging

```bash
curl -s -X POST http://localhost:8000/execute_goal \
  -H "Content-Type: application/json" \
  -d '{
    "goal": "Evan Park just had a great demo. Move his stage to opportunity, create a 75k deal called Platform Migration, advance the deal to proposal stage, and log a meeting note saying he wants to start in Q3.",
    "auth": {
      "user_id": "user-001",
      "role": "manager",
      "business_id": "b0000000-0000-0000-0000-000000000003",
      "business_type": "crm"
    }
  }' | python3 -m json.tool
```

### Dry-run mode

Add `"dry_run": true` to any request. The agent plans and validates the full workflow but doesn't write to the database. Reads still execute (the agent needs data to reason). Full audit trail is still produced.

```bash
curl -s -X POST http://localhost:8000/execute_goal \
  -H "Content-Type: application/json" \
  -d '{
    "goal": "Create an order for Alice Johnson: 2 Bamboo Water Bottles",
    "dry_run": true,
    "auth": {
      "user_id": "user-001",
      "role": "manager",
      "business_id": "b0000000-0000-0000-0000-000000000002",
      "business_type": "ecommerce"
    }
  }' | python3 -m json.tool
```

### View a previous run

```bash
curl -s http://localhost:8000/runs/<run_id> | python3 -m json.tool
```

## How It Works

1. A goal + auth context hits `POST /execute_goal`
2. The system prompt is built with the full SQL schema so the LLM understands every table, column, relationship, and constraint
3. GPT-4o enters a ReAct loop — reason about what to do, call a tool (`db_read`, `db_write`, `db_update`), observe the result, repeat
4. Guardrails enforce business isolation (you can only touch data belonging to your business)
5. Every step is logged to `audit_logs` with the thought process, action taken, and result
6. The agent completes when the goal is achieved or max iterations (15) are reached

## Stopping Supabase

```bash
supabase stop
```

To reset all data back to the seed state:

```bash
supabase db reset
```

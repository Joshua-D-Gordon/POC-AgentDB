# Agent-Native Backend Runtime POC Plan

## Vision

Build a proof of concept for an **agent-native backend runtime** where a single authorized request can dynamically plan and execute multi-step business operations over structured data, without relying on a large tree of frontend-shaped endpoints.

Instead of this:

- `POST /create_campaign`
- `POST /create_ad_set`
- `POST /create_ad`
- `POST /publish`

we want this:

- `POST /execute_goal`
- body contains a goal, auth context, and constraints
- runtime plans steps
- runtime validates plan
- runtime executes safe primitives
- database state updates
- audit trail is returned

This POC is **not** trying to replace all backend logic. It is trying to prove a new split:

- **hardcoded**: invariants, permissions, primitives, transactions, audit
- **dynamic**: workflow orchestration, query planning, data transformation, exception handling

---

## Core Thesis

Traditional backends are built around human UI flows.

A lot of backend code today is:

- route
- controller
- service
- repository
- small bits of business logic
- lots of orchestration glue

For agent-native systems, much of that orchestration glue should be generated at runtime by an LLM, **within strict guardrails**.

The POC should prove:

1. an agent can receive a goal
2. the system can generate a valid action plan
3. the plan can be validated against permissions and invariants
4. the system can execute safe primitives
5. the database is updated correctly
6. a full audit trail is produced

---

## Success Criteria

The POC is successful if it demonstrates all of the following:

### Functional success
- A single request can trigger a multi-step business workflow
- The workflow is planned dynamically by the LLM
- The workflow executes through safe primitives, not raw arbitrary mutations
- The result is correct and reproducible

### Safety success
- The system enforces permissions
- The system blocks unsafe or out-of-scope actions
- The system logs everything it planned and executed
- The system supports dry-run mode

### Demo success
A user can send a goal such as:

> Launch a campaign for product X with budget 500 targeting yoga moms in Texas

And the system will:
- create a campaign draft
- create an ad set
- create an ad
- publish it
- return the created entities and the execution log

---

## Non-Goals for the POC

Do **not** try to solve these yet:

- fully generic raw SQL generation
- production-grade multi-tenant security
- distributed transactions across many external systems
- full MCP support
- generalized self-healing runtime
- replacing all existing application code
- autonomous high-risk actions without approval

The first version should be **small, safe, and impressive**.

---

## Recommended MVP Scope

Use a narrow domain to make the demo clear.

### Chosen domain
**Ad campaign management**

Why this is good:
- naturally multi-step
- easy to understand
- clearly shows old-world vs new-world difference
- enough structure to be realistic
- can be simulated entirely in Postgres for the POC

### Entity model
Start with these tables:

- `products`
- `campaigns`
- `ad_sets`
- `ads`
- `audit_logs`

Optional:
- `users`
- `accounts`
- `permissions`
- `execution_runs`

---

## High-Level Architecture

```text
Client / Agent
    ↓
POST /execute_goal
    ↓
Request Validation
    ↓
Auth + Policy Loading
    ↓
Planner (LLM)
    ↓
Plan Validation
    ↓
Execution Engine
    ↓
Safe Domain Primitives
    ↓
Supabase / Postgres
    ↓
Audit Log + Response
# ENGINEERING ROADMAP

## Phase 0

Foundation

Goal:

Project bootstrapped and runnable.

Deliverables:

* Python project
* Configuration system
* SQLAlchemy
* Alembic
* Repository layer
* Logging
* Settings

Exit Criteria:

Application starts successfully.

---

## Phase 1

Database Layer

Deliverables:

* users
* sessions
* targets
* watches
* jobs
* payments
* subscriptions
* entitlements

Exit Criteria:

All repositories implemented.

---

## Phase 2

Telegram Infrastructure

Deliverables:

* Telegram Bot
* Userbot Client
* Session Management
* Session Encryption

Exit Criteria:

Login / Logout works.

---

## Phase 3

Resolver Engine

Deliverables:

* Username Resolver
* Link Resolver
* Contact Resolver
* User Share Resolver

Exit Criteria:

All supported inputs resolve to telegram_user_id.

---

## Phase 4

Story Provider v1

Deliverables:

* resolve()
* fetch()
* download()

Exit Criteria:

Story download works end-to-end.

---

## Phase 5

Queue System

Deliverables:

* Job Manager
* Queue Workers
* Retry System

Exit Criteria:

Downloads execute asynchronously.

---

## Phase 6

Session Scheduler

Deliverables:

* Session Registry
* Health Scoring
* Capability Pools
* Risk Pools

Exit Criteria:

Scheduler selects optimal session.

---

## Phase 7

Entitlement Engine

Deliverables:

* Plans
* Limits
* Consumption
* Enforcement

Exit Criteria:

Premium and Free limits enforced.

---

## Phase 8

Billing Engine

Deliverables:

* Telegram Stars
* P2P Payments
* Manual Approval

Exit Criteria:

Premium activation works.

---

## Phase 9

Watch Engine

Deliverables:

* Target Registry
* Polling
* Notification Delivery

Exit Criteria:

New stories trigger notifications.

---

## Phase 10

Admin Platform

Deliverables:

* Telegram Admin Bot
* Web Admin Panel

Exit Criteria:

All operational actions available.

---

## Phase 11

Observability

Deliverables:

* Metrics
* Health Checks
* Structured Logs

Exit Criteria:

System operable in production.

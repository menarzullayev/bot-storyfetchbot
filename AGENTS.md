# AGENTS.md

Rules for coding agents and reviewers in this repository.

## Architecture

- Keep the L3 layers: `modules/<feature>/domain` imports nothing from `application`,
  `infrastructure` or `presentation` (import-linter enforces it).
- Bot handlers live in `presentation/bot`; wiring lives in `runtime`; shared infrastructure in `shared`.
- Persisted entities read from the DB have ids: use `require_id()` instead of `type: ignore`.

## Before a PR

Run the checks in README.md. CI must be green; do not merge a PR without it.

## Rules

- Never commit `.env`, session strings, tokens, DSNs or ping keys. Add names to `.env.example` only.
- Any remaining lint or typing exception needs a comment `shortcut: <the limit>, <when to upgrade>`.
- Characterization tests come first in a refactor and must pass on the old code.
- Fluent: add a message id to uz, ru and en in the same change.
- Conventional Commits. No AI attribution in commits or PRs.

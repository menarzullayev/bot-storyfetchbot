# Security policy

## Reporting a vulnerability

Do not open a public issue. Report privately to the repository owner (menarzullayev) through a
GitHub private security advisory, or by direct message. Include the affected version or commit,
steps to reproduce, and the impact. You will get an acknowledgement; fixes are released on `main`
through a pull request with green CI.

## Secrets

Bot tokens, Telegram API hash, encryption keys, session strings, Sentry DSN and the Healthchecks ping
key are never committed. Real values live in `.env` (gitignored) or in sops-encrypted files
(`.sops.yaml`). Only names are listed in `.env.example`.

## Scope

Session strings, user identifiers and message content must not appear in logs, metrics, Sentry
events or the repository. Sentry events are scrubbed before sending (`shared/monitoring/sentry.py`).

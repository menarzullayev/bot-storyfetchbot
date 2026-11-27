# StoryFetch Architecture Decision Record (ADR)

> Ushbu hujjat StoryFetch platformasi uchun qabul qilingan barcha asosiy arxitektura va mahsulot qarorlarini qayd etadi.

---

# ADR-001

## Savol

StoryFetch aslida nima?

## Variantlar

### A

Story Downloader

### B

Downloader + Watch

### C

Story Operating System

### D

Telegram Media Extraction Platform

## Tanlangan javob

### D — Telegram Media Extraction Platform

## Sabab

Mahsulot faqat story downloader bo'lib qolmasligi kerak.

Kelajakda:

* Stories
* Profile Photos
* Channel Media
* Boshqa media providerlar

qo'shilishi mumkin.

---

# ADR-002

## Savol

Platforma qanday quriladi?

## Variantlar

### A

Single Product

### B

Specialized Bots

### C

Platform First

## Tanlangan javob

### C — Platform First

## Sabab

Bitta bot.

Modulli backend.

Kelajakdagi providerlar va xizmatlar uchun mos.

---

# ADR-003

## Savol

Media access modeli qanday bo'ladi?

## Variantlar

### A

Shared Pool

### B

User Sessions

### C

Hybrid

## Tanlangan javob

### C — Hybrid

## Sabab

Free foydalanuvchilar:

* o'z sessionlari

Premium foydalanuvchilar:

* shared session pool

---

# ADR-004

## Savol

Media Engine qanday quriladi?

## Variantlar

### A

Stories Only

### B

Stories + Profile Photos

### C

Stories + Public Media

### D

Plugin-Based Engine

## Tanlangan javob

### D — Plugin-Based Engine

## Sabab

Providerlar mustaqil rivojlanadi.

V1:

* StoryProvider

---

# ADR-005

## Savol

Sessionlar qayerda saqlanadi?

## Variantlar

### A

Database

### B

Redis

### C

Session Service

### D

Mixed

## Tanlangan javob

### D — Mixed

## Sabab

Production-scale arxitektura.

Storage qatlamlari ajratiladi.

---

# ADR-006

## Savol

Biznes modeli qanday bo'ladi?

## Variantlar

### A

Credits

### B

Subscriptions

### C

Features

### D

Hybrid SaaS

## Tanlangan javob

### D — Hybrid SaaS

## Sabab

Bir vaqtning o'zida:

* Subscription
* Credits
* Entitlements

ishlatiladi.

---

# ADR-007

## Savol

Processing modeli qanday bo'ladi?

## Variantlar

### A

Sync

### B

Queue + Workers

### C

Multi Queue

### D

Event Driven

## Tanlangan javob

### C — Multi Queue

## Sabab

Premium, Watch va Admin workloadlarini ajratish.

---

# ADR-008

## Savol

Resolver qanday ishlaydi?

## Variantlar

### A

Username Only

### B

Story Link Only

### C

Username + Link

### D

Universal Resolver

## Tanlangan javob

### D — Universal Resolver

## Sabab

Qo'llab-quvvatlanadigan inputlar:

* username
* profile link
* story link
* forwarded story
* contact
* user share
* telegram user id

---

# ADR-009

## Savol

Canonical identity nima bo'ladi?

## Variantlar

### A

Username

### B

Profile Link

### C

Telegram User ID

## Tanlangan javob

### C — Telegram User ID

## Sabab

Username o'zgarishi mumkin.

Telegram User ID o'zgarmaydi.

---

# ADR-010

## Savol

Watch Engine qanday ishlaydi?

## Variantlar

### A

Polling

### B

Smart Polling

### C

Event Optimized Polling

## Tanlangan javob

### C — Event Optimized Polling

## Sabab

Watchers → Targets → Polling modeli.

Keraksiz pollinglar kamayadi.

---

# ADR-011

## Savol

Userbot Engine qanday ishlaydi?

## Variantlar

### A

Dedicated Worker

### B

Worker Pool

### C

Session Scheduler

## Tanlangan javob

### C — Session Scheduler

## Sabab

Sessionlar markazlashgan tarzda boshqariladi.

---

# ADR-012

## Savol

Session tanlash qanday bo'ladi?

## Variantlar

### A

Round Robin

### B

Health Based

### C

Multi-Factor Scoring

### D

Adaptive

## Tanlangan javob

### C — Multi-Factor Scoring

## Sabab

Session sifati baholanadi.

Hisobga olinadi:

* health
* success rate
* flood wait
* errors
* trust

---

# ADR-013

## Savol

Shared Pool qanday tashkil qilinadi?

## Variantlar

### A

Flat Pool

### B

Role Based

### C

Capability Based

### D

Capability + Risk

## Tanlangan javob

### D — Capability + Risk Pools

## Sabab

Risk va imkoniyatlar bo'yicha segmentatsiya.

Risk tiers:

* trusted
* normal
* quarantine

---

# ADR-014

## Savol

Limitlar qayerda boshqariladi?

## Variantlar

### A

Telegram User

### B

Account Identity

### C

Entitlement Engine

## Tanlangan javob

### C — Entitlement Engine

## Sabab

Barcha limitlar markazlashtiriladi.

Kod ichida premium/free logikasi bo'lmaydi.

---

# ADR-015

## Savol

Media storage siyosati qanday?

## Variantlar

### A

No Storage

### B

24h Cache

### C

72h Cache

### D

7 Day Cache

## Tanlangan javob

### B — 24h Temporary Cache

## Sabab

Ba'zi media turlarini qayta upload qilish kerak.

Permanent storage taqiqlanadi.

---

# ADR-016

## Savol

Providerlar versionlanadimi?

## Variantlar

### A

No

### B

Versioned Providers

## Tanlangan javob

### B — Versioned Providers

## Sabab

Telegram API o'zgarishlariga moslashish.

---

# ADR-017

## Savol

Persistence Layer qanday bo'ladi?

## Variantlar

### A

Direct ORM

### B

Repository Pattern

## Tanlangan javob

### B — Repository Pattern

## Sabab

SQLite → PostgreSQL migratsiyasini osonlashtiradi.

---

# ADR-018

## Savol

Billing Engine qanday bo'ladi?

## Variantlar

### A

Single Provider

### B

Provider Based

## Tanlangan javob

### B — Provider Based

## Sabab

Qo'llab-quvvatlanadigan providerlar:

* Telegram Stars
* P2P
* Click
* Payme
* TON

---

# ADR-019

## Savol

Admin Platform qanday bo'ladi?

## Variantlar

### A

Telegram Only

### B

Web Only

### C

Hybrid

## Tanlangan javob

### C — Hybrid

## Sabab

Telegram:

* alerts
* approvals

Web:

* management
* analytics
* operations

---

# ADR-020

## Savol

Development Stack qanday bo'ladi?

## Variantlar

### A

Production Stack Immediately

### B

Lightweight Local Development

## Tanlangan javob

### B — Lightweight Local Development

## Sabab

Development:

* SQLite
* Filesystem
* Python
* systemd

Productionda:

* PostgreSQL
* Redis
* MinIO (future)

qo'shiladi.

---

# ADR-021

## Savol

Mocklar ishlatiladimi?

## Variantlar

### A

Ha

### B

Yo'q

## Tanlangan javob

### B — Yo'q

## Sabab

Loyiha real integratsiyalar bilan quriladi.

Qoidalar:

* No Mocks
* No Placeholders
* No Fake Providers
* No Hardcoded Data
* No Simulated Queues
* No In-Memory Repositories

---

# ADR-022

## Savol

MVP v1 scope qancha keng bo'ladi?

## Variantlar

### A

Minimal MVP — faqat story download + til tanlash

### B

To'liq PRD v1 — download, watch, session login, Stars, P2P, admin + i18n

## Tanlangan javob

### B — To'liq PRD v1

## Sabab

Raqobatchilar (storygrab, tele_story va boshqalar) premium/watch bilan ishlaydi. Platform-first arxitektura (ADR-002) birinchi relizda to'liq modullar skeletini talab qiladi.

## Status

accepted

## Consequences

* TASKLIST v1 dagi barcha EPIC lar MVP chegarasida qoladi
* PRD ga i18n bo'limi qo'shiladi
* Sprint-1 foundation (STORY-1..9) dan keyin parallel ravishda provider, queue, billing ishlanadi
* v1 chiqish vaqti minimal MVP ga nisbatan uzoqroq

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Bir martalik to'liq platforma skeleti | Tezroq birinchi foydalanuvchi relizi |
| Raqobat bilan feature paritet | Katta birinchi sprint hajmi |
| Keyingi providerlar uchun tayyor modullar | Erkin MVP iteratsiyasi imkoniyati |

---

# ADR-023

## Savol

Xalqarolashtirish (i18n) qanday formatda saqlanadi?

## Variantlar

### A

JSON locale fayllar (`locales/uz.json`)

### B

Fluent (.ftl) fayllar (`locales/uz/main.ftl`)

### C

Ma'lumotlar bazasida dinamik matnlar

### D

Hybrid — JSON + DB

## Tanlangan javob

### B — Fluent (.ftl)

## Sabab

Plural va select qoidalari (limit, kun, story soni) ko'p tillarda murakkab. Fluent professional l10n standarti; 100+ tilga kengaytirish JSON ga nisbatan barqarorroq.

## Status

accepted

## Consequences

* `locales/{uz,ru,en}/main.ftl` — v1 tillar
* Python dependency: `fluent.runtime`
* `src/storyfetch/i18n/` — loader, fallback zanjiri (`user.lang` → `en`)
* Tarjimonlar .ftl workflow (Crowdin/Lokalise yoki git-based)
* EPIC-17 STORY-170..173 Fluent fayllar bilan bog'lanadi

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Plural/select grammatikasi | JSON dan sodda onboarding |
| 100+ til uchun barqaror format | `fluent.runtime` qo'shimcha dependency |
| Tarjima diff lari aniq | Tarjimonlar .ftl sintaksisini o'rganishi kerak |

---

# ADR-024

## Savol

Asosiy development stack qanday?

## Variantlar

### A

Node.js + grammY

### B

Python 3.12 + uv + aiogram 3 + Kurigram

### C

Go + telego

## Tanlangan javob

### B — Python 3.12 + uv + aiogram 3 + Kurigram

## Sabab

`tgplatform` va `handlechecker` bilan bir xil ekosistema. aiogram 3 Bot API, Kurigram MTProto userbot. ADR-020 lightweight dev (SQLite) bilan mos.

## Status

accepted

## Consequences

* `pyproject.toml` + `uv` package manager
* Dev: SQLite + filesystem; prod: PostgreSQL + Redis (keyinroq)
* Bot va userbot alohida modullar (`src/storyfetch/bot/`, `userbot/`)
* Type checking: mypy strict; lint: ruff

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Mavjud Telegram Python tajribasi | Node/Go ekosistemasi alternativlari |
| Kurigram story fetch uchun sinovdan o'tgan | Monorepo til birligi yo'q (handlechecker alohida) |
| uv tez dependency boshqaruvi | Python runtime deploy hajmi |

---

# ADR-025

## Savol

Kod qatlamlari (layers) qanday ajratiladi?

## Variantlar

### A

Flat — handlers + services + utils

### B

Domain-driven layers — domain, contracts, services, workers alohida; utils yo'q

## Tanlangan javob

### B — Domain-driven layers

## Sabab

ADR-002 (Platform First), ADR-008 (Provider Contract), EPIC-8 (Multi Queue) bir xil qatlamlarni talab qiladi. `utils/` / `helpers/` / `common/` papkalari 6 oy ichida God Folder ga aylanadi.

## Status

accepted

## Consequences

Loyiha strukturasi:

```text
src/storyfetch/
  admin/       — admin operations
  billing/     — Stars, P2P, entitlements
  bot/         — aiogram handlers, middlewares
  config/      — settings
  contracts/   — Provider, Resolver, Storage, Payment protocols
  core/        — faqat cross-cutting infra (exceptions, types) — junk emas
  db/          — SQLAlchemy engine, migrations glue
  domain/      — User, Session, Target, Watch, Job, Payment, Entitlement
  i18n/        — Fluent loader
  providers/   — StoryProvider va boshqa implementatsiyalar
  queue/       — queue abstraction
  repos/       — repository implementations
  resolvers/   — username, link, contact resolverlar
  services/    — DownloadService, WatchService, PaymentService, ...
  sessions/    — session engine
  storage/     — temporary media TTL
  userbot/     — Kurigram client
  watch/       — watch domain logic (notification rules)
  workers/     — media_worker, watch_worker, maintenance_worker
```

Qoidalar:

* **No `utils/`**, **No `helpers/`**, **No `common/`**, **No `misc/`**
* Har bir modul aniq domain yoki qatlam ichida
* `domain/` — ORM import qilmaydi
* `contracts/` — faqat Protocol/ABC; implementatsiya `providers/` va `resolvers/` da
* `services/` — use-case orchestration; handlerlar faqat service chaqiradi
* `workers/` — queue consumer entrypointlar

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Uzoq muddatli tartib | Boshlang'ich papka soni ko'proq |
| Contract va impl ajratilgan | Yangi fayl qayerga qo'yish — qoida bilish kerak |
| God Folder xavfi past | `core/` ni ham ehtiyotkor to'ldirish kerak |

---

# ADR-026

## Savol

Konfiguratsiyaga qanday kirish mumkin?

## Variantlar

### A

Har modul `os.getenv()` ishlatadi

### B

Faqat `config/` moduli env ga kiradi; qolgan kod `settings.xxx`

## Tanlangan javob

### B — Configuration Access Rule

## Sabab

6 oy ichida `os.getenv()` 100+ joyda tarqalib, Configuration Hell yuzaga keladi. Yagona yuklash nuqtasi test, validation va auditni osonlashtiradi.

## Status

accepted

## Consequences

* `config/models.py` — Pydantic segmentlar (App, Bot, Database, Storage, Security, Telegram, Worker, Watch)
* `config/loader.py` — yagona `.env` → validation → `Settings` oqimi
* `config/validators.py` — business qoidalar (token, api_id, encryption key ≥ 32)
* `config/settings.py` — `settings = load_settings()` singleton
* Ruff `TID251`: `os.getenv` / `os.environ.get` taqiqlangan (`config/loader.py` dan tashqari)
* Boshqa modullar: `from storyfetch.config.settings import settings`

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Markazlashtirilgan config | Har yangi env o'zgaruvchi — models + .env.example yangilanishi |
| Startup fail fast | Noto'g'ri `.env` bilan import darhol yiqiladi |
| Testda aniq fixture | `settings.py` import vaqtida yuklanadi — testlar `load_settings(env_file=...)` ishlatadi |

---

# ADR-027

## Savol

Logging qanday formatda va qanday API orqali ishlaydi?

## Variantlar

### A

`print()` va erkin matnli `logger.info(f"...")`

### B

Structured JSON logging — event catalog, majburiy maydonlar

## Tanlangan javob

### B — Structured Logging Only

## Sabab

Observability poydevori: bot, userbot, workers, billing, watch — barchasi bir xil JSON formatda. Kelajakda log aggregation, metrics va alerting uchun.

## Status

accepted

## Consequences

* `core/logging/` — `config.py`, `formatters.py`, `events.py`, `logger.py`
* `EventNames` katalogi — stringlar kod bo'ylab tarqalmasligi kerak
* Logger API: `logger.info(event=EventNames.JOB_CREATED, job_id=...)`
* Har bir yozuv: `timestamp`, `level`, `module`, `event` + context
* Dev: stdout + `logs/app.log`; staging/prod: stdout JSON
* `APP_LOG_LEVEL=RAW` → stdlib `DEBUG` ga map qilinadi
* Ruff `T201`: `print()` taqiqlangan
* `core/bootstrap.py` — `APP_STARTED` / `APP_STOPPED`

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Machine-readable logs | Tez `print` debug qilish |
| Event-driven observability | Erkin matnli log xabarlari |
| Catalog audit imkoniyati | Har yangi hodisa — `EventNames` ga qo'shish |

---

# ADR-028

## Savol

Database qatlami qanday tashkil etiladi va kimga ochiq?

## Variantlar

### A

Sync SQLAlchemy; har modul `Session` ishlatadi

### B

Async SQLAlchemy; faqat `repos/` `AsyncSession` ga kiradi; ORM ≠ Domain

## Tanlangan javob

### B — Async SQLAlchemy + Repository Boundary

## Sabab

aiogram, Kurigram, workers — hammasi async. ORM modellari `db/models/` da; domain obyektlari `domain/` da. Providers, resolvers, billing, watch, workers to'g'ridan-to'g'ri session ishlatmasligi kerak.

## Status

accepted

## Consequences

Layer oqimi:

```text
domain/ → repos/ → db/models/ → SQLAlchemy
```

Infrastruktura:

* `db/base.py` — yagona `DeclarativeBase`
* `db/engine.py` — `build_engine()` (async only)
* `db/session.py` — `build_session_factory()` (ADR-028: faqat repos import qiladi)
* `db/lifecycle.py` — startup, health check, shutdown
* `db/models/` — hozir bo'sh; jadvallar STORY-10+ da

Lifecycle:

```text
startup → connect → health check (SELECT 1) → APP_READY
shutdown → dispose engine → DB_DISPOSED
```

Audit: `grep AsyncSession` faqat `repos/` da bo'lishi kerak.

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Domain ORM dan ajratilgan | Ko'proq mapping qatlami (repos) |
| Async end-to-end | Sync SQLAlchemy utility skriptlari qiyinroq |
| Aniq session boundary | Repolar orqali indirect access |

---

# ADR-029

## Savol

Database schema qanday o'zgartiriladi?

## Variantlar

### A

Qo'lda SQL / `create_all()` / to'g'ridan-to'g'ri ALTER

### B

Faqat Alembic migration orqali

## Tanlangan javob

### B — Migration Policy

## Sabab

Production va dev muhitlari bir xil schema evolyutsiyasini talab qiladi. Qo'lda o'zgarishlar drift va `drop/recreate` davrini keltirib chiqaradi.

## Status

accepted

## Consequences

* Barcha schema o'zgarishlari `alembic/versions/` orqali
* `alembic upgrade head` — deploy qadamining bir qismi (STORY-9+)
* To'g'ridan-to'g'ri `Base.metadata.create_all()` taqiqlangan (production)
* Autogenerate: `alembic revision --autogenerate -m "..." --rev-id NNNN` → **review** → commit

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Schema audit trail | Tez prototip uchun qo'shimcha qadam |
| Dev/prod paritet | Migration yozish va review vaqti |

---

# ADR-030

## Savol

Schema manbai qayerda?

## Variantlar

### A

Migration fayllari — qo'lda yozilgan SQL

### B

SQLAlchemy ORM modellari (`db/models/`) — autogenerate

## Tanlangan javob

### B — Single Source of Truth: ORM Models

## Sabab

ADR-028: ORM `db/models/` da, domain `domain/` da. Model o'zgaradi → autogenerate → review → migration.

## Status

accepted

## Consequences

* `db/registry.py` — barcha modellarni import qiladi (Alembic metadata uchun)
* Migrationlar model diff dan generatsiya qilinadi
* Domain entity va ORM model alohida — mapping `repos/` da

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Kod va schema sinxron | Autogenerate 100% ishonchli emas — review shart |
| Refactoring aniqroq | Qo'lda noyob SQL patternlar qiyinroq |

---

# ADR-031

## Savol

Apply qilingan migration tahrirlansinmi?

## Variantlar

### A

Ha — fix forward in old migration

### B

Yo'q — yangi migration yaratiladi

## Tanlangan javob

### B — Migration Immutability

## Sabab

Apply qilingan migrationni o'zgartirish dev/prod va jamoa muhitlarida revision zanjirini buzadi.

## Status

accepted

## Consequences

* `alembic/versions/` dagi apply qilingan fayllar **hech qachon** tahrirlanmaydi
* Xato bo'lsa — yangi `--rev-id` bilan compensating migration
* Naming: `0001_initial_schema`, `0002_add_sessions` (random hash emas)
* `alembic.ini`: `file_template = %%(rev)s_%%(slug)s`

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Deterministik revision tarixi | Migration soni o'sishi mumkin |
| Jamoa conflict kamroq | Kichik fix uchun ham yangi fayl |

---

# ADR-032

## Savol

User aggregate qanday dizayn qilinadi?

## Variantlar

### A

Minimal — faqat `telegram_user_id`

### B

Telegram Identity — username, first_name, last_name

### C

Platform User — identity + profile + language + status + timestamps

### D

Platform User + analytics counters (`downloads_count`, `premium_until`, ...)

## Tanlangan javob

### C — Platform User (semiz emas)

## Sabab

Analytics va limitlar User jadvalida emas — `subscriptions`, `entitlements`, `billing`, metrics qatlamida. Status enum admin panel uchun kerak (`active`, `suspended`, `banned`, `deleted`).

## Status

accepted

## Consequences

Domain (`domain/user.py`):

* Identity: `id`, `telegram_user_id` — **canonical identifier**
* Profile: `username`, `first_name`, `last_name` — `username` is **informational snapshot only** (no index, no UNIQUE; Telegram may change or clear it)
* Preferences: `language` — **NOT NULL**, server default `en`; onboarding updates to `uz` / `ru` / `en`
* Lifecycle: `status`, `created_at`, `updated_at` — timestamps **timezone-aware (UTC)**; `datetime.utcnow()` taqiqlangan

Constraints:

* `telegram_user_id` UNIQUE + index
* `status` index
* `username` — no index (MVP)

Qat'iy **yo'q** (keyinroq boshqa aggregate'larda):

* `is_premium`, `premium_until`, `credits`
* `downloads_count`, `watch_count`, `last_seen_at`
* `referral_code`, `referred_by`

ORM: `db/models/user.py` → migration `0002_add_users`

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Kelajakdagi jadvallar barqaror FK | Bir nechta qatlam (domain + ORM + repo mapping) |
| Semiz User jadvali | Har operatsiya uchun join kerak bo'lishi mumkin |
| Admin lifecycle tayyor | D counterlar uchun alohida aggregate keyinroq |

---

# ADR-033

## Savol

Session ma'lumotlari qanday saqlanadi?

## Variantlar

### A

Raw session string DB da

### B

Faqat shifrlangan `encrypted_session`

## Tanlangan javob

### B — Encrypted storage only

## Sabab

Session string platformaning eng qimmat aktivi. Raw storage DB leak = to'liq account compromise.

## Status

accepted

## Consequences

* `sessions.encrypted_session` TEXT NOT NULL
* Raw `session_string` maydoni **mavjud emas**
* Shifrlash/decrypt `SecuritySettings.MASTER_ENCRYPTION_KEY` orqali (STORY-23+)
* Loglarda session hech qachon plaintext bo'lmaydi

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Leak surface kam | Har o'qish/yozishda encrypt/decrypt overhead |
| Compliance-ready | Key rotation alohida migration/policy kerak |

---

# ADR-034

## Savol

Session jadvalida qanday maydonlar bo'ladi?

## Variantlar

### A

Managed Session + metrics (`health_score`, `success_rate`, `flood_wait_until`, ...)

### B

Managed Session only — metrics alohida qatlam

## Tanlangan javob

### B — No metrics on session aggregate

## Sabab

Session Scheduler va Multi-Factor Scoring metrics ni `session_metrics` qatlamida hisoblaydi. Jadvalda saqlash schema drift va stale data keltiradi.

## Status

accepted

## Consequences

Session aggregate (ADR bilan mos):

* Identity: `id`
* Ownership: `owner_type` (`user` | `shared` | `system`), `owner_id` (user → `users.id`; shared/system → NULL)
* Secret: `encrypted_session` only
* Classification: `risk_tier` (`trusted` | `normal` | `quarantine`), `capabilities` (JSON list)
* Lifecycle: `status` (`active` | `cooldown` | `disabled` | `deleted` | `invalid`), timestamps

Indexlar: `status`, `owner_type`, `risk_tier`

Taqiqlangan maydonlar: `health_score`, `trust_score`, `success_rate`, `downloads_count`, `flood_wait_until`

ORM: `db/models/session.py` → migration `0003_add_sessions`

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Scheduler arxitekturasi toza | Metrics uchun join/extra table |
| Session row yengil | Real-time score uchun qo'shimcha o'qish |

---

# ADR-035

## Savol

Target aggregate nima ifodalaydi?

## Variantlar

### A

Telegram user snapshot

### B

Watchable entity — canonical identity, polling state; **not** watcher relationship

## Tanlangan javob

### B — Watchable entity (Target ≠ Watch)

## Sabab

Target = **kim kuzatiladi**. Watch = **kim kuzatmoqda** (STORY-13). Aralashish Watch Engine ni buzadi.

## Status

accepted

## Consequences

* `domain/target.py`, `db/models/target.py`, migration `0004_add_targets`
* Canonical UNIQUE: `(entity_type, telegram_user_id)`
* `entity_type`: `telegram_user` | `telegram_channel` | `telegram_chat` (MVP: asosan `telegram_user`)
* Snapshot: `username`, `title` — informational, not indexed
* Polling: `last_story_id`, `last_story_date`, `last_check_at`
* Status: `active` | `disabled` | `deleted` — inaccessible/deleted accounts uchun polling to'xtatish

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Target/Watch ajratilgan | Ikki jadval join kerak |
| Event-optimized polling tayyor | Target yaratish + Watch yaratish — 2 qadam |

---

# ADR-036

## Savol

Target jadvalida metrics bo'ladimi?

## Variantlar

### A

Ha — `watcher_count`, `activity_score`, ...

### B

Yo'q — metrics alohida qatlam

## Tanlangan javob

### B — No metrics on Target

## Sabab

`watcher_count` Watch jadvalidan, `activity_score` analytics qatlamidan hisoblanadi. Target jadvalida saqlash stale data beradi.

## Status

accepted

## Consequences

Taqiqlangan: `watcher_count`, `activity_score`, `poll_count`, `download_count`

Indexlar: `entity_type`, `status`, `last_check_at`

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Polling scheduler toza | Watcher count uchun COUNT query |
| Schema barqaror | Dashboard uchun aggregate view kerak |

---

# ADR-037

## Savol

Watch aggregate nima ifodalaydi?

## Variantlar

### A

Faqat subscription (`user_id`, `target_id`)

### B

User ↔ Target relationship + delivery state

## Tanlangan javob

### B — Managed Watch + Delivery State

## Sabab

Target = kim kuzatiladi. Watch = kim kuzatmoqda va qaysi storygacha notification olgan.

## Status

accepted

## Consequences

* `domain/watch.py`, `db/models/watch.py`, migration `0005_add_watches`
* UNIQUE `(user_id, target_id)`
* FK: `user_id` → `users.id`, `target_id` → `targets.id` (ON DELETE CASCADE)
* Status: `active` | `paused` | `disabled` | `deleted`

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Per-watcher delivery cursor | Watch row per user-target pair |
| Duplicate notification oldini olish | Target + Watch join har notify da |

---

# ADR-038

## Savol

Polling va delivery state qayerda yashaydi?

## Variantlar

### A

Hammasi Target da

### B

Target = polling; Watch = delivery

## Tanlangan javob

### B — Split state ownership

## Sabab

Target `last_story_id` — global polling cursor. Har watcher `last_notified_story_id` — shaxsiy delivery cursor. User B 490, Target 500 bo'lsa — faqat B notify oladi.

## Status

accepted

## Consequences

* Target: `last_story_id`, `last_story_date`, `last_check_at`
* Watch: `last_notified_story_id` (nullable)
* Notify engine: `target.last_story_id > watch.last_notified_story_id` (yoki null)

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Per-user delivery aniq | Ikki cursor sinxron saqlash |
| Scale — bir target, ko'p watcher | Scheduler Target markazida qoladi |

---

# ADR-039

## Savol

Watch jadvalida metrics bo'ladimi?

## Variantlar

### A

Ha

### B

Yo'q

## Tanlangan javob

### B — No metrics on Watch

## Sabab

`activity_score`, `watcher_count`, `poll_count` analytics/scheduler qatlamida hisoblanadi.

## Status

accepted

## Consequences

Indexlar: `user_id`, `target_id`, `status`

Taqiqlangan: `activity_score`, `watcher_count`, `poll_count`

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Watch row yengil | COUNT/aggregate query kerak |
| ADR-036 bilan mos | — |

---

# ADR-040

## Savol

Job qayerda saqlanadi?

## Variantlar

### A

In-memory queue

### B

Durable DB (SQLite/PostgreSQL)

## Tanlangan javob

### B — Durable jobs

## Sabab

Worker crash qilsa ham job yo'qolmasligi kerak. Multi Queue + Retry + DLQ faqat durable storage bilan ishlaydi.

## Status

accepted

## Consequences

* `jobs` jadvali — barcha queue ishlarining manbai
* Memory queue taqiqlangan (ADR-021 bilan mos)
* Workers DB dan claim qiladi

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Crash-safe | DB write latency |
| Audit trail | Polling/claim pattern kerak |

---

# ADR-041

## Savol

Job payload qanday modellenadi?

## Variantlar

### A

Job aggregate payload strukturasini biladi

### B

Opaque JSON — faqat worker interpret qiladi

## Tanlangan javob

### B — Opaque payload

## Sabab

Har queue turli payload. Job faqat routing + execution state; business logic worker/service da.

## Status

accepted

## Consequences

* `payload` JSON NOT NULL (default `{}`)
* `type` string — worker handler tanlaydi (`download_story`, `check_target`, ...)
* Job domain payload ichidagi kalitlarni validate qilmaydi

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Queue mustaqilligi | Payload schema worker da hujjatlashtirish kerak |
| Kam coupling | Runtime payload xatolari mumkin |

---

# ADR-042

## Savol

Job execution natijasi saqlanadimi?

## Variantlar

### A

Ha — result JSON job da

### B

Yo'q — natija boshqa qatlamda yoki umuman saqlanmaydi

## Tanlangan javob

### B — No execution results on Job

## Sabab

Job = work unit, result emas. `download_url`, `response_json` job ni semizlashtirmaydi va schema drift keltiradi.

## Status

accepted

## Consequences

Job aggregate:

* Routing: `queue` (enum), `type` (string)
* Execution: `status`, `attempts`, `max_attempts`, `scheduled_at`, `started_at`, `finished_at`
* Status: `pending` | `running` | `completed` | `failed` | `cancelled` | `dead_letter`

Indexlar: `queue`, `status`, `scheduled_at`

Taqiqlangan: `download_url`, `result_data`, `response_json`

ORM: `db/models/job.py` → migration `0006_add_jobs`

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Job row barqaror | Natija uchun boshqa storage kerak |
| DLQ/retry aniq | Debug uchun alohida log/trace |

---

# ADR-043

## Savol

Payment nima?

## Variantlar

### A

Transaction record (minimal)

### B

Payment attempt

### C

Payment aggregate — money movement

### D

Payment + entitlement birga

## Tanlangan javob

### C — Payment represents money movement only

## Sabab

Payment pul harakatini ifodalaydi. Subscription, entitlement yoki plan emas.

## Status

accepted

## Consequences

Payment aggregate:

* `user_id` → `users.id` (FK CASCADE)
* `provider` enum: `telegram_stars` | `p2p` | `click` | `payme` | `crypto` | `manual`
* `amount` (Numeric 18,4), `currency` string (UZS, USD, XTR, TON, ...)
* `status`: `pending` | `verified` | `completed` | `failed` | `cancelled` | `expired`
* `external_reference` nullable (provider transaction id)
* `metadata` JSON — provider-specific fields
* Indexlar: `user_id`, `status`, `provider`, `external_reference`
* Unique constraint yo'q

ORM: `db/models/payment.py` → migration `0007_add_payments`

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Billing boundary aniq | Premium faqat Payment dan emas |
| Provider kengaytirish oson | Subscription alohida aggregate |

---

# ADR-044

## Savol

Payment completion avtomatik premium beradimi?

## Variantlar

### A

Ha — completed = premium

### B

Yo'q — entitlement alohida

## Tanlangan javob

### B — Payment completion must not automatically imply premium

## Sabab

Kelajakda credits, subscription, addons ham sotiladi. Premium aktivatsiya `Payment → Subscription → Entitlement` zanjirida.

## Status

accepted

## Consequences

* Payment `complete()` entitlement yaratmaydi
* Billing service keyingi storylarda zanjirni bog'laydi

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Moslashuvchan billing | Har bir flow alohida wiring |

---

# ADR-045

## Savol

Provider-specific maydonlar qayerda?

## Variantlar

### A

Yuzlab ustun

### B

JSON metadata

## Tanlangan javob

### B — Provider-specific fields in metadata

## Sabab

Har provider o'z maydonlariga ega (`card_last4`, `message_id`, invoice id). Schema drift oldini olish.

## Status

accepted

## Consequences

* ORM: `metadata_json` → column `metadata`
* Domain: `metadata: dict[str, Any]`
* Taqiqlangan: `card_last4`, `telegram_charge_id` ustun sifatida

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Migratsiyasiz provider qo'shish | JSON query qiyinroq |

---

# ADR-046

## Savol

Subscription nima?

## Variantlar

### A

Premium flag

### B

Premium period

### C

Subscription aggregate — access period

### D

Subscription + entitlements birga

## Tanlangan javob

### C — Subscription represents access period only

## Sabab

Entitlement Engine alohida. Subscription faqat xizmat huquqining vaqt oralig'ini ifodalaydi.

## Status

accepted

## Consequences

Subscription aggregate:

* `user_id` → `users.id` (FK CASCADE)
* `plan_code` string (premium_monthly, premium_yearly, beta, lifetime, ...)
* `status`: `pending` | `active` | `expired` | `cancelled` | `suspended`
* `started_at`, `expires_at`
* `source_payment_id` nullable → `payments.id` (FK SET NULL)
* Indexlar: `user_id`, `status`, `expires_at`, `plan_code`
* Bir user ko'p subscription — tarix saqlanadi
* Bir vaqtda bitta ACTIVE — service qoidasi, DB constraint emas

ORM: `db/models/subscription.py` → migration `0008_add_subscriptions`

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Access period aniq | Limitlar alohida aggregate |
| Tarix saqlanadi | Active uniqueness service da |

---

# ADR-047

## Savol

Subscription limitlarni saqlaydimi?

## Variantlar

### A

Ha — downloads, watch_slots, priority

### B

Yo'q — entitlement alohida

## Tanlangan javob

### B — Subscription must not contain limits

## Sabab

`downloads_limit`, `watch_slots`, `priority` Entitlement Engine da boshqariladi.

## Status

accepted

## Consequences

Taqiqlangan ustunlar: `downloads_per_day`, `watch_slots`, `priority`

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Plan limitlari markazlashtirilgan | Har safar limit o'qish uchun join |

---

# ADR-048

## Savol

Subscription va Payment munosabati?

## Variantlar

### A

Subscription = Payment

### B

Subscription payment dan kelishi mumkin, lekin payment emas

## Tanlangan javob

### B — Subscription may originate from payment but is not payment

## Sabab

Promo subscription payment siz ham bo'lishi mumkin. Payment pul, Subscription huquq.

## Status

accepted

## Consequences

* `source_payment_id` nullable FK
* Payment completion subscription yaratmaydi (billing service wiring keyinroq)

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Promo/manual flow oson | Zanjir alohida implement qilinadi |

---

# ADR-049

## Savol

Entitlement nima?

## Variantlar

### A

Payment bilan birga

### B

Subscription bilan birga

### C

Mustaqil capability engine

## Tanlangan javob

### C — Entitlement represents capability, not payment or subscription

## Sabab

`downloads_per_day`, `watch_slots`, `premium_access` alohida boshqariladi. Payment pul, Subscription davr, Entitlement qobiliyat.

## Status

accepted

## Consequences

Entitlement aggregate:

* `user_id` → `users.id` (FK CASCADE)
* `key` string, `value` string (opaque)
* `expires_at` nullable — active state vaqt bo'yicha
* Index: `(user_id, key)`
* Subscription dan mustaqil

ORM: `db/models/entitlement.py` → migration `0009_add_entitlements`

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Moslashuvchan limit engine | Har lookup alohida query |
| Migratsiyasiz yangi key | value string interpret qilinadi |

---

# ADR-050

## Savol

Notification nima qiladi?

## Variantlar

### A

Xabar yuboradi

### B

Faqat delivery state saqlaydi

## Tanlangan javob

### B — Notification stores delivery state only

## Sabab

Yuborish worker/service qatlamida. Notification faqat `pending` → `sent`/`failed`/`cancelled` kuzatadi.

## Status

accepted

## Consequences

* `type` string, `payload` JSON opaque
* `status` enum, `sent_at` nullable
* Taqiqlangan: Telegram API chaqiruvlari notification aggregate ichida

ORM: `db/models/notification.py` → migration `0010_add_notifications`

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Delivery retry aniq | Worker alohida kerak |

---

# ADR-051

## Savol

Provider registry nima saqlaydi?

## Variantlar

### A

Provider implementation + metadata

### B

Faqat registration metadata

## Tanlangan javob

### B — Registry contains provider metadata only

## Sabab

Implementation `providers/` da qoladi. Registry faqat `provider_name`, `provider_version`, `enabled`.

## Status

accepted

## Consequences

* UNIQUE `(provider_name, provider_version)`
* `enabled` bool — runtime toggle
* Taqiqlangan: provider class, config JSON registry da

ORM: `db/models/provider_registry.py` → migration `0011_add_provider_registry`

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Clean separation | Config alohida joyda |

---

# ADR-052

## Savol

Transaction boundary qayerda?

## Variantlar

### A

Har repository o'zi commit qiladi

### B

Unit of Work transaction boshqaradi

## Tanlangan javob

### B — Repositories own persistence access, UOW owns transactions

## Sabab

Service layer bir nechta aggregate o'zgartirganda atomik transaction kerak. Repository faqat flush; commit/rollback faqat UOW da.

## Status

accepted

## Consequences

* `AsyncSession` faqat `repos/` va `db/uow.py` da
* Repository: `add`, `save`, query — **hech qachon** commit/rollback/close
* `UnitOfWork`: async context manager, `commit()`, `rollback()`
* UOW repository larni session bilan yaratadi
* Services, providers, bot layer session ga kirmaydi

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Atomik multi-aggregate writes | Har operatsiya uchun UOW ochish kerak |
| Aniq transaction chegarasi | Sodda read uchun ham UOW pattern |

---

# ADR-055

## Savol

Kurigram paketi kodda qanday import qilinadi? (STORY-21 Telethon vs Kurigram)

## Variantlar

### A

Telethon — alohida dependency

### B

Kurigram — `import pyrogram` (Pyrogram-compatible fork)

## Tanlangan javob

### B — Kurigram via `pyrogram` import

## Sabab

ADR-024 allaqachon Kurigram ni tanlagan. `pyproject.toml` da `Kurigram>=2.2.23`; paket `pyrogram` modul nomi bilan o'rnatiladi. API Telethon emas, Pyrogram MTProto interfeysi — story fetch va session string export uchun mos.

## Status

accepted

## Consequences

* `from pyrogram import Client` — barcha userbot kodida
* `KurigramClientFactory` nomi ADR-024 bilan mos; Telethon ishlatilmaydi
* Session string: `export_session_string()` / `session_string=` parametri
* Login: `send_phone_number_code`, `sign_in`, `check_password`

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| ADR-024 bilan bir xil stack | Telethon-specific kod misollari mos kelmaydi |
| Session string format barqaror | `kurigram` modul nomi yo'q — faqat `pyrogram` |

---

# ADR-056

## Savol

Core Business Engine (EPIC-4..6, 8, 9, 12) qanday qatlamlarga bo'linadi?

## Tanlangan javob

### Layered services + contracts — runtime registry alohida

## Sabab

* `contracts/resolvers/`, `contracts/providers/`, `contracts/watch/` — Protocol/ABC
* `resolvers/`, `providers/`, `queue/`, `workers/`, `watch/` — implementatsiya
* `services/` — orchestration (UniversalResolver, ProviderManager, StoryService, PollingService, ...)
* DB `provider_registry` — metadata only; runtime `ProviderRegistry` — class instances
* `session_metrics` jadvali — Session aggregate dan alohida (ADR-034)
* `TempStorageManager` — `storage/temp.py`, TTL `MEDIA_TTL_SECONDS` (default 86400)

## Qabul qilingan

* Job queue — faqat DB (`JobQueueService`), memory queue taqiqlangan
* Workers — `WorkerRunner` orqali 6 ta queue consumer
* Bootstrap — StoryProvider v1 avtomatik DB registry ga yoziladi

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Platform-first modullar tayyor | DB media registry hali yo'q — orphan detection pattern-based |
| E2E testlar real Telegram siz ishlaydi | Story fetch/download E2E real session talab qiladi |

---

# ADR-057

## Savol

Temp media lifecycle qanday boshqariladi?

## Tanlangan javob

### Layered storage services + maintenance queue worker

## Sabab

* `TempStorageManager` — fayl allocatsiya va TTL metadata (ADR-015)
* `CleanupService` — TTL expired va orphan fayllarni olib tashlaydi; faol download joblar UOW orqali himoyalanadi
* `RetentionService` — `MEDIA_TTL_SECONDS` dan oshgan fayllarni qayta skaner qiladi
* `LifecycleManager` — cleanup + retention tsiklini birlashtiradi va keyingi `maintenance` jobni rejalashtiradi
* `StorageCleanupWorker` — `JobQueue.MAINTENANCE` consumer; `MaintenanceWorker` alias

## Qabul qilingan

* Permanent media storage taqiqlangan — faqat temp cache
* Cleanup `asyncio.to_thread` orqali filesystem operatsiyalari
* Structured events: `storage_cleanup_started/completed/failed`
* Keyingi cleanup avtomatik rejalashtiriladi (default interval: min(3600s, TTL/24))

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Storage avtomatik cheklangan | DB media registry yo'q — orphan detection filename pattern ga tayanadi |
| Mavjud maintenance queue qayta ishlatiladi | Alohida cleanup daemon yo'q |

---

# ADR-058

## Savol

Notification delivery qanday arxitekturada amalga oshiriladi?

## Tanlangan javob

### Dispatcher + Telegram adapter + delivery tracking (ADR-050 bilan mos)

## Sabab

* `Notification` aggregate faqat delivery state saqlaydi (ADR-050)
* `NotificationDispatcher` — download (StoryService) + deliver (MediaDeliveryService) orchestratsiyasi
* `TelegramNotifier` — aiogram v3 adapter; bot handlerlardan alohida
* `DeliveryTracking` — notification status UOW/repos orqali
* `DeliveryRetryService` — job queue retry policy bilan integratsiya
* `NotificationWorker` — `JobQueue.WATCH_NOTIFY` consumer

## Flow

```
schedule_notifications → Notification (pending) + WATCH_NOTIFY job
NotificationWorker → NotificationDispatcher → MediaDeliveryService → TelegramNotifier
→ DeliveryTracking.mark_sent + Watch.update_delivery
```

## Qabul qilingan

* EventNames: `notification_dispatch_*`, `media_delivery_*`
* Payload contract: `contracts/notification/types.py` (`WatchStoryPayload`)
* Failure: job dead-letter → `DeliveryTracking.mark_failed`

## Trade-offs

| Yutildi | Yo'qotildi |
|---------|------------|
| Delivery retry aniq ajratilgan | Bot instance container da lazy yaratiladi |
| Testlar real DB + RecordingNotifier bilan | Real Telegram E2E testlar CI da yo'q |

---

# ADR-035

## Savol

`/start` bosilganda user DB ga qanday ma'lumotlar yoziladi?

## Variantlar

### A — Minimal (faqat `telegram_user_id`)

### B — Lazy (login/download da yozish)

### C — Platform User (ADR-032)

### D — Kengaytirilgan Telegram profil + deep-link

## Tanlangan javob

### D — Kengaytirilgan (product lock)

## Sabab

Attribution (`/start` payload), premium segmentatsiya, raw `language_code` tahlili va support uchun Bot API snapshot kerak.

## Status

accepted (supersedes ADR-032 `/start` data scope for profile fields)

## Consequences

`users` jadvali qo'shimcha maydonlar (migration `0013`):

* `language_code` — raw Telegram IETF tag (`language` dan alohida)
* `is_premium`, `is_bot`, `added_to_attachment_menu`
* `last_start_payload`, `first_start_payload` — `/start` deep-link (max 64)
* `last_seen_at` — har `ensure_user` da yangilanadi

`/start` handler: `CommandObject.args` → `start_payload`.

`TelegramUserSnapshot` + `telegram_user_snapshot()` — barcha handlerlar uchun.

Hali saqlanmaydi: telefon, session string, rasm, bio, to'liq MTProto profil.

---

# ADR-036

## Savol

Birinchi `/start` ekrani — matn, tugmalar va monetizatsiya eslatmalari qanday bo'ladi?

## Jarayon

12 bosqichli product qaror suhbati (2026-06-16) — yakuniy lock.

## Tanlangan javoblar

| # | Mavzu | Qaror |
|---|-------|-------|
| 1 | Welcome zichligi | **A** — to'liq matn (banner alohida, BotFather) |
| 2 | Premium welcome da | **A** — welcome ichida qolsin |
| 3 | Kunlik limit | **B** — faqat limitga urilganda |
| 4 | Login eslatmasi | **B** — «Private storylar uchun login kerak» (qisqa) |
| 5 | Tugmalar layout | **B** — 1-qator Login; 2-qator Help + Til (SaaS pattern) |
| 6 | CTA qatori | **A** — qo'shimcha «Try now» yo'q |
| 7 | Input turlari | **C** — @username, story link, profile link, forwarded story |
| 8 | Returning user | **A** — qisqa `start-returning` (hozirgi) |
| 9 | Til | **A** — H flow: auto-detect + ixtiyoriy Til tugmasi |
| 10 | Tugma vizual | **A** — custom emoji + primary/default style |
| 11 | Premium matni | **C** — «Premium unlocks unlimited downloads & watch» (locale ga moslashtiriladi) |
| 12 | Implementatsiya | **B** — avval hujjat (ADR/PRD), keyin alohida task |

## Status

accepted — **kod o'zgarishi keyingi task** (bu ADR faqat copy/UX lock)

## Consequences (keyingi implementatsiya task)

`locales/{uz,ru,en}/main.ftl`:

* `start-welcome` — to'liq input ro'yxati (4 tur) + private login qisqa qator + Premium 1 qator (limit yo'q)
* `start-returning` — o'zgartirilmaydi (qisqa)
* Login matni welcome ichida «Private storylar uchun login kerak» (til bo'yicha)

`bot/keyboards/common.py`:

* `start_action_keyboard` — Login birinchi qator; Help + Til ikkinchi qator (layout allaqachon yaqin — tekshirish)

**Til bug fix (bajarildi):** `resolve_user_locale` `Update` + `event_from_user` bilan ishlaydi; DB `language` = UI locale.

**Hozirgi kod holati:** ADR-036 copy `locales/{uz,ru,en}/main.ftl` va `start_action_keyboard` layout bilan implement qilindi (2026-06-16).

## Reviziya (2026-06-16 — start copy 9/10)

Product suhbati natijasida `start-welcome` yangilandi:

| # | Mavzu | Yangi qaror |
|---|-------|-------------|
| R1 | Tagline | Qisqa — brand siz: «Download and watch Telegram stories.» |
| R2 | Input ro'yxati | Ierarxik — `Send: • @username` + `Also supported:` (3 ta qolgan) |
| R3 | Profil misoli | `(t.me/username)` olib tashlandi — faqat «Profile link» |
| R4 | Premium | Marketing copy saqlanadi — «Premium unlocks unlimited downloads & watch.» |
| R5 | Login qatori | Qisqaroq — «Login required for private stories.» |

`start-returning`, tugma layout va banner (BotFather) o'zgarmaydi.

---

# ADR-037

## Savol

Raqobatchi tahlil va product qarorlaridan keyin `/start` ekranida qanday funksiyalar va copy bo'ladi?

## Jarayon

12 bosqichli interaktiv qaror (2026-06-16) + raqobatchi JSON probe (`competitor-starts/`).

## Tanlangan javoblar

| # | Mavzu | Qaror |
|---|-------|-------|
| 1 | Kanal gate | **Soft gate** — keyingi task (middleware) |
| 2 | Watch | Welcome matnida qisqa eslatma + Watch tugmasi |
| 3 | Forward story | Also supported ichida |
| 4 | Premium | Marketing copy saqlanadi |
| 5 | Tugmalar | Download private stories · Watch+Help · Language+Updates |
| 6 | Buyruqlar | Welcome = natural language; to'liq ro'yxat `setMyCommands` + `help-text` |
| 7 | Returning | Qisqa `start-returning` |
| 8 | Til | H flow |
| 9 | Login copy | Kuchli matn — connected session + CTA |
| 10 | Updates | `BOT_UPDATES_CHANNEL_URL` — 3-qator URL tugma |
| 11 | Media | Faqat matn |
| 12 | Input | Ierarxik @username + Also supported |
| 13 | Section emoji | Asosiy bo'limlar + **«Also supported:»** oldida 🔗 |
| 14 | E2E probe | `bot_side_updates` (kiruvchi) + `bot_side_outgoing` (yuborilgan) + `client_view` |

## Status

accepted — Bosqich A+B implement qilindi (2026-06-16). **Soft channel gate** implement qilindi (2026-06-16, migration 0014).

## Consequences

* `locales/{uz,ru,en}/main.ftl` — ADR-037 welcome, help, watch, command descriptions
* `bot/keyboards/common.py` — 3-qatorli ADR-037 keyboard
* `bot/handlers/watch.py` — `/watch`, `/watched`, `start:watch` callback
* `bot/handlers/story.py` — `/story` command
* `bot/commands.py` — story, watch, watched qo'shildi
* `config` — `BOT_UPDATES_CHANNEL_URL`
* `channel_gates` + `runtime_settings` — admin `/gate` bilan boshqariladi; master `off` = majburiy obuna o'chiriladi
* `diagnostics/e2e_probe.py` — `PROBE_CAPTURE_SCOPE`; probe JSON `_capture_scope` maydoni

---

# ADR-038

## Savol

Progressive onboarding funnel qanday ishlaydi — welcome minimal, Watch/Premium qachon ko'rsatiladi?

## Tanlangan javoblar

| # | Mavzu | Qaror |
|---|-------|-------|
| 1 | Welcome tagline | «Send @username — get their stories.» (uz/ru/en) |
| 2 | Welcome sections | Faqat download, also_supported, login — Watch/Premium welcome'dan olib tashlandi |
| 3 | Start keyboard | Access private stories · Help+Language · Updates (3 qator) |
| 4 | Birinchi download | `users.first_download_at` — bir marta progressive CTA |
| 5 | Progressive copy | Story saved + Watch + Premium matn; inline Watch this account / Premium |
| 6 | Watch CTA | `progressive:watch:{username}` — shu akkaunt uchun watch boshlaydi |
| 7 | Premium CTA | `progressive:premium` — premium info matn |

## Status

accepted — implement qilindi (2026-06-16, migration 0015).

## Consequences

* `locales/{uz,ru,en}/main.ftl` — tagline, `button-access-private-stories`, progressive keys
* `bot/copy/welcome.py` — 3 section emoji
* `bot/keyboards/common.py` — ADR-038 layout + progressive keyboard
* `services/progressive_onboarding.py` — post-download bir martalik xabar
* `workers/media.py` — muvaffaqiyatli delivery dan keyin progressive hook
* `bot/handlers/watch.py` — progressive callback handlerlar

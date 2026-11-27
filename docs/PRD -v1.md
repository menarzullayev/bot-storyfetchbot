# STORYFETCH PRD v1

## Product Name

Story Fetch

## Product Type

Telegram Media Extraction Platform

## Mission

Telegram foydalanuvchilariga stories va keyinchalik boshqa media turlarini username, link, contact yoki boshqa resolver inputlari orqali topish, kuzatish va yuklab olish imkonini beruvchi platforma.

## Target Users

### Free Users

* O'z Telegram akkauntini ulaydi
* Cheklangan foydalanish
* Oddiy queue

### Premium Users

* Shared session pool
* Priority queue
* Watch funksiyasi
* Yuqori limitlar

## Core Features v1

### Story Download

Input:

* @username
* profile link
* story link
* forwarded story
* contact share
* user share
* telegram user id

Output:

* Story media
* Story metadata

### Watch

Foydalanuvchi target kuzatadi.

Yangi story paydo bo'lsa:

* notification yuboriladi

### Session Login

Telegram account login.

### Premium

* Telegram Stars
* P2P payment

## Non Goals v1

* Media archive
* Permanent media storage
* Channel media extraction
* Group media extraction
* Analytics dashboard

## Storage Policy

Permanent media storage forbidden.

Only temporary processing cache.

TTL = 24h

## Architecture Principles

* Platform First
* Provider Based
* Repository Pattern
* Queue Driven
* No Hardcoded Business Rules
* Entitlement Driven Access
* Versioned Providers

## Success Metrics

* Successful downloads
* Watch delivery success rate
* Session health
* Payment conversion
* Queue latency

## Internationalization (i18n)

### v1 Languages

* Uzbek (uz) — default
* Russian (ru)
* English (en)

### Format

Fluent (`.ftl`) — ADR-023.

```
locales/
  uz/main.ftl
  ru/main.ftl
  en/main.ftl
```

### Behavior

* Foydalanuvchi tilini `/start` yoki settings orqali tanlaydi
* Fallback zanjir: `user.lang` → `en`
* Barcha bot xabarlari, tugmalar va xato matnlari locale orqali
* Plural/select qoidalari Fluent ichida (kunlik limit, story soni va h.k.)

### Future

100+ til — har til uchun yangi `locales/{code}/main.ftl`; tarjima workflow Crowdin/Lokalise yoki git-based PR.

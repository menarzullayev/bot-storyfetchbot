# STORYFETCH JIRA BOARD v1

Project: STORYFETCH

---

# TODO

## EPIC-1 FOUNDATION

* [x] STORY-1 Create project structure
* [x] STORY-2 Configure settings system
* [x] STORY-3 Configure environment management
* [x] STORY-4 Configure structured logging
* [x] STORY-5 Configure SQLAlchemy
* [x] STORY-6 Configure Alembic
* [x] STORY-7 Create repository interfaces
* [x] STORY-8 Create dependency container
* [x] STORY-9 Bootstrap application

---

## EPIC-2 DATABASE

* [x] STORY-10 Create users table
* [x] STORY-11 Create sessions table
* [x] STORY-12 Create targets table
* [x] STORY-13 Create watches table
* [x] STORY-14 Create jobs table
* [x] STORY-15 Create payments table
* [x] STORY-16 Create subscriptions table
* [x] STORY-17 Create entitlements table
* [x] STORY-18 Create notifications table
* [x] STORY-19 Create provider registry table

---

## EPIC-3 TELEGRAM INFRASTRUCTURE

* [x] STORY-20 Integrate Telegram Bot API
* [x] STORY-21 Integrate Telegram Userbot Client
* [x] STORY-22 Create session storage abstraction
* [x] STORY-23 Implement session encryption
* [x] STORY-24 Implement login flow
* [x] STORY-25 Implement logout flow
* [x] STORY-26 Implement session restore
* [x] STORY-27 Implement session validation

---

## EPIC-4 RESOLVER ENGINE

* [x] STORY-30 Create resolver contract
* [x] STORY-31 Username resolver
* [x] STORY-32 Story link resolver
* [x] STORY-33 Profile link resolver
* [x] STORY-34 Contact resolver
* [x] STORY-35 User share resolver
* [x] STORY-36 Telegram user id resolver
* [x] STORY-37 Canonical identity mapper

---

## EPIC-5 PROVIDER FRAMEWORK

* [x] STORY-40 Create provider contract
* [x] STORY-41 Create provider registry
* [x] STORY-42 Create provider versioning
* [x] STORY-43 Create provider health checks
* [x] STORY-44 Register StoryProvider v1

---

## EPIC-6 STORY PROVIDER

* [x] STORY-50 Resolve target stories
* [x] STORY-51 Fetch story metadata
* [x] STORY-52 Download story media
* [x] STORY-53 Handle protected media
* [x] STORY-54 Handle temporary media
* [x] STORY-55 Handle upload workflow
* [x] STORY-56 Return media to user

---

## EPIC-7 STORAGE

* [x] STORY-60 Create temporary storage manager
* [x] STORY-61 Implement filesystem storage
* [x] STORY-62 Implement TTL cleanup
* [x] STORY-63 Implement media lifecycle management

---

## EPIC-8 QUEUE SYSTEM

* [x] STORY-70 Create job queue abstraction
* [x] STORY-71 Create media.free queue
* [x] STORY-72 Create media.premium queue
* [x] STORY-73 Create watch.check queue
* [x] STORY-74 Create watch.notify queue
* [x] STORY-75 Create admin.tasks queue
* [x] STORY-76 Create maintenance queue
* [x] STORY-77 Create retry system
* [x] STORY-78 Create dead letter queue

---

## EPIC-9 SESSION ENGINE

* [x] STORY-80 Create session registry
* [x] STORY-81 Create session capability model
* [x] STORY-82 Create risk tier model
* [x] STORY-83 Create health scoring
* [x] STORY-84 Create session metrics
* [x] STORY-85 Create scheduler
* [x] STORY-86 Create session selector
* [x] STORY-87 Create cooldown manager

---

## EPIC-10 ENTITLEMENT ENGINE

* [ ] STORY-90 Create entitlement contract
* [ ] STORY-91 Create entitlement repository
* [ ] STORY-92 Implement can()
* [ ] STORY-93 Implement consume()
* [ ] STORY-94 Implement grant()
* [ ] STORY-95 Implement revoke()
* [ ] STORY-96 Implement plan evaluation

---

## EPIC-11 BILLING ENGINE

* [ ] STORY-100 Create payment provider contract
* [ ] STORY-101 Create Telegram Stars provider
* [ ] STORY-102 Create P2P payment provider
* [ ] STORY-103 Create manual approval flow
* [ ] STORY-104 Create subscription manager
* [ ] STORY-105 Create credit manager
* [ ] STORY-106 Create payment verification pipeline

---

## EPIC-12 WATCH ENGINE

* [x] STORY-110 Create watch contract
* [x] STORY-111 Create target registry
* [x] STORY-112 Create watcher registry
* [x] STORY-113 Create polling engine
* [x] STORY-114 Create activity scoring
* [x] STORY-115 Create dynamic scheduling
* [x] STORY-116 Detect new stories
* [x] STORY-117 Trigger notifications

---

## EPIC-13 NOTIFICATION ENGINE

* [x] STORY-120 Create notification contract
* [x] STORY-121 Create Telegram notifier
* [x] STORY-122 Create retry logic
* [x] STORY-123 Create delivery tracking
* [x] STORY-124 Create failure handling

---

## EPIC-14 ADMIN PLATFORM

* [ ] STORY-130 Create admin role system
* [ ] STORY-131 Create owner role
* [ ] STORY-132 Create admin role
* [ ] STORY-133 Create support role
* [ ] STORY-134 Create viewer role
* [ ] STORY-135 Create Telegram admin bot
* [ ] STORY-136 Create web admin panel
* [ ] STORY-137 User management
* [ ] STORY-138 Session management
* [ ] STORY-139 Payment management
* [ ] STORY-140 Watch management

---

## EPIC-15 SECURITY

* [ ] STORY-150 Create encryption service
* [ ] STORY-151 Create key management
* [ ] STORY-152 Create audit logging
* [ ] STORY-153 Create admin action logs
* [ ] STORY-154 Create secrets management

---

## EPIC-16 OBSERVABILITY

* [ ] STORY-160 Create metrics collector
* [ ] STORY-161 Create queue metrics
* [ ] STORY-162 Create provider metrics
* [ ] STORY-163 Create session metrics
* [ ] STORY-164 Create billing metrics
* [ ] STORY-165 Create health checks
* [ ] STORY-166 Create diagnostics endpoint

---

## EPIC-17 USER EXPERIENCE

* [ ] STORY-170 Create language manager
* [ ] STORY-171 Create English localization
* [ ] STORY-172 Create Russian localization
* [ ] STORY-173 Create Uzbek localization
* [ ] STORY-174 Create onboarding flow
* [ ] STORY-175 Create premium flow
* [ ] STORY-176 Create login flow
* [ ] STORY-177 Create error handling layer

---

## EPIC-18 DEPLOYMENT

* [ ] STORY-180 Create production config
* [ ] STORY-181 Create systemd services
* [ ] STORY-182 Create backup strategy
* [ ] STORY-183 Create restore strategy
* [ ] STORY-184 Create deployment scripts
* [ ] STORY-185 Create upgrade procedure

---

# IN PROGRESS

(empty)

---

# BLOCKED

(empty)

---

# DONE

* STORY-1 Create project structure
* STORY-2 Configure settings system
* STORY-3 Configure environment management
* STORY-4 Configure structured logging
* STORY-5 Configure SQLAlchemy
* STORY-6 Configure Alembic
* STORY-7 Create repository interfaces
* STORY-8 Create dependency container
* STORY-9 Bootstrap application
* STORY-10 Create users table
* STORY-11 Create sessions table
* STORY-12 Create targets table
* STORY-13 Create watches table
* STORY-14 Create jobs table
* STORY-15 Create payments table
* STORY-16 Create subscriptions table
* STORY-17 Create entitlements table
* STORY-18 Create notifications table
* STORY-19 Create provider registry table
* STORY-20 Integrate Telegram Bot API
* STORY-21 Integrate Telegram Userbot Client
* STORY-22 Create session storage abstraction
* STORY-23 Implement session encryption
* STORY-24 Implement login flow
* STORY-25 Implement logout flow
* STORY-26 Implement session restore
* STORY-27 Implement session validation
* STORY-30..37 Resolver engine (EPIC-4)
* STORY-40..44 Provider framework (EPIC-5)
* STORY-50..56 Story provider (EPIC-6)
* STORY-60 Temporary storage manager (partial EPIC-7)
* STORY-61..63 Storage lifecycle (EPIC-7)
* STORY-70..78 Queue system (EPIC-8)
* STORY-80..87 Session engine (EPIC-9)
* STORY-110..117 Watch engine (EPIC-12)

---

# CURRENT SPRINT RECOMMENDATION

Sprint-1

* STORY-1
* STORY-2
* STORY-3
* STORY-4
* STORY-5
* STORY-6
* STORY-7
* STORY-8
* STORY-9

Sprint Goal:

Foundation ready for implementation.

Exit Criteria:

Application boots successfully and repository layer is operational.

# ChatScope AI — System Architecture

## 1. High-Level Architecture

ChatScope AI follows a clean, layered architecture separating presentation, API transport, domain services, parsing/analytics/NLP engines, and relational persistence.

```text
[React + Vite SPA]
       │  HTTPS / REST JSON + Bearer JWT
       ▼
[FastAPI Application (app/main.py)]
  ├── Core Middleware (CORS, Centralized Exception Handlers, Security Headers)
  ├── API Routers (/api/v1/* and /api/*)
  │     ├── health.py         (Phase 1)
  │     ├── auth.py           (Phase 7 - scaffolded in Phase 1)
  │     ├── conversations.py  (Phase 2)
  │     ├── analysis.py       (Phase 3-4)
  │     ├── reports.py        (Phase 6)
  │     └── settings.py       (Phase 1 / 7)
  ├── Domain Engines
  │     ├── parser/           (Encoding, Format, Message, Participant, System, Normalizer)
  │     ├── analytics/        (General, Participant, Time, Categories, Response Times)
  │     ├── nlp/              (Sentiment, Emotion, Words, Emojis, Topics, AI Insights)
  │     └── reports/          (ReportLab PDF, pandas CSV, openpyxl XLSX)
  └── Persistence Layer (SQLAlchemy 2.0 + Alembic)
        └── PostgreSQL 16 (Users, Conversations, Participants, Messages, Analytics, Reports, UserSettings)
```

## 2. Database Schema

All conversation-scoped tables enforce foreign-key constraints with `ON DELETE CASCADE` and indexed lookup keys (`user_id`, `conversation_id`, `timestamp`, `participant_id`) so deleting a user or conversation removes all derived records atomically.

### Tables
- `users`: `id`, `username` (unique), `email` (unique), `hashed_password`, `created_at`
- `user_settings`: `id`, `user_id` (FK -> users, unique), `default_inactivity_minutes`, `allow_external_ai`, `custom_stopwords_json`, `preferred_date_order`, `updated_at`
- `conversations`: `id`, `user_id` (FK -> users), `title`, `original_filename`, `encoding`, `detected_format`, `parser_confidence`, `uploaded_at`, `first_message_at`, `last_message_at`, `total_messages`, `processing_status`
- `participants`: `id`, `conversation_id` (FK -> conversations), `display_name`, `total_messages`, `total_words`
- `messages`: `id`, `conversation_id` (FK -> conversations), `participant_id` (FK -> participants, nullable for system messages), `timestamp`, `content`, `message_type`, `is_system_message`, `word_count`, `character_count`, `sentiment`, `emotion`, `category`
- `analytics`: `id`, `conversation_id` (FK -> conversations), `analytics_type`, `result_json`, `generated_at`
- `reports`: `id`, `conversation_id` (FK -> conversations), `report_type`, `file_path`, `generated_at`

## 3. Security & Privacy Architecture
- Passwords hashed with `bcrypt`.
- Stateless JWT bearer tokens validated via `python-jose`.
- Strict owner-level authorization checks on all conversation, analysis, and report queries.
- Safe upload handling: `.txt` extension + UTF-8/UTF-16 decoding validation, size caps (`MAX_UPLOAD_SIZE_MB`), UUID-isolated storage filenames, automatic cleanup, and zero execution of uploaded text.
- No private conversation payloads written to application logs.

# Changelog

All notable changes to FileMates are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/), versions follow
[SemVer](https://semver.org/) (0.x = early project, interfaces may still change).
Maintained automatically by release-please from Conventional Commits.

## [0.8.1](https://github.com/CompassFW/FileMates/compare/v0.8.0...v0.8.1) (2026-12-19)


### Bug Fixes

* **fetch:** recognise filed documents that were moved into a subfolder ([d60458c](https://github.com/CompassFW/FileMates/commit/d60458c5b10af56db6d2e1b087ac0b657e0fa826))

## [0.8.0](https://github.com/CompassFW/FileMates/compare/v0.7.0...v0.8.0) (2026-12-16)


### Features

* **reminders:** weekly cleanup of checked-off reminders ([f2e7928](https://github.com/CompassFW/FileMates/commit/f2e79286ed68ed39e1a9a89fa550759246d52d58))

## [0.7.0](https://github.com/CompassFW/FileMates/compare/v0.6.2...v0.7.0) (2026-12-16)


### Features

* **fetch:** remember filed mails and survive dropped mail connections ([148bf4b](https://github.com/CompassFW/FileMates/commit/148bf4bb475c2ca4532e0f1f6c4e8257dcef8735))

## [0.6.2](https://github.com/CompassFW/FileMates/compare/v0.6.1...v0.6.2) (2026-12-16)


### Bug Fixes

* **reminders:** read the list in bulk and never re-create a checked-off to-do ([4789851](https://github.com/CompassFW/FileMates/commit/4789851b047519444b92aa432dc4a667356d7289))
* **reminders:** tolerate reminders without notes when listing ([9487afc](https://github.com/CompassFW/FileMates/commit/9487afc12097cd8da3c32c8763de8f6c42cc3fb7))

## [0.6.1](https://github.com/CompassFW/FileMates/compare/v0.6.0...v0.6.1) (2026-08-31)


### Bug Fixes

* **skill:** verify the inbox scan against the INBOX counter ([b225851](https://github.com/CompassFW/FileMates/commit/b225851715f8bc60e9e797d2438a23170bc010b8))

## [0.6.0](https://github.com/CompassFW/FileMates/compare/v0.5.1...v0.6.0) (2026-08-31)


### Features

* **tools:** move-files — verified moves as a tool, not as improvised shell ([b6b540f](https://github.com/CompassFW/FileMates/commit/b6b540fb5cf715e7ac20f0825ef7170576832b9e))

## [0.5.1](https://github.com/CompassFW/FileMates/compare/v0.5.0...v0.5.1) (2026-08-16)


### Bug Fixes

* **downloader:** let the document heading decide Rechnung vs Beleg ([98e1c08](https://github.com/CompassFW/FileMates/commit/98e1c0843e126fb50b1d5016fbadc00448c5daef))

## [0.5.0](https://github.com/CompassFW/FileMates/compare/v0.4.0...v0.5.0) (2026-08-10)


### Features

* **downloader:** derive Rechnung/Beleg per attachment via --name-type auto ([dca6819](https://github.com/CompassFW/FileMates/commit/dca6819e107cdeff566bd9d647ca9e4efb4f4a9d))


### Bug Fixes

* **ci:** pin ruff and write the lint rule set down ([e115c70](https://github.com/CompassFW/FileMates/commit/e115c707845fac7f740ffb87ad3fd925f7e6fe0e))

## [0.4.0](https://github.com/CompassFW/FileMates/compare/v0.3.2...v0.4.0) (2026-07-11)


### Features

* **fetch-attachments:** --gmail-id selector (X-GM-MSGID) for one-mail fetch ([57c6916](https://github.com/CompassFW/FileMates/commit/57c6916877470f33963b036556faee3511f60e15))
* **reminder-helper:** deterministic waiting-list matcher (match-waiting) ([6f75ab0](https://github.com/CompassFW/FileMates/commit/6f75ab002a2be6e3ccdf3a479438658c06020295))

## [0.3.2](https://github.com/CompassFW/FileMates/compare/v0.3.1...v0.3.2) (2026-06-29)


### Bug Fixes

* **downloader:** only Markdown headings delimit delete-rules sections ([a58fe1a](https://github.com/CompassFW/FileMates/commit/a58fe1ab882909b7a1376546abf748603b34c34a))

## [0.3.1](https://github.com/CompassFW/FileMates/compare/v0.3.0...v0.3.1) (2026-06-17)


### Bug Fixes

* name-independent de-dup so a re-processed attachment never duplicates on a renamed run ([a9edddb](https://github.com/CompassFW/FileMates/commit/a9edddb7c5268e703e2958ea4cbb82a6c2b18db5))

## [0.3.0](https://github.com/CompassFW/FileMates/compare/v0.2.0...v0.3.0) (2026-06-17)


### Features

* --attachment selector to file multi-document mails one doc at a time ([654d4de](https://github.com/CompassFW/FileMates/commit/654d4def650c3f0fe4cf3bb46d32ce98b9aabd48))
* calendar invitations are never a to-do; trash only after the event ([8c17d1c](https://github.com/CompassFW/FileMates/commit/8c17d1c724032938162056453cf925e42593779c))
* create --json — pass reminder candidates inline, no temp file ([744b820](https://github.com/CompassFW/FileMates/commit/744b820ea86ac6eb8760777b93f7bf12637df6ac))


### Bug Fixes

* clean usage errors for create --json + full-flag enforcement on subparsers ([e42ff0e](https://github.com/CompassFW/FileMates/commit/e42ff0e5707ed4631b550a5ca063821185fbcbbd))
* close pre-release review findings (--attachment keep-guarantee, --json element guard) ([32dfa41](https://github.com/CompassFW/FileMates/commit/32dfa413c3bd87bdb34d7577fc2d36d15c210c88))
* dedup reminders on the stable gmail-id, not just the LLM topic ([357576e](https://github.com/CompassFW/FileMates/commit/357576e0ea4fee321d3f841a42f475f12d4e2321))

## [0.2.0](https://github.com/CompassFW/FileMates/compare/v0.1.0...v0.2.0) (2026-06-10)


### Features

* waiting list for long-running cases (skip instead of re-asking) ([8cebc62](https://github.com/CompassFW/FileMates/commit/8cebc62a7899c64cb1e81c21b73cc4139141a869))

## 0.1.0 (2026-06-09)

Initial public release.

### Features

* IMAP attachment pipeline: download → rename (configurable scheme) → file → **verify on disk**, with byte/OCR-stable dedup and a quarantine for encrypted PDFs
* Month-subfolder filing via folder placeholders `<YYYY>` / `<MM>` / `<MM_Monat>` (resolved per attachment from the document date — never guessed)
* Naming overrides `--name-sender` / `--name-type` (real vendor + document type when mail arrives via a payment processor)
* Reminder helper for Apple Reminders: tested create/dedup/react core (task-level dedup, never an invented deadline, exactly-one-mail sort contract)
* Scheduled/unattended runs with a catch-up gate (`check-catchup` / `record-run`) so a slot slept through is caught up, never silently skipped
* Deletion safety model: "delete" always means the recoverable Trash, protected senders are never deleted, permanent expunge requires an explicit `--force-expunge`
* OCR text layer for scanned PDFs (Apple Vision on macOS, ocrmypdf on Linux)

VERSION baseline `0.1.0`; tagged on the initial-release commit.

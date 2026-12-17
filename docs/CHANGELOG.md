# Changelog

## 2026-12-14

- Added singleton configurable `SchoolProfile` and public school API.
- Added teacher assignment and bulk results APIs and React results grid.
- Added unified authentication, protected role routing, and class report screens.
- Added term publication, parent dashboard APIs, PDF report cards, admissions conversion, password reset/change, SMS, audit log, and fee M-Pesa callback foundations.

## Decisions

- The school installation is configured through `SchoolProfile`; legacy Greenfield values remain only as fallback seed data.
- Legacy portal tokens migrate to `school_token`.

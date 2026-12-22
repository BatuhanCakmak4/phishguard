# Panel API used by the browser extension

Version 1. The extension sends two things to the panel that the company runs on its own server:
**reports** (one email, sent because an employee pressed the button) and **counts** (numbers per day, no email content).

## Common rules

- Base address: `panelUrl` from the settings that the administrator distributes, e.g. `https://phishguard.firma.com`.
  HTTPS only; `http://localhost` and `http://127.0.0.1` are accepted for trying it out.
- Every request carries `Authorization: Bearer <panelKey>`. The key is the same for all employees and can only
  **send**: it cannot read, change or delete anything in the panel.
- Bodies are JSON (`Content-Type: application/json`), at most 1 MB.
- `/api/v1/*` answers cross-origin requests from any origin and never uses cookies, so send with
  `credentials: "omit"`. The extension therefore needs no host permission, only `connect-src` in its own CSP.
- Unknown fields are ignored, so either side can be updated first.

| Status | Meaning | What the extension should do |
|---|---|---|
| 200, 201 | Stored (200: it was already there) | Done |
| 401 | Key missing, wrong or revoked | Do not retry; say that the settings must be checked |
| 413, 422 | Too large or malformed | Do not retry |
| 429 | Too many requests, see `Retry-After` (seconds) | Retry later |
| 5xx, network error | Panel unreachable | Keep the request and retry later |

## `GET /api/v1/ping`

Checks address and key. Answers `200 {"status": "ok", "api": 1}`.

## `POST /api/v1/reports`

```json
{
  "id": "7b0c8f0e-6f0f-4a52-9a53-0c4c4b7f5b0e",
  "reporter": "ayse@firma.com",
  "note": "Bu siparişi biz vermedik.",
  "source": "gmail",
  "extension_version": "1.7.0",
  "email": {
    "subject": "Fatura",
    "from": "\"Muhasebe\" <muhasebe@example.net>",
    "body": "visible text of the message",
    "links": [{"url": "https://example.net/giris", "text": "Faturayı aç"}],
    "attachments": ["fatura.pdf.html"],
    "headers": {"reply-to": ["x@example.org"], "message-id": ["<1@example.net>"]}
  },
  "assessment": {
    "score": 12.5,
    "category": "Legitimate",
    "reasons": [{"module": "url", "code": "no_https", "severity": "low", "title": "…", "detail": "…"}]
  }
}
```

| Field | Rule |
|---|---|
| `id` | UUID made by the extension when the button is pressed. The same `id` on a retry is stored once. Required. |
| `reporter` | Address of the mailbox the page shows, or `""`. Up to 320 characters. The panel shows it as "not verified". |
| `note` | Optional text from the employee, up to 1,000 characters. |
| `source` | `gmail` or `outlook`. Required. |
| `email.subject`, `email.from` | Up to 1,000 characters each. |
| `email.body` | Plain text, **never HTML**, up to 100,000 characters. Cut it before sending. |
| `email.links` | Up to 200; `url` up to 4,000 and `text` up to 500 characters. `text` may be `null`. |
| `email.attachments` | File names only, up to 50, each up to 300 characters. |
| `email.headers` | What the extension already has, lower-case names, `{name: [values]}`. Up to 60 names, 50 values each, 4,000 characters a value. |
| `assessment` | The extension's own result, or `null` when the message was not checked. `score` is 0–100 or `null`. |
| `assessment.category` | `Legitimate`, `Suspicious`, `Phishing` or `Unknown`. |
| `assessment.reasons` | Up to 60. `severity` is `high`, `medium`, `low` or `info`. `title` and `detail` in Turkish, as the engine makes them. |

Answers `201 {"id": "…", "received_at": "2026-12-22T16:40:00+00:00"}`.

When the email was a phishing drill of the company, the answer also has `"drill": true`. The extension can then tell the
employee that they noticed a drill. The panel recognises a drill by the link in it, so `email.links` must hold the full
address as it stands in the email (an Outlook Safe Links wrapper is understood). The extension must not mark drill emails by itself:
that would give the drill away. See [DRILLS.md](DRILLS.md).

## `POST /api/v1/counts`

```json
{
  "days": [
    {
      "day": "2026-12-22",
      "batch": "0d1f7e0a-53a0-4c0e-8f0c-6c2d5b1c7a11",
      "checked": 41,
      "phishing": 2,
      "suspicious": 3,
      "unknown": 1,
      "false_alarms": 1,
      "methods": {"brand_lookalike": 2, "no_https": 1}
    }
  ]
}
```

- Each entry holds the **totals so far** for one day in one browser, not the change since the last request.
  Sending it again replaces the earlier entry with the same `day` and `batch`, so a lost answer never counts twice.
- `batch` is a **new random UUID for every day**. Days of one employee cannot be connected, and nothing in the request
  names the employee. Do not send the address, an installation id or anything from an email.
- `day` is the local date. Up to 31 entries a request; days older than 31 days or in the future are ignored.
- `phishing`, `suspicious` and `unknown` are parts of `checked`. A message marked as a false alarm counts in
  `false_alarms` and no longer in `phishing` or `suspicious`.
- `methods`: reason `code` → number of risky (`phishing` or `suspicious`) messages it appeared in. Codes only
  (`a-z`, `0-9`, `_`, up to 40 characters, up to 60 codes), never titles or details, because those can quote the email.

Answers `200 {"stored": 1}`.

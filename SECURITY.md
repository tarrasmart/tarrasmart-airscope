# Security Policy

This repository is provided as an open-source demo. It may process and store potentially sensitive text or event data when run. Follow these guidelines before using in production or publishing real data:

- Do NOT run this demo with production PII or secrets.
- Exports and the local SQLite DB may contain raw event text; remove or rotate sensitive data before sharing the repository.
- By default, external webhooks are disabled. To enable webhooks, set the `WEBHOOK_WHITELIST` environment variable to a comma-separated list of allowed hostnames (e.g. `example.com,hooks.example.net`). Only hostnames in the whitelist will receive POSTs from the alerts engine.
- If you discover a security vulnerability, please open an issue or contact the maintainers.

Responsible disclosure: include steps to reproduce, affected versions, and a suggested mitigation. Avoid posting sensitive data in public issues.

## Security contact

If you discover a vulnerability, contact the maintainers securely. Recommended contact flow:

- Use the contact form at: https://tarrasmart.com/contact
- If you prefer PGP, include a PGP-encrypted message to the maintainer's public key (when available).

Set `SECURITY_CONTACT` in this file before publishing if you need to list an alternate secure mailbox.

## Data retention & PII handling

- This demo stores raw events in a local SQLite database and may write CSV exports to `exports/`.
- Before publishing or running with real data, delete or sanitize any production PII from the DB and exports.
- Consider adding retention policies in production (e.g., automatic purge older than N days) and logging access to exports.

## Webhook guidance

- Webhooks are only sent to hosts listed in `WEBHOOK_WHITELIST` environment variable.
- For production, consider adding a verification handshake (HMAC or challenge-response) and rate-limiting for webhooks.


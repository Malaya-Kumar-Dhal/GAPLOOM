# Deployment preparation

The service accepts `PORT` and `GAPLOOM_HOST` environment variables; `Procfile` provides a basic process command. The default bind is `127.0.0.1:8765`. A publicly exposed deployment must add authenticated access, TLS, rate limits, CSRF protection, durable database and evidence storage, upload scanning, backups, and a privacy assessment. The current app has no user accounts and must remain behind a trusted access control layer. No public deployment was performed.

# DEPLOYMENT

No live deployment. Use Compose locally for the full topology. Render free services do not include persistent background workers. See https://render.com/docs/free before budgeting. The diagram is a proposed deployment.
```mermaid
graph LR
 HTTPS --> Proxy --> SPA
 Proxy --> ASGI --> PostGIS
 ASGI --> Redis --> Workers
 Beat --> Redis
 Workers --> PostGIS
```
Use same-origin proxying for API and WebSocket upgrades. Set PRODUCTION=1, SECRET_KEY, HOSTS, DB_HOST, DB_PASSWORD, REDIS_URL, SMTP_HOST, SMTP_USER and SMTP_PASSWORD. Terminate TLS at a trusted proxy that overwrites forwarded protocol headers. Configure managed database role and database bridge, enable PostGIS and backups, test restores, run migrations and collectstatic before starting replicas. Run one Beat scheduler. Require CI and smoke-test accounts, matching, expiry, confirmation, reconnect and persistence before exposing traffic.

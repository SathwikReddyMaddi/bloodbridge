# TESTING

From the repository root run .venv/Scripts/python -m pytest backend --cov=bridge. Run npm test and npm run build in frontend. On Windows install Edge and initialize backend/local.sqlite3 before running npx playwright test. The browser configuration starts dedicated servers on ports 8011 and 5191. Integration tests use PostgreSQL when DB_HOST and DB_PASSWORD are set. Use a dedicated test role permitted to create test databases.

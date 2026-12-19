# ARCHITECTURE

React Router handles navigation. Query caches API reads in memory. Django owns all mutations. Keeping a single deployable Python package allows the API and workers to share transaction rules. Separate modules isolate persistence, transitions and tasks.
```mermaid
graph LR
 Browser --> Nginx --> Django
 Django --> PostgreSQL
 Django --> Redis --> Celery
 Celery --> PostgreSQL
 Celery --> Channels --> Browser
```

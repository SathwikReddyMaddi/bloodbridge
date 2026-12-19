# MATCHING ALGORITHM

Exact group matching only. PostGIS uses ST_DWithin for index candidates and ST_Distance for donor radius. SQLite scans candidates in Python for local testing. Expansion proceeds at five-minute intervals through 5, 10, 25 and 50 km. Each active case is locked while matching. Large candidate sets could hold this lock too long.
```mermaid
sequenceDiagram
 Worker->>DB: Lock active case
 Worker->>DB: Spatial and group filter
 Worker->>Worker: Screen candidates
 Worker->>DB: Persist matches and notices
```
```mermaid
sequenceDiagram
 Donor->>API: Accept
 API->>DB: Lock case then donor
 API->>API: Recheck rules and capacity
 API->>DB: Update match and notify owner
```

# DATABASE DESIGN

Migration 0001 creates relational records. Migration 0002 indexes donor geography on PostgreSQL. A match holds the response lifecycle and confirmation date. User IDs remain internal to public summaries. Retention and deletion need review before live use.
```mermaid
erDiagram
 USER ||--o| DONOR : activates
 USER ||--o{ NEED : owns
 DONOR ||--o{ MATCH : receives
 NEED ||--o{ MATCH : generates
 USER ||--o{ NOTICE : receives
 NEED ||--o{ EVENT : records
 NEED ||--o{ REPORT : attracts
```

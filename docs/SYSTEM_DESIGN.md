# SYSTEM DESIGN

The database is authoritative. A committed request retains a due scan time even if task publication fails.
```mermaid
graph TD
 API --> Services --> ORM
 Tasks --> Services
 Services --> Notice --> Delivery
```
```mermaid
sequenceDiagram
 Requester->>API: Submit case
 API->>DB: Insert case and event
 DB-->>API: Commit
 API->>Worker: Schedule search
```
```mermaid
stateDiagram-v2
 Open --> Matching
 Matching --> Partial
 Matching --> Fulfilled
 Partial --> Fulfilled
 Matching --> Cancelled
 Matching --> Expired
 Partial --> Cancelled
 Partial --> Expired
 Open --> Cancelled
 Open --> Expired
```

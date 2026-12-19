# CACHING STRATEGY

Only aggregate counts are cached under bridge:stats for 30 seconds. Case events invalidate after commit. Availability changes may lag by the TTL. Redis read/write failures in statistics fall back to database reads. DRF throttles also use the default cache, so a Redis outage can still affect API availability.
```mermaid
graph LR
 API --> Cache
 Cache -->|miss| SQL --> Cache
 Cache -->|hit| Response
```

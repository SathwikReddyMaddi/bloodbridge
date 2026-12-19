# QUEUE ARCHITECTURE

Critical has dedicated worker capacity. Other queues share a worker. Beat checks due scans and unsent notices every minute. A duplicate scan rechecks the due timestamp. WebSocket messages trigger refetch so duplicate wakeups are harmless. No guarantee of bounded wait under saturation.
```mermaid
graph LR
 Beat --> Maintenance --> Scan
 API --> Scan
 Scan --> Critical
 Scan --> Urgent
 Scan --> Standard
 Critical --> Notifications
 Urgent --> Notifications
 Standard --> Notifications
```

# AUTHENTICATION

Fetch public data first to establish CSRF. Axios mirrors csrftoken to X-CSRFToken. The refresh cookie is scoped to /api/v1/auth/. Access tokens live in memory for five minutes. A registration code lets the email owner choose the initial password. Local email goes to the server console.
```mermaid
sequenceDiagram
 Browser->>Django: Login with CSRF
 Django-->>Browser: Access JWT and HttpOnly cookie
 Browser->>Django: Bearer access
 Browser->>Django: Refresh cookie and CSRF
 Django-->>Browser: New token pair
```

# API REFERENCE

Use /api/v1/ and trailing slashes. Read bridge/api.py for exact fields. Swagger at /docs/ has limited schema inference for function views.
- GET public/, health/live/, health/ready/
- POST auth/{register,verify-email,login,refresh,logout,forgot-password,reset-password}/
- GET dashboard/ for current profile, eligibility, owned requests, matches and notices
- POST or PATCH donors/profile/
- GET or POST requests/
- POST requests/{uuid}/respond/ with response Accept or Decline
- POST requests/{uuid}/withdraw/ or cancel/
- POST requests/{uuid}/confirm-donation/ with match ID
- POST requests/{uuid}/report/ with reason
- POST notifications/read-all/

Invalid data typically returns 400. Unauthenticated access returns 401. Ownership failures return 403 and unavailable actions may return 409.

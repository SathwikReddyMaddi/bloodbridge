# SECURITY

Synthetic use only. Keep development services loopback-only. Never publish .env, database files or console mail. Use separate secrets and TLS in hosted environments. Restrict admin access. Confirmations are owner attestations. Audit rows are read-only in admin but database operators can modify them. Before exposure add abuse and recovery testing, stronger password policy, retention controls, verification throttles and an independent review.

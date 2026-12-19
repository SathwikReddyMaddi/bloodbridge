# INTERVIEW GUIDE

## Explain the design
- Why a monolith? Request changes, matches and audit entries commit together with one database transaction.
- Why rotate refresh tokens? The client can renew a short-lived access token and the old refresh token is blacklisted. Parallel refresh remains a race to investigate.
- What is cached? Counts can tolerate short staleness. Acceptance reads the database.
- How does distance scale? A GiST expression index narrows candidates before travel-radius comparisons. Verify with a query plan.
- What happens on simultaneous acceptance? PostgreSQL locks the case and donor. A conditional unique constraint backs up the donor lock. SQLite tests cannot establish concurrent correctness.
- Why separate queues? Critical traffic has reserved capacity while other work can progress.
- What if publication fails? A scheduled sweep can recover persisted due work. Monitor oldest due age and unsent notices.
- How would you scale? Add stateless API replicas, keep one scheduler, tune worker concurrency and batch eligibility queries after profiling.

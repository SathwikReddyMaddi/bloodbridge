# PERFORMANCE

No verified production measurements. For a repeatable baseline warm the API with ten requests then collect 500 GET samples at concurrency ten against the seeded Compose stack. Report p50 and p95 separately for public and authenticated reads. Record cold start, machine, database size, cache hit rate and errors. Inspect candidate query plans with EXPLAIN ANALYZE on a synthetic dataset before increasing radius.

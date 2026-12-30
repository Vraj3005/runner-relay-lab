# Runner Relay Lab
Manual, bounded integration test of optimistic concurrency on two GitHub Actions jobs.
Only artificial integer quotes, sample positions and test metadata are used.
No private code, external market connection, accounts, or orders.

Run offline with `python3 -B test_relay.py -v`. Dispatch the workflow from main to create
an isolated lab branch per attempt. The incoming job samples a deterministic clock
while waiting for ownership. The outgoing job offers a frozen checkpoint after
480 events. The incoming job claims it using the file revision, rejects conflicting
quotes, deduplicates overlap, and replays through event 1200. The outgoing job
deliberately attempts a stale write, which must be rejected. Compare both results
with an uninterrupted reference. The lab branch retains the artificial trace.

This tests synthetic sequence handling and buffered exits, not lossless transport,
real fill latency, failover availability or continuous operation. File revisions
are cooperative coordination for a test, not a production database or security boundary.

The separate optional overlap workflow samples public EURUSD quotes for 45 seconds
on two runners, passing timestamps and fingerprints to a comparison job. It prints
aggregate agreement only. A successful job means the comparison ran, not that
the streams were identical. No keys, trading logic or orders are used.

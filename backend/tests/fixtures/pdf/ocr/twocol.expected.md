# Incident Review: Card Charge Timeouts

27 May 2026 · billing team

## Summary

Between 08:01 and 08:40 UTC about 4% of card charges failed. The payment worker waited the full 30 second issuer timeout and then retried, which doubled the load on the gateway and triggered rate limiting with code PL-2002.

## Timeline

08:01 first timeout alerts. 08:12 the worker queue passed 2,000 jobs. 08:20 the on-call engineer paused the retry loop. 08:40 the gateway recovered and the queue drained by 09:05.

## Root cause

The worker retired timed out charges immediately and without jitter. Each retry used a new idempotency key, so the gateway could not detect duplicates and two customers were charged twice.

## Fixes

## Follow up

Retries now wait with exponential backoff starting at 2 seconds. The idempotency key is kept across retries. Health checks are excluded from the rate limiter so monitors stay green during load.

Add an alert when the retry rate passes 5% of charges. Review the 30 second timeout with the gateway vendor.
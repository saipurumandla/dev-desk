# How a payment flows

The API puts a charge job on the queue. The payment worker takes it, calls the Paylane
gateway with an idempotency key, and writes the result to the ledger. On a timeout the
worker retries with backoff and the same idempotency key, so a card is never charged
twice. The ledger keeps balances in cents and rounds half up.

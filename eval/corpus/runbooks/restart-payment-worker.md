# Runbook: restart the payment worker

The payment worker charges cards from the job queue. Restart it when the queue grows
for more than 10 minutes or when it stops writing logs.

## Steps

1. Check the queue depth on the billing dashboard. Above 2,000 jobs, page the on-call.
2. Pause the retry loop: `billing-ctl retries pause`.
3. Restart with `systemctl restart payment-worker` on both worker hosts, one at a time.
4. Watch the logs for "worker ready" and a falling queue.
5. Resume retries with `billing-ctl retries resume`.

Never restart both hosts at once, charges in flight are lost.

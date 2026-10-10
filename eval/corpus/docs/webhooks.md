# Webhooks

The billing service sends webhooks for charge.succeeded, charge.failed and
refund.created. Each request is signed: the X-Billing-Signature header holds an
HMAC-SHA256 of the raw body with the endpoint secret.

A webhook that does not get a 2xx answer within 10 seconds is retried with exponential
backoff: after 1, 5 and 30 minutes, then every 2 hours for a day.

Rotate an endpoint secret from Settings > Webhooks; the old secret stays valid for 24 hours.

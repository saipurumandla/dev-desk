## Paylane Gateway: Error Codes

Version 4.2 of the merchant API. Every failed charge returns one of the codes below in the error.code field.

### 1. Charge errors


<table border=1 style='margin: auto; word-wrap: break-word;'><tr><td style='text-align: center; word-wrap: break-word;'>Code</td><td style='text-align: center; word-wrap: break-word;'>Meaning</td><td style='text-align: center; word-wrap: break-word;'>Retry</td></tr><tr><td style='text-align: center; word-wrap: break-word;'>PL-1001</td><td style='text-align: center; word-wrap: break-word;'>Card declined by the issuer</td><td style='text-align: center; word-wrap: break-word;'>No</td></tr><tr><td style='text-align: center; word-wrap: break-word;'>PL-1004</td><td style='text-align: center; word-wrap: break-word;'>Issuer did not answer within 30 seconds</td><td style='text-align: center; word-wrap: break-word;'>Yes, after 2 seconds</td></tr><tr><td style='text-align: center; word-wrap: break-word;'>PL-1010</td><td style='text-align: center; word-wrap: break-word;'>Duplicate charge for the same idempotency key</td><td style='text-align: center; word-wrap: break-word;'>No</td></tr><tr><td style='text-align: center; word-wrap: break-word;'>PL-2002</td><td style='text-align: center; word-wrap: break-word;'>Gateway overloaded, rate limit reached</td><td style='text-align: center; word-wrap: break-word;'>Yes, use Retry-After</td></tr></table>

### 2. Webhook errors

Webhooks are signed with HMAC-SHA256. A request whose signature does not match is answered with PL-3001 and dropped. The gateway retries a failed webhook 5 times over 30 minutes.
## Paylane Gateway: Error Codes

Version 4.2 of the merchant API. Every failed charge returns one of the codes below in the error.code field.

### 1. Charge errors


| Code | Meaning | Retry |
|---|---|---|
| PL-1001 | Card declined by the issuer | No |
| PL-1004 | Issuer did not answer within 30 seconds | Yes, after 2 seconds |
| PL-1010 | Duplicate charge for the same idempotency key | No |
| PL-2002 | Gateway overloaded, rate limit reached | Yes, use Retry-After |

### 2. Webhook errors

Webhooks are signed with HMAC-SHA256. A request whose signature does not match is answered with PL-3001 and dropped. The gateway retries a failed webhook 5 times over 30 minutes.
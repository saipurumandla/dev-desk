# Rate limits

The public API allows 60 requests per client in a sliding window of 60 seconds. Above
that it answers 429 with a Retry-After header.

Health checks (GET /health and GET /health/ready) are not counted, so uptime monitors
keep working during load. Internal services use their own API key, which has a limit of
600 requests per minute.

Raise a limit with the RATE_LIMIT_REQUESTS and RATE_LIMIT_WINDOW settings.

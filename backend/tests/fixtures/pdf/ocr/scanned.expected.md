## RUNBOOK: Rotate the API keys

Do this every 90 days or when a key leaks.

1. Create a new key in the admin console under Settings > Keys.

2. Add the new key to the vault as BILLING_API_KEY_NEXT.

3. Deploy the API with both keys allowed.

4. Switch clients to the new key and wait one hour.

5. Revoke the old key and remove it from the vault.

Owner: platform team. Last checked 2026-05-12.
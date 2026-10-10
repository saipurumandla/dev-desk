# Runbook: rotate the API keys

Do this every 90 days, or at once when a key leaks.

## Steps

1. Create a new key in the admin console under Settings > Keys.
2. Store it in the vault as BILLING_API_KEY_NEXT.
3. Deploy the API with both keys allowed.
4. Move clients to the new key and wait one hour.
5. Revoke the old key and delete it from the vault.

## If a key leaked

Revoke it first, then follow the steps. Check the audit log for calls made with the
leaked key in the last 30 days and tell security on the #sec-incidents channel.

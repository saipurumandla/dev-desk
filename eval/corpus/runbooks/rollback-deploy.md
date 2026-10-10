# Runbook: roll back a deploy

Roll back when error rates double within 30 minutes of a deploy.

1. Find the last good release tag in the deploy log.
2. Run `deployctl rollback billing --to <tag>`. It takes about 4 minutes.
3. Database migrations are not rolled back. If the bad release had a migration, ask the
   database owner before rolling back.
4. Post the rollback in #deploys with the reason.

# GEMS Sept 5 Registration Watcher

Checks https://colleges.claremont.edu/ccms/gems/ every 5 minutes via GitHub
Actions and sends a push notification (through ntfy.sh, free, no account
needed) the moment the "September 5th SESSION REGISTRATION LINK" text turns
into an actual link.

## Notes

- GitHub disables scheduled workflows after 60 days with no repo activity -
  not a concern for a 3-week window, just worth knowing if you reuse this.
- Scheduled runs can occasionally be delayed a few minutes during high
  GitHub load - this isn't a guaranteed real-time trigger, just close to it.
- If the site's wording changes entirely, the script sends a one-time
  "needs attention" alert instead of failing silently.

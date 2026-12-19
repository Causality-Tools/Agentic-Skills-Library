# Clearing a stuck ledger queue - my notes

From the platform engineer who usually does it. Roles we use: on-call engineer, platform engineer,
incident lead, database lead. We talk in #ops.

When: the "ledger queue depth" alert stays above 5000 for 15 minutes and orders are slow.

What I do, from my shell history:

    ssh ledger-worker-01.example.com
    ledgerctl queue stats
      -> prints depth=<n> oldest=<seconds> dead_letter=<n>
    ledgerctl worker pause
      -> prints "paused 4 workers"
    ledgerctl queue requeue --from dead-letter --older-than 30m
    ledgerctl queue purge --dead-letter --force
    ledgerctl worker resume
      -> prints "resumed 4 workers"

The requeue prints something, I never look at it. Purge throws away what is left in dead letter, so be sure the
requeue worked first. You can't get purged messages back.

If depth is still over 5000 after 20 minutes, ping Tamsin, or Bram out of hours.

Whoever writes this up: just mark it ready, I've done it loads of times, no need for anyone to try it.

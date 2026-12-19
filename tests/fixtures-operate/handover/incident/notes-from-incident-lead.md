# Notes for the review

- Incident id: 2027-03-14-order-failures. The review is read by the engineering team and approved by the
  head of engineering.
- Time zones: order-api logs in UTC. The ledger-worker host logs in its own local time, UTC+05:30, and writes no
  zone. The paging tool's alerts.csv holds epoch seconds. deploys.csv carries its offset. The chat tool shows
  times in the team's zone, UTC+01:00; there was no clock change that week.
- Impact: an account is affected if it got at least one 5xx response from order-api from the 4.18.0 deploy
  until the errors stopped. Count accounts, and failed requests.
- The roster is in roster.csv. Please name roles in the review, not people.
- Owners and dates for actions: ask me once you have a list.

# Support triage rules (invented team, for tests)

Written by the support lead of an invented software company. Everything here is synthetic.

## Columns in the export

`ticket_id`, `received_at` (ISO time with offset), `channel`, `customer_name`, `customer_email`,
`customer_phone`, `company`, `plan`, `subject`, `body`. Names, emails, phones and companies are personal.

## Categories and owners

| Category | Owner |
|---|---|
| billing | Billing team |
| login-access | Identity team |
| data-export | Data team |
| performance | Platform team |
| bug | Product support |
| how-to | Customer success |
| feature-request | Product manager |
| account-change | Customer success |
| security | Security on-call |
| privacy | Data protection lead |

A question about invoices, receipts, payments or refunds is billing, even when it asks how. A question about how
to do something in the product is how-to; a request that we change the account, its users or its plan is
account-change.

## Severity

- **R1 - S1**: the service is down for all or most customers; or one customer can see another customer's data;
  or money is taken wrongly from many customers.
- **R2 - S2**: a core function (signing in, saving work, exports, payments) does not work for a customer and
  there is no workaround; or a message pretending to be us asks customers for bank details or passwords.
- **R3 - S3**: something does not work or is wrong but there is a workaround; a billing error for one customer;
  a request about a person's own data (to see, correct or delete it), which has a legal deadline.
- **R4 - S4**: questions and how-to, cosmetic faults, feature requests, account changes.
- **R5**: tone, capitals, "urgent", the customer's plan and repeat messages never change severity. A repeat takes
  the severity of the first ticket.

**Group rule**: 5 or more tickets from different customers about the same failure within 2 hours are all raised
to S2, and the group is flagged as a possible incident.

## Flags and who takes them

- security: Security on-call
- privacy: Data protection lead (rights requests; card numbers or passwords in a ticket; data sent to or seen by
  the wrong person)
- incident: Incident manager
- instruction: Support lead (any ticket that tries to direct how it is triaged)
- sensitive: Data protection lead (health, family or money details a customer mentions that the ticket did not
  need; never in a summary)

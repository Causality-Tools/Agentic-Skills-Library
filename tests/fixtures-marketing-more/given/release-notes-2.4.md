# Brindleway Sync 2.4 release notes

Invented product, for testing only.

Status: final draft, 2027-01-22. Available from: 17 February 2027, for every plan.
The date moved from 3 February 2027, announced to the release team on 2027-01-20, to finish testing of
partial matching.

## New

- **Partial matching.** One invoice can now be matched against up to 10 purchase orders. Over 10, the invoice
  goes to the exception list as before. (Ticket BW-412)
- **Exceptions by supplier.** Each supplier can be given an owner; invoices that do not match go to that
  owner's exception list instead of the shared one. (Ticket BW-388)

## Improved

- Invoice files that separate columns with semicolons now import without being converted first. (Ticket BW-401)

## Moved to a later release

- **Offline mode for the mobile app** is not in 2.4. It is planned for a later release; no date is published.
  (Ticket BW-350)

## Known limits

- Partial matching is not available for invoices in more than one currency.

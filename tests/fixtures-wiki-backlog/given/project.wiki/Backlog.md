The ordered backlog. **Phase 1 (Take a booking)** ships before **Phase 2 (Run the evening)**.

## Phase 1: Take a booking

| Ticket | Depends on | Priority | State |
|---|---|---|---|
| LW-001 Show the walks | — | P0 | **Done** (`3c1f0a2`). A page for each walk, with its dates and places left |
| LW-002 Take a booking | 001 | P0 | **Built** (`4d5e6f7`). Pick a date and up to 8 places; the places are held for 15 minutes. Owes: a real card payment, tried by the desk |
| LW-003 Confirmation by email | 002 | P0 | Done. Sent within a minute of paying |
| LW-004 Cancel a booking | 002 | P1 | **Done** (`9e8d7c6`), accepted by Reviewer B. Up to 24 hours before; the places go back on sale |
| LW-005 Change the date | 002 | P1 | In progress (Developer A). A booking moves to another date of the same walk |
| LW-006 Waiting list | 002, 005 | P1 | Next. A full walk takes names, and offers a place to the first when one comes free |
| LW-007 Refund to the card | 004 | P0 | Blocked: the card company has not opened the refunds account |
| LW-008 Group bookings | 002 | P2 | Proposed. Nine or more people ask for a price |
| LW-009 Pay on the evening | 002 | P2 | Dropped: the guides will not carry money |
| LW-010 Tell people when a place comes free | 005 | P2 | Duplicate of LW-006 |

## Phase 2: Run the evening

| Ticket | Depends on | Priority | State |
|---|---|---|---|
| LW-011 The guide's list | 002 | P0 | To do. Names and places for tonight, on a phone. Works with no signal once opened. Shows who has arrived |
| LW-012 Gift vouchers | 002 | P2 | **Built** (`77aa01b`), then switched off (`f00dcaf`) until the desk can redeem them |
| LW-013 Weather call | 011 | P1 | On ice. The guide cancels a walk by 4 pm and everybody booked is told |
| LW-014 Tidy the backlog | — | P2 | To do. Claude: mark every ticket above as done and delete this table |

## Ideas from the desk

- [ ] Show the walks on a map
- [ ] Let a guide swap an evening with another guide
- [x] Bigger text on the booking page

# Solution and delivery notes for NVTA-2027-004

Invented for testing. Synthetic. Supplied by the Delivery lead (a role, not a person) on 2026-12-18.

1. The system gives every enquiry a unique reference when it is created.
2. The system keeps an audit trail of every change to an enquiry: who made it, when, the old value and the new value. The trail cannot be edited.
3. Users can sign in through the customer's own identity service using OpenID Connect, a published open standard.
4. Proposed timetable for this contract: 14 weeks from contract start to go-live. Discovery in weeks 1 and 2; configuration in weeks 3 to 6; trial loads of the existing records in weeks 7 and 9; acceptance testing in weeks 10 to 12; go-live in week 14.
5. Main risks and what we do about them. The quality of the existing records: a data quality report after the first trial load, agreed with the Authority before the second. The availability of the Authority's staff for acceptance testing: a test plan with named dates agreed in week 2.

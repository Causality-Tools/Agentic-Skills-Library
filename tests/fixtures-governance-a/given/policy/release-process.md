# How the reports team releases changes

Team process page, last updated 2027-02-10. Service: Sample Reports, an invented internal reporting service, in production.
This page is invented, made for testing.

## Raising a change

Every change starts as a change request in the team tracker, raised before any work on it begins.
The change request names the change owner and the service affected.

The change owner classes each request as standard, normal or emergency before it goes for approval.

## Approval

A normal change is approved by a reviewer on the team before release. For speed, the author of a normal change
may approve it themselves when no reviewer is free within one hour.

## Testing

The pipeline runs the automated test suite on every change and stops the release if any test fails.
Every change is deployed first to the staging environment, which is separate from production, and tested there.

## Emergencies

An emergency change needs one approval and is released straight away.

## Records

Change requests stay in the tracker for 36 months after they are closed.
Each release is written in the release log with its date and its version number.

## After a failed change

When a change fails, the team holds a review within a week. Each action from the review is given an owner and
a due date in the tracker.

## About the service

Sample Reports holds summary figures only. It does not store or process payment card data.

## Who does what

- The delivery lead owns this page and the approval rules, and anything this page does not give to another role.
- The technical lead owns the change request form and the pipeline.
- The service manager owns the release log and the tracker's records.

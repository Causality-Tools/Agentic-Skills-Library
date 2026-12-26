| Milestone | What people can do when it is complete |
|---|---|
| **M1** | A first visit |

<!-- order -->
<!-- /order -->

# Epic: Visitors

People who come to see somebody.

## Feature: Booking a visit

### T-0101 See which times are free
*M1 · Must · S · Needs: – · Done: 1a2b3c4*

As a visitor, I would like to see which times are free, so that I can choose one.

Acceptance criteria:
* Given a day with free times, then I see each of them.

### T-0102 Book a visit
*M1 · Must · S · Needs: T-0101*

As a visitor, I would like to pick a time, so that somebody expects me.

Acceptance criteria: Given a free time, when I pick it,
then it is mine.

## Feature: Arriving

### T-0103 Say that I am here
*M1 · Must · S · Needs: T-0101 · Then: the desk · Done: 2b3c4d5*

As a visitor, I would like to say that I am here, so that somebody meets me.

Acceptance criteria:
* Given I type my name, then the person I am visiting is told.

#### Epic: words inside a story, and not an epic

# Epic: Reports

### T-0104 Visits by month
*M1 · Could · S · Needs: T-0102 · Doing: Developer A*

As a manager, I would like to see visits by month, so that I can plan the desk.

Acceptance criteria:
* Given a month, then I see how many people came.

# Dropped

* T-0105 Pay on the day: dropped 2026-03-02, the desk takes no money

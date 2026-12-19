# Backlog

Stories are numbered SS-nn and never reused. States: proposed, agreed, active, built. Size is in days of one
person's work.

## Epic E1: Members find and borrow tools

### SS-01: Member signs in with a link sent by email

**State:** built. **Size:** 2.

As a member, I can sign in by opening a link sent to my email address, so that I do not need a password.

Acceptance criteria:

1. Given a member's email address is registered, when they ask to sign in, then a link is sent to it within 1 minute.
2. Given a link is older than 15 minutes, when it is opened, then sign-in is refused and a new link is offered.

### SS-02: Member browses the catalogue

**State:** built. **Size:** 2.

As a member, I can see every tool in the catalogue with whether it is available now, so that I know what I can
borrow.

Acceptance criteria:

1. Given the catalogue has tools, when a member opens it, then each tool shows its name, photo and "available"
   or "on loan".
2. Given a tool is on loan, when a member opens it, then the date it is due back is shown.

## Epic E2: Coordinators look after the tools

### SS-03: Coordinator adds a tool to the catalogue

**State:** agreed. **Size:** 1.

As a coordinator, I can add a tool with its name, photo and notes, so that members can find it.

Acceptance criteria:

1. Given a coordinator fills in a name and a photo, when they save, then the tool appears in the catalogue as
   available.
2. Given the name is empty, when they save, then the tool is not saved and the name field says it is needed.

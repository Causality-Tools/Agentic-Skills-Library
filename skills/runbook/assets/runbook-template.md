<!--
The form for one runbook. Copy from the heading down, fill every part, and delete this comment and every line of
guidance in angle brackets outside code blocks. A value the user must replace is written <NAME_IN_CAPS> inside a
command. A part with no source is written "GAP: <what is missing>". Roles only, never people's names.
"Written" names the role whose knowledge the page holds. Where Claude drafted it from someone's notes, write
"drafted by Claude from the notes of <role>, <yyyy-mm-dd>"; that person counts as the author, so they cannot be
its trier. "Tried" and "ready" change only once private/runbook-trials.csv and private/runbook-approvals.csv
hold a person's name, date and words.
-->

# Runbook: <the task, as a verb phrase>

**Status:** draft. **Owner:** <role>. **Written:** <yyyy-mm-dd>, by <role> | drafted by Claude from the notes of <role>. **Tried:** not yet.
**Environment:** <which>. **Takes about:** <minutes>.

## When to use

<The situation and the signal: the alert name, the symptom, the request.> Not for: <the nearby task>.

## Before you start

- Access: <what rights, granted how>.
- Tools: <what must be installed, with versions if they matter>.
- Tell: <role>, through <channel>, that you are starting.
- Check: <a read-only command or look that proves the system is in the state this runbook expects>.

## Steps

### 1. <What this step does>

```sh
<the exact command>
```

Expect: <what you should see when it worked>.
If not: <stop and escalate, or what to do instead>.

### 2. <A step that deletes, overwrites, restarts, pauses, activates, switches or cannot be undone>

Check first: `<a read-only command that proves it is the right target and the right moment>`, which should show <what>.

```sh
<the exact command>
```

Expect: <what you should see>.
If not: <what to do>.

## Check it worked

- <An observable result, with a number where there is one, and the command or page that shows it.>

## Undo

- Step <n>: <how to reverse it>, or "cannot be undone": <what to do instead>.

## Stop and escalate

- Stop if <a condition with a number>. Escalate to: <role>, through <channel>.
  <A name in the sources with no role yet: "Escalate to: GAP: role not yet given", and ask the person.>

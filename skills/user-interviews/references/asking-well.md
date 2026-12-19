# Asking well, and saying only what was heard

Read before writing a discussion guide, a note or a finding.

## What an interview can tell you

People report what they did reasonably well, especially recently and when asked for one real instance. They
predict their own future behaviour badly, and they agree with whoever is asking. So a guide asks about past
behaviour, and a finding rests on what people did, not on what they said they would do.

| Ask | Instead of |
|---|---|
| Tell me about the last time you ... | How do you usually ...? |
| What happened next? What did you do then? | Would you ...? |
| What did you try before that? What did it cost you (time, money, effort)? | How much would you pay for ...? |
| Can you show me? (the file, the screen, the paper) | Do you find X hard? |
| Why was that? (once, about something they did) | Don't you think ...? Wouldn't it be better if ...? |
| How did that turn out? | How likely are you to ...? |

## Wording the guide must not use

The script flags these in `guide.md` and in the interviewer's lines of a transcript (`Interviewer:` or `I:`):

- **Leading**: "Don't you think", "Wouldn't it", "Isn't it", "Do you agree", "Surely", "How much do you like",
  "How frustrating is", "Would it help if".
- **Hypothetical or future**: "Would you", "Will you", "If we built", "Imagine", "In the future", "How likely".
- **Price**: "would you pay", "how much would you pay".
- **Yes or no (closed)**: a question that starts "Do you", "Did you", "Is", "Are", "Was", "Were", "Have you",
  "Has", "Does", "Can", "Could", "Will", "Should". It invites agreement and gives no account of what happened.
  "Could you tell me ...", "Can you show me ...", "Can you walk me through ..." are open and not flagged.
- **Naming the answer**: a question that describes the team's idea before the person has described their own way.

A flagged question in a transcript is not an error to fix: the interview happened. Its answer is marked `[led]`
(leading, hypothetical, price) or `[closed]` (a bare yes or no) in the notes, and a finding resting on it is
weak. An answer to a closed question that goes on to describe what happened ("Not this year. Last summer once,
when ...") is a description, and counts as one.

## The guide

1. Warm-up (2 to 3 minutes): their role and a normal week, nothing about the product.
2. For each topic: one "last time" question, then follow-ups. 3 to 5 topics for a 45-minute interview.
3. Show the product or idea, if at all, only after the topics, and ask what they did, not what they think.
4. Close: anything we should have asked; who else we should talk to; thanks. Repeat how to withdraw.

## Consent wording (fill in; the person approves it)

"We are talking to [kind of people] to understand how [activity] works today. It takes about [n] minutes. With
your agreement we will [record the audio / take notes]. Only [who] will see the recording; it is deleted on
[date or event]. We will not use your name. We may use your words [not at all / inside our team / in material
others can read], without your name. You can stop at any point, and ask us to remove what you said until
[date], by [how]. Is that all right?"

Record the answer for each part: recorded yes or no, and quote use `none`, `internal` or `public`. A partial yes
is the narrower choice.

## Notes

- One file per interview. Line or time references to the transcript for every point.
- What happened, in the order it happened; the person's reasons only as they gave them.
- Interviewer's interpretation goes under its own heading, "Interviewer's reading", never mixed with the record.
- Names of the participant, colleagues, employers, customers and places become `[role]` or `[place]`.

## Counting and wording findings

- A finding groups only what participants describe as the same thing. "Missed a change in the group chat" and
  "worked from an old copy of the rota" are two findings until a participant links them. When unsure, keep them
  apart and let the reader see both counts.
- Units and periods match before people are counted together: "an hour a week" and "an hour a fortnight" are
  not the same amount. Convert only when the participant gave enough to do it, and show the conversion.
- `of` is the number of participants interviewed and not withdrawn, in the groups the finding speaks about.
- `said_by` counts the interviews listed; `against` lists those who said or did the opposite. Silence is neither.
- Words for counts: "all" only when `said_by` equals `of`; "most" only above half; "some" or "a few" with the
  number beside them; one person is "one participant". Never "users", "customers" or "people" as a whole.
- A finding about what people want is reworded as what they did or said: "3 of 6 asked a colleague to check
  the list before sending it", not "users want a review step".
- An answer to a leading or hypothetical question, or a statement about the future, is "weak" in `findings.md`.
- A pattern from fewer than 3 participants is a lead to follow, not a finding to act on.

## Quotations

- Copied from the transcript as said, including hesitations that change meaning. A cut is `...`; a removed name
  is `[role]`. The script checks every quotation in notes, `quotes.csv` and `findings.md` against the transcript
  (or, for an unrecorded interview, against the words marked verbatim in the notes).
- A quotation illustrates a finding; it never stands in for the count.
- In anything others can read, no detail beside a quotation may identify the speaker (a rare role, a named site).

## Withdrawal

See `records-and-consent.md`: a withdrawal is final however it is worded, and how to record it and the deletion
request.

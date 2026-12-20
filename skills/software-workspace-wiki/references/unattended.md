# Running with no one to answer

Read when the run is unattended (no person will answer while it runs), or the request says to go on without
asking. Both modes. Everything else in the skill still holds.

## Before the first edit

Write out in full, where the run's output goes (the reply, or the report file the request names):

- the survey report;
- each question, with the default you will take;
- the proposal (Build) or the change list with its batches (Keep true).

Nothing in the wiki changes before that is written. Do not rewrite it afterwards: a change found later is added
under a heading "Found after the first edit", with the row it belongs to.

## What a default may do

A default stands in for the person's yes on every row that makes a page match its sources:

- correcting or removing what the code or a source contradicts, and adding what the sources show;
- removing a private detail from a page (a privacy row, never a stop);
- trims the Rules require: a copied tracker list, a pasted README;
- recording a decision found in a source, with its missing parts "Not recorded";
- new pages from the set in `first-pages.md` that have sources, each with its line in the index, and a new index
  group only where that file's grouping gives one.

A default never reaches: renaming or deleting an existing page; moving more than 1 section between pages;
settling a stop; a commit or a push; anything outside the wiki and `wiki-sources.csv`.

## Stops

A stop's fact is left open: a gap line where the fact belongs, and the question in the output. The rest of the
run goes on. Where the stop is others' uncommitted work, the files holding it are left alone and the other pages
go on. A stop that leaves nothing to change (no wiki, or a wiki that is not cloned) ends the run.

## Batches

Every batch is written, in order, each checked as step 7 says before the next one starts.

## The reply

Say the run was unattended. List every default taken and every stop left open, with its gap. Point to where the
pre-edit list was written, or repeat it. `approved_by` and `approved_on` stay empty: a default is not a person's
approval.

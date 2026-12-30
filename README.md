# Agentic Skills Library

Eighty-seven general-purpose skills for Claude Code, in nineteen categories, grouped here in eleven:

- **AI Transformation** (10): the skills of the AI Transformation extension's workspaces. Where things are in a
  project, the backlog (in Azure DevOps or in the wiki), a pull request, a failed pipeline and one wiki page; and
  building and keeping the wiki of each kind of workspace (Software, RFP, Direct Sales and Marketing Website), each
  from that workspace's own sources.
- **Data** (30): from a request, through intake, cleaning and modelling, to analysis, review and a published result,
  written for any tabular data (orders, tickets, sensors, sites, staff).
- **Delivery** (10): shaping requirements into backlog stories, taking a story from agreed to built, choosing which
  tests run when, building with several agents at once, keeping the pace steady and to its goal, and release notes from
  what shipped. For the end of an epic or of a build: the list of known issues, trying the product as its users would,
  polishing it to an agreed bar, and one short sitting for what only the owner can settle.
- **Docs & diagrams** (4): auditing a wiki, recording decisions, and drawing diagrams as editable files.
- **Bids & proposals** (6): taking in a request for proposal, keeping a library of approved answers and proof,
  answering, reviewing before submission, the cost notes behind a price, and learning from a win or a loss.
- **Marketing** (4): positioning and messages, customer stories, release announcements and a content calendar. The
  marketing website's wiki, where every claim has proof, is under AI Transformation.
- **Research & discovery** (4): interviews and what they found, desk research from published sources, a sourced
  comparison with named alternatives, and requirements traced to the evidence behind them.
- **Governance & risk** (3): a risk register on a confirmed scale, checking a document or process against a policy,
  and a privacy impact assessment.
- **Operate & support** (3): an incident review with a sourced timeline and no blame, runbooks tried before they are
  trusted, and sorting a batch of support tickets.
- **Business analysis & reporting** (11): the business context and objectives, stakeholders and who owns each
  relationship, the prioritised requirements list, process models, the business case, workshops, and the reports a
  client reads: meeting follow-ups, weekly updates, timebox reviews and the analyst's report, all as Word documents.
- **Authoring skills** (2): writing a skill to the house rules, and grading one.

Each skill is a folder holding a `SKILL.md`, and often scripts, reference notes and templates.

**Status: public.** The licence of the skills it was adapted from is assumed, not yet confirmed; see
[NOTICE.md](NOTICE.md).

A project's own `.claude/skills` holds the skills it has switched on, in its own terms. This library holds the
reusable version of each, with one project's names, pages and tools taken out.

## How the skills work together

Every skill keeps the same house rules ([CONVENTIONS.md](CONVENTIONS.md)); for data they come to this:

- **Inputs are never edited.** Raw files are fingerprinted; every later table is a new file.
- **Look first, change second.** A skill audits and reports before it changes anything.
- **Claude drafts, a person confirms.** A change runs only from a config a person confirmed with their name: in the
  file, or in words recorded with the day. A test or stand-in name is refused.
- **Everything is logged.** One change log and one issues list for the whole project, keyed by a stable row key.
- **No personal data in outputs.** Reports and logs carry counts and row keys, never names or contact details.
- **Results carry their uncertainty** and say what they cannot show.

A project's data flows down the catalogue below, and `data-pipeline` runs the stages in order with a gate a person
approves between them. Each skill also works alone and names the skill to use next.

The other areas keep the same habits: material is kept as it was received, with its fingerprints; every yes is
recorded with the person's name, the day and their words, never a role alone or a test stand-in; and names the work
does not need on its face stay in a private folder.

A report for a client goes through `plain-report`: plain sentences, a fixed shape for each kind of document, and a
source behind every line. Its checks flag what reads as machine-written (filler, praise, hedges, dashes, bold
everywhere), every number not in its source, and anything internal cited in a client copy; it then builds the Word
document. Claude drafts; the project manager reads and sends.

## Use it

Claude Code finds a skill in a project's `.claude/skills/<name>/` or a person's own `~/.claude/skills/<name>/`.
Copy the folders you want there, whole.

In the AI Transformation extension, **Agent Skills** lists every skill here, read from this repository on GitHub with
no sign-in, in a card for each category, AI Transformation's first. Each skill has a switch that starts off, and each
card has one for its whole category. Switching one on copies it into the project and notes where it came from, so the
list can say when this library has a newer version. Switch on what you use: Claude Code reads the description of every
skill that is on at the start of each session.

Scripts need Python 3.10 or later with pandas, numpy and scipy (openpyxl for workbooks, pyarrow for Parquet). Nothing
else is installed, and no script contacts anything.

## Catalogue

<!-- catalogue:start -->
### AI Transformation

| Skill | Answers | Scripts |
| --- | --- | --- |
| [`backlog`](skills/backlog/SKILL.md) | What is in this project's backlog and sprint, where does each item stand, and how should a work item read? |  |
| [`direct-sales-workspace-wiki`](skills/direct-sales-workspace-wiki/SKILL.md) | What do we sell, at what approved price, to whom, and where does each deal stand by the latest export - each said once, with its source? | 1 |
| [`marketing-website-workspace-wiki`](skills/marketing-website-workspace-wiki/SKILL.md) | What does our website say, page by page and to whom, what proves each claim, and how does a change go live? | 1 |
| [`pipeline-failure`](skills/pipeline-failure/SKILL.md) | Why did this pipeline run fail, or why does it keep failing, and what is the smallest fix? |  |
| [`project-map`](skills/project-map/SKILL.md) | Where is each of this project's wikis, repositories, backlog, pipelines and pull requests, and which folder or connection reaches it? |  |
| [`pull-request-review`](skills/pull-request-review/SKILL.md) | Is this change ready to merge, and what must change before it is? |  |
| [`rfp-workspace-wiki`](skills/rfp-workspace-wiki/SKILL.md) | What must this bid's wiki say today, and does every requirement, date and figure on it match its source? | 1 |
| [`software-workspace-wiki`](skills/software-workspace-wiki/SKILL.md) | What should this software workspace's wiki say, and what must change on it to be true today? |  |
| [`wiki-backlog`](skills/wiki-backlog/SKILL.md) | What is built, what is next, and what is it waiting for, on wiki pages that people, Claude and AI Transformation all read the same way? | 1 |
| [`wiki-page`](skills/wiki-page/SKILL.md) | What should this page say, and how does the change fit this wiki's own conventions? |  |

### Plan & organise

| Skill | Answers | Scripts |
| --- | --- | --- |
| [`analysis-brief`](skills/analysis-brief/SKILL.md) | what exactly are we being asked, and how will we know we have answered it? |  |
| [`data-pipeline`](skills/data-pipeline/SKILL.md) | which skill runs next on this dataset, and is the data ready to use? | 1 |
| [`data-project-layout`](skills/data-project-layout/SKILL.md) | where does every file go, and has anything changed that should not have? | 2 |

### Explore & profile

| Skill | Answers | Scripts |
| --- | --- | --- |
| [`data-intake`](skills/data-intake/SKILL.md) | what exactly have we been given, and can work start on it safely? | 1 |
| [`data-profile`](skills/data-profile/SKILL.md) | what is in the data, and what looks wrong with it? | 1 |

### Structure & model

| Skill | Answers | Scripts |
| --- | --- | --- |
| [`data-model`](skills/data-model/SKILL.md) | what is one row of each table, how do the tables join, and do the keys really hold? | 1 |
| [`schema-map`](skills/schema-map/SKILL.md) | what should each table and column be called and hold, and which source column feeds it? | 1 |

### Validate

| Skill | Answers | Scripts |
| --- | --- | --- |
| [`data-validate`](skills/data-validate/SKILL.md) | do these tables meet the dictionary and the agreed rules, and are they ready to analyse? | 1 |

### Clean

| Skill | Answers | Scripts |
| --- | --- | --- |
| [`clean-dates`](skills/clean-dates/SKILL.md) | which dates can be trusted, which were rewritten, and which need a person? | 1 |
| [`clean-locations`](skills/clean-locations/SKILL.md) | does every place name and every point refer to a real, known place, and the one its row says? | 2 |
| [`clean-values`](skills/clean-values/SKILL.md) | which values can be tidied with one clearly right answer, and which must a person decide? | 1 |
| [`find-duplicates`](skills/find-duplicates/SKILL.md) | which rows are the same record entered twice, and which need a person to decide? | 1 |

### Protect privacy

| Skill | Answers | Scripts |
| --- | --- | --- |
| [`disclosure-check`](skills/disclosure-check/SKILL.md) | can anyone work out something about a person or a small group from the figures we are about to publish? | 2 |
| [`protect-personal-data`](skills/protect-personal-data/SKILL.md) | what in this table could identify a person, what was done about each column, and is anything left? | 2 |
| [`synthetic-data`](skills/synthetic-data/SKILL.md) | what data can we show, share and test on that is about no real person or event, and what are its true answers? |  |

### Analyse

| Skill | Answers | Scripts |
| --- | --- | --- |
| [`durations`](skills/durations/SKILL.md) | How long does it take from one event to the next, counting the items that have not finished yet? | 2 |
| [`estimate-effect`](skills/estimate-effect/SKILL.md) | Did the change make a difference, how big, and what else could explain it? | 1 |
| [`forecast`](skills/forecast/SKILL.md) | What should we expect over the next few periods, and how well has this method done before? | 1 |
| [`outcome-rates`](skills/outcome-rates/SKILL.md) | What share of items end in this outcome, when many have not finished yet? | 1 |
| [`quantify-uncertainty`](skills/quantify-uncertainty/SKILL.md) | How far could this figure be from the truth, and how much should a reader rely on it? | 2 |
| [`reporting-lag`](skills/reporting-lag/SKILL.md) | How many of the latest records are still to arrive, and what will the recent counts be once they have? | 1 |
| [`spatial-summary`](skills/spatial-summary/SKILL.md) | How many records fall in each area or cell, and at what rate? | 1 |
| [`summarise-data`](skills/summarise-data/SKILL.md) | How many, what share and what rate, by group, and how sure is each figure? | 1 |
| [`time-series`](skills/time-series/SKILL.md) | How did the count change over time, and how fast is it changing now? | 1 |

### Review & assure

| Skill | Answers | Scripts |
| --- | --- | --- |
| [`method-check`](skills/method-check/SKILL.md) | Does this method give the right answer, and do its intervals hold the truth as often as they claim? | 1 |
| [`result-review`](skills/result-review/SKILL.md) | Is this result justified by the data and the method, and is it ready to be used? |  |

### Report & publish

| Skill | Answers | Scripts |
| --- | --- | --- |
| [`build-dashboard`](skills/build-dashboard/SKILL.md) | Can a reader explore these figures in one file, offline, and see how far to trust each one? | 1 |
| [`data-report`](skills/data-report/SKILL.md) | What did we find, how sure are we, and which table does each number come from? | 1 |
| [`export-dataset`](skills/export-dataset/SKILL.md) | Will the person who opens this file get exactly the data we have, and can they prove it? | 1 |
| [`publish-to-wiki`](skills/publish-to-wiki/SKILL.md) | Is this report on the wiki the way the wiki expects, with working links and nothing that should not be there? | 1 |

### Delivery

| Skill | Answers | Scripts |
| --- | --- | --- |
| [`backlog-shaping`](skills/backlog-shaping/SKILL.md) | What exactly will the team build, in stories small enough to finish and clear enough to test, and does every requirement have one? |  |
| [`build-velocity`](skills/build-velocity/SKILL.md) | Where do the hours go when Claude builds, what should change, and is the pace holding to its goal? | 1 |
| [`known-issues`](skills/known-issues/SKILL.md) | What do we know is wrong, how bad is each, where is it, and what can wait? | 1 |
| [`owner-review`](skills/owner-review/SKILL.md) | What does the owner really have to decide or try, in what order, and what happens if they do not? |  |
| [`parallel-build`](skills/parallel-build/SKILL.md) | How do several agents build one product at once, without waiting for each other or doing work twice? |  |
| [`polish`](skills/polish/SKILL.md) | What must be mended before this is good enough, and how do we mend it without breaking the rest or going on for ever? |  |
| [`product-walkthrough`](skills/product-walkthrough/SKILL.md) | What happens when each kind of person really uses this, and where does it let them down? |  |
| [`release-notes`](skills/release-notes/SKILL.md) | What changed in this version for the people who use it, what must they do about it, and can every line be shown? |  |
| [`story-delivery`](skills/story-delivery/SKILL.md) | What is the next story, and how do I take it from agreed to built, checked, recorded and committed? |  |
| [`test-strategy`](skills/test-strategy/SKILL.md) | Which tests run, when, and who runs them, so that each fault is caught once, and story 250 costs no more to test than story 25? |  |

### Docs & diagrams

| Skill | Answers | Scripts |
| --- | --- | --- |
| [`architecture-diagram`](skills/architecture-diagram/SKILL.md) | What is really in this system at this level, and what proves each box and each arrow? |  |
| [`decision-record`](skills/decision-record/SKILL.md) | What exactly was decided, why, how firmly, and what would make us look at it again? |  |
| [`draw-diagram`](skills/draw-diagram/SKILL.md) | How do I draw this so that it opens everywhere, reads at a glance and can be edited later? | 1 |
| [`wiki-health`](skills/wiki-health/SKILL.md) | What is wrong with this wiki today, in the order it should be fixed, and which skill fixes each thing? | 1 |

### Bids & proposals

| Skill | Answers | Scripts |
| --- | --- | --- |
| [`answer-library`](skills/answer-library/SKILL.md) | What can we truthfully say about ourselves, where is the proof, and who approved it? | 1 |
| [`pricing-notes`](skills/pricing-notes/SKILL.md) | What will this bid cost us to deliver as written, on what assumptions, and does the pricing say the same as the answers? | 1 |
| [`rfp-answer`](skills/rfp-answer/SKILL.md) | What do we say to each question, in the buyer's terms, that we can prove? |  |
| [`rfp-intake`](skills/rfp-intake/SKILL.md) | What exactly is the buyer asking for, by when, how will it be scored, and should we bid? | 1 |
| [`rfp-review`](skills/rfp-review/SKILL.md) | If the buyer scored this today, what would it get, and is it safe to submit? | 1 |
| [`win-loss-review`](skills/win-loss-review/SKILL.md) | Why did we win or lose, by what proof, and what do we keep or change next time? | 1 |

### Marketing

| Skill | Answers | Scripts |
| --- | --- | --- |
| [`case-study`](skills/case-study/SKILL.md) | What happened for this customer, what proves it, and what have they agreed we may say? |  |
| [`content-calendar`](skills/content-calendar/SKILL.md) | What do we publish, for whom, carrying which message, on which day, and is it on track? | 1 |
| [`launch-announcement`](skills/launch-announcement/SKILL.md) | What do we tell this audience about this release, on each channel, that we can prove and may say? | 1 |
| [`positioning-messaging`](skills/positioning-messaging/SKILL.md) | For whom is this product the obvious choice, against what, and what do we say that we can prove? |  |

### Research & discovery

| Skill | Answers | Scripts |
| --- | --- | --- |
| [`competitor-scan`](skills/competitor-scan/SKILL.md) | On the things that matter to the buyer, where does each named alternative stand today, what proves it, and what does that mean for us? | 1 |
| [`desk-research`](skills/desk-research/SKILL.md) | What do the sources we can open say about this question, how far can we trust it, and what do they not say? | 1 |
| [`requirements-discovery`](skills/requirements-discovery/SKILL.md) | What do the people we serve need, what must be true to meet it, what is that based on, and which matters most? | 1 |
| [`user-interviews`](skills/user-interviews/SKILL.md) | What did the people we spoke to actually do and say, how many of them, and what does that let us claim? | 1 |

### Governance & risk

| Skill | Answers | Scripts |
| --- | --- | --- |
| [`policy-check`](skills/policy-check/SKILL.md) | Clause by clause, does this follow the policy, what shows it, and what is missing? | 1 |
| [`privacy-impact`](skills/privacy-impact/SKILL.md) | What personal data does this use, what could it do to the people it is about, and what is still open before someone signs? | 1 |
| [`risk-register`](skills/risk-register/SKILL.md) | What could go wrong, how bad would it be, who is watching it, and what is being done? | 1 |

### Operate & support

| Skill | Answers | Scripts |
| --- | --- | --- |
| [`incident-review`](skills/incident-review/SKILL.md) | What happened, to whom and for how long, how did the system let it happen, and what will we change? | 1 |
| [`runbook`](skills/runbook/SKILL.md) | Can someone who has never done this task do it safely from this page, and stop at the right moment? | 1 |
| [`support-triage`](skills/support-triage/SKILL.md) | What is in this queue, how bad is each ticket, who owns it, and what needs a person now? | 1 |

### Business analysis & reporting

| Skill | Answers | Scripts |
| --- | --- | --- |
| [`ba-report`](skills/ba-report/SKILL.md) | Are we building the right thing, for the right reasons, with the right people engaged, and what must the sponsor decide? |  |
| [`business-case`](skills/business-case/SKILL.md) | Which option should we invest in, what will it cost, what will it return, and how will we know the benefits came? | 1 |
| [`business-context`](skills/business-context/SKILL.md) | Why is this project being done, what does success look like, and how will we know? | 1 |
| [`business-modelling`](skills/business-modelling/SKILL.md) | How does the work happen now, how should it happen, and what has to change between the two? | 2 |
| [`facilitated-workshop`](skills/facilitated-workshop/SKILL.md) | What must this workshop produce, who must be in the room, how will the time be used, and what did it settle? | 1 |
| [`meeting-follow-up`](skills/meeting-follow-up/SKILL.md) | What did this meeting settle, who will do what by when, and what did the client ask us for? | 1 |
| [`plain-report`](skills/plain-report/SKILL.md) | Will a sceptical reader trust this, read it in two minutes, and see the work behind it? | 3 |
| [`requirements-list`](skills/requirements-list/SKILL.md) | What have we agreed to deliver, in what priority, is the balance safe, does every objective have requirements and every requirement work behind it, and what changed since the last baseline? | 1 |
| [`stakeholder-analysis`](skills/stakeholder-analysis/SKILL.md) | Who has a stake, how much do they matter, where do they stand, who on our side owns each relationship, and is the engagement actually happening? | 1 |
| [`timebox-review`](skills/timebox-review/SKILL.md) | Did this timebox deliver what it planned, by priority; what moved and why; who saw and accepted it; and what does it mean for the date? | 1 |
| [`weekly-update`](skills/weekly-update/SKILL.md) | Where does the project stand this week, what did the team deliver, and what does the client need to do? | 1 |

### Authoring skills

| Skill | Answers | Scripts |
| --- | --- | --- |
| [`skill-author`](skills/skill-author/SKILL.md) | How do we write this task down so that it is done well every time, by anyone? |  |
| [`skill-review`](skills/skill-review/SKILL.md) | Is this skill good enough to rely on, and what exactly should change? | 1 |
<!-- catalogue:end -->

## Checks

```sh
python3 -I tests/check_skills.py     # every skill against the conventions
python3 -I tests/make_fixture.py     # rebuild the invented, deliberately messy test data in tests/fixtures/
python3 -I tests/make_readme.py --write   # rebuild the catalogue above from the skills themselves
```

`tests/fixtures/truth.json` records what was planted in the invented data, so a script's findings can be compared
with a known answer. The other areas each have an invented project in `tests/fixtures-<area>/` with its own
`truth.json`; where the area has scripts, `python3 -I tests/fixtures-<area>/run_checks.py --work <an empty folder>`
runs every case there.

## Where each source skill went

Seventy-one skills were read: 32 from Team A and 39 from Team B of the Open Agent Skills Hackathon
([NOTICE.md](NOTICE.md)). Six were not carried over as skills; the rest fed the skills named.

### Team A

| Source skill | Went to |
| --- | --- |
| aggregate | `summarise-data` |
| ai-hackathon-testing | `skill-review` |
| build-epi-dashboard | `build-dashboard` |
| calibrate-epinow2 | Not carried over as a skill (one modelling package); its "validate before use" idea is in `method-check` |
| daily-sitrep | `data-report` |
| data-anonymisation | `protect-personal-data` |
| data-exploration | `data-profile` |
| data-profiling | `data-profile` |
| date-cleaning | `clean-dates` |
| delay-distributions | `durations` |
| e2e-workflow-review | `result-review`, `skill-review` |
| estimate-delays | `durations` |
| estimate-intervention-impact | `estimate-effect` |
| estimate-transmission | Not carried over as a skill (field-specific measure); growth rate and doubling time are in `time-series` |
| forecast-cases | `forecast` |
| geolocation-validation | `clean-locations` |
| hospital-severity-burden | `outcome-rates` |
| indicators | `summarise-data` |
| infection-severity-serosurvey | Not carried over (field-specific survey design) |
| input-validation | `data-intake`, `data-validate` |
| linelist-cleaning-pipeline | `data-pipeline` |
| linelist-deduplication | `find-duplicates` |
| literature-priors | `analysis-brief` |
| missing-value-imputation | `clean-values` |
| nowcast-cases | `reporting-lag` |
| project-organisation | `data-project-layout` |
| schema-standardization | `clean-values`, `schema-map` |
| severity-cfr | `outcome-rates` |
| skill-quality-review | `skill-review` |
| skill-template | `skill-author` |
| spatial-counts | `spatial-summary` |
| temporal-date-series | `time-series` |

### Team B

| Source skill | Went to |
| --- | --- |
| ai-hackathon-testing | `skill-review` |
| b2-attack-rate | `summarise-data` |
| b2-time-to-clinical-presentation | `durations` |
| B2_epi_case-counts | `summarise-data` |
| B2_epi_cfr_skill | `outcome-rates` |
| B2_epi_descriptive-epi | `summarise-data` |
| B2_epi_epi-curve | `time-series` |
| B2_epi_onset-to-outcome | `durations` |
| data-extraction-skill | `data-intake` |
| data-management-pipeline | `data-pipeline` |
| data-mapping-configs | `schema-map` |
| data-validation | `data-validate` |
| deduplicate-records | `find-duplicates` |
| delay-distribution | `durations` |
| dq-data-clean | `clean-values`, `find-duplicates` |
| dq-date-clean | `clean-dates` |
| dq-date-flags | `clean-dates`, `data-validate` |
| dq-dimensions | `data-profile` |
| epiaware-packages | Not carried over (a guide to one package family) |
| export-data | `export-dataset` |
| fair-package | `export-dataset` |
| forecast-evaluation | `forecast` |
| forecasting | `forecast` |
| full-pipeline | `data-pipeline` |
| human-review-report | `result-review` |
| intervention-effectiveness | `estimate-effect` |
| modeling-audit | `result-review` |
| nowcasting | `reporting-lag` |
| picot-aims | `analysis-brief` |
| pii-redaction | `protect-personal-data` |
| pipeline-harness | `data-pipeline`, `data-project-layout` |
| rt-estimation | Not carried over as a skill (field-specific measure); growth rate and doubling time are in `time-series` |
| semantic-check | `data-validate` (its ontology and solver layers are not carried over) |
| severity-estimation | `outcome-rates` |
| skill-template | `skill-author` |
| teamb4-sitrep | `build-dashboard`, `data-report` |
| transmission-modelling | Not carried over (field-specific simulation models) |
| uncertainty-analysis | `quantify-uncertainty` |
| wiki-publisher | `publish-to-wiki` |

Three data skills have no source there and are new: `data-model`, `disclosure-check`, `synthetic-data`.
`method-check` is also new, apart from one idea. They, and parts of `build-dashboard`, `spatial-summary` and
`quantify-uncertainty`, generalise the methods of a demonstration dashboard built separately. `story-delivery`, and
the keeping-true part of `software-workspace-wiki`, are generalised from a project's own working skills.

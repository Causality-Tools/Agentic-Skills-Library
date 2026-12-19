# DPIA guide

What `privacy-impact` checks for, and the scale it rates on. Written for laws that follow the General Data
Protection Regulation (the EU and UK versions and others modelled on them). Where the project's law or the
organisation's own guidance differs, theirs wins, and the draft says which was used. None of this is legal advice.

## 1. Screening: when a DPIA is expected

List each trigger that applies, with the source that shows it. Two or more usually mean a DPIA is required; one
of the first three alone often does. A person decides.

| Trigger | Looks like |
|---|---|
| Special-category or criminal data on a large scale | health, disability, ethnicity, religion, sexuality, biometric or genetic data, union membership, convictions |
| Systematic monitoring | entry logs, location, tracking use of a service, cameras, staff monitoring |
| New technology | face or voice recognition, automated scoring, tracking devices, AI that decides about people |
| Children or other vulnerable people | members, users or patients under 18; people in care; staff in relation to their employer |
| Decisions with real effect made automatically | refusing a service, setting a price, flagging for investigation |
| Matching or combining datasets | joining two sources about the same people for a new purpose |
| Large scale | many people, much data per person, long periods or a wide area |
| Data that stops people using a service or a right | blocklists, credit checks, eligibility rules |

## 2. Hidden special-category data

Names often hide it. Look at each item's description, the category labels in the profile's top values, and
what the system does with it, not only the field name. Labels may be read to find it; only counts are written.
A profile or protection config that marks such a column not personal is itself a finding.

- **A code or discount** whose values include disability, carer, illness, pregnancy, a diet linked to religion.
- **A photo**: ordinary when only looked at by staff; **biometric** when software compares faces to identify
  someone (a turnstile, an attendance camera, a login).
- **Free text**: notes, comments, "reason", "induction", "support" fields hold health and family details.
  Count them as possibly special unless the profile or the owner shows otherwise.
- **Inferences**: absence reasons, accessibility settings, location at a clinic or place of worship.
- **Second persons**: emergency contacts, dependants, referees. Their data has its own row, with `whose` naming them.
- **Children**: a date of birth or a "junior" membership type means some data subjects are children.

## 3. Lawful basis and conditions (Claude never chooses)

The six bases are: consent; contract; legal obligation; vital interests; public task; legitimate interests.
Special-category data needs, as well, one of the conditions the law lists (for example explicit consent,
employment law, substantial public interest); criminal-offence data needs its own authority. Record what the
person states, who stated it (a name, not a role) and when. A basis written as "we think", "probably" or
"to be confirmed" is not stated: it stays `GAP` and goes to the DPO as a question. Flag for the DPO, without correcting: consent asked of staff or of anyone
who cannot refuse freely; legitimate interests for special-category data with no condition; "contract" for
something the contract does not need, such as marketing; a basis described as "we think" or "probably".

## 4. Flows and recipients

Every recipient named anywhere in the sources (hosting, email and text-message senders, payment firms,
analytics, support desks, partners, backups) gets a row. Role:

- `processor`: acts only on the organisation's instructions. Needs a written contract; record its reference or `GAP`.
- `controller` or `joint`: decides its own purposes. Needs a basis for sharing and a sharing agreement,
  recorded in `contract`, or `GAP`.
- `internal`: a team inside the organisation.

A copy stored or reachable outside the home country, backups and remote support included, is a transfer. It
needs a safeguard the person names (a finding that the country's protection is adequate, standard contract
clauses, binding corporate rules, or a stated exception). Record what they say; do not judge whether it suffices.
Aggregated counts shared outside go to `disclosure-check` before they leave.

## 5. Risks to people

Rate harms to the people the data is about. The organisation's fines and reputation are not the risk here.
Typical harms: loss of control over their data; discrimination; identity theft or fraud; financial loss; distress
or embarrassment; physical harm; being tracked; exclusion from a service; disclosure to someone they know;
children's data used beyond what they understand. Each risk names its source (a breach, function creep, an
error, a processor, a transfer, retention beyond need) and the items involved.

### Scale

| Likelihood | Meaning | | Severity | Meaning |
|---|---|---|---|---|
| `remote` (1) | needs several things to go wrong | | `minimal` (1) | inconvenience, quickly put right |
| `possible` (2) | could happen in normal running | | `significant` (2) | real distress, cost or loss of control, recoverable |
| `probable` (3) | expected to happen at some point | | `severe` (3) | lasting or irreversible harm, or to many people |

Rating = likelihood x severity: 1-2 `low`, 3-4 `medium`, 6-9 `high`. A `matrix.json` in the assessment folder,
with the organisation's own words and bands, replaces this:
`{"likelihood": ["remote","possible","probable"], "severity": ["minimal","significant","severe"], "bands": {"low": [1,2], "medium": [3,4], "high": [6,9]}}`.

Each rating carries a one-line reason from a source. Residual ratings are for the measures in place or agreed,
not for measures merely suggested.

## 6. Measures that reduce risk

Collect less (drop an item, shorter retention, generalise dates and places); separate (pseudonymise, keep keys
apart); restrict (role-based access, logging of access); protect (encryption, tested backups); tell people
(privacy notice, a choice where consent is the basis); offer an alternative (a card instead of face
recognition); contract (processor terms, transfer clauses); review (a date to re-run the assessment).

## 7. Consultation

- **The DPO**: where the organisation has one, their advice is sought on every DPIA and recorded with their
  words, including where it is not followed and why.
- **The regulator**: where a high residual risk remains after the measures, the law expects the regulator to be
  consulted before processing starts. The draft says so plainly. A person decides and makes the contact.
- **The people concerned**, or their representatives, where it is reasonable to ask them. Record who was asked.
- Review: the draft names a date or a change (a new purpose, a new supplier, a new country) that reopens it.

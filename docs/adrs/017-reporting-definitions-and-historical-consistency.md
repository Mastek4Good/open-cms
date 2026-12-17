# ADR-017: Preserve issued reporting figures

## Status

Accepted. Implementation and approval of the remaining worksheet metric
definitions are pending.

## Context

Simon on the Streets uses reporting figures for funders, contracts and the
board. The [reporting requirements][reporting] distinguish current caseload
from activity during a selected period. Quick Capture needs to accommodate
late entries and corrections while preserving the figures the charity sent.

## Decision

Recalculate working figures as casework is added or corrected. When the
charity issues a report, preserve its aggregate figures, reporting period and
metric definitions. An authorised charity reporting lead reviews the figures
and explicitly issues the report or correction. Viewing figures and
downloading a working CSV leave the report in progress. A correction creates
a new issued revision with a reason and preserves the original revision.

Count activity in the period when it happened. Use `Europe/London` calendar
dates, inclusive end dates and calendar-based rolling periods. Pin the CSV
export to the dates displayed in the report. [Date-range requirements][dates]

Label current caseload with its actual as-of date. A historical caseload
figure needs history that can establish membership on the date shown. If
the source cannot do that, show the figure as unavailable. Use the
classification that applied at the time for a historical breakdown. Use a
verified correction when it is available and show an unknown classification
when the source cannot establish it.

Count late entries against the date the work happened and retain the entry
date for audit. Flag an unknown activity date and leave the entry out of dated
counts until the date can be established. For an issued period, changes can
appear in a new revision.

The charity approves and versions each metric definition. Record the
counting unit, qualifying records, date rules and treatment of missing data.
Use a new definition version when these rules change. Where a report says
it counts people, explain when the unit is a distinct case record. Count an
initial assessment once per submitted interaction with the completion tag,
even if the tag appears more than once on that interaction.

Keep the existing distinction between [current caseload and case
creations][caseload] and between [current accommodation and recorded housing
outcomes][housing]. Cases archived today are excluded from current caseload.
A later archive does not remove a qualifying case creation or observed
housing transition from its period. Show **Not tracked yet** for unresolved
worksheet measures such as ongoing caseload until the charity approves the
definition and Quick Capture can measure it.

Keep case-level CSVs separate from issued reports. Apply erasure to the
underlying case data and working figures under [ADR-016][erasure]. Retain an
issued aggregate only where the charity is satisfied it cannot identify an
individual.

The charity sets disclosure rules for the intended audience before issuing
reports. Show a withheld count separately from zero and from a measure
labelled **Not tracked yet**.

The charity can withdraw an issued revision if it poses an identification
risk. Remove access to the figures and keep a minimal record of the
withdrawal and its reason. The reporting lead considers who received the
revision and issues safer replacement figures when appropriate.

[reporting]: https://github.com/Mastek4Good/open-cms/issues/27
[dates]: https://github.com/Mastek4Good/open-cms/pull/50#issuecomment-7515123705
[caseload]: https://github.com/Mastek4Good/open-cms/issues/24#issuecomment-7514819435
[housing]: https://github.com/Mastek4Good/open-cms/issues/25#issuecomment-7514820508
[erasure]: 016-erasure-across-audit-history-and-backups.md

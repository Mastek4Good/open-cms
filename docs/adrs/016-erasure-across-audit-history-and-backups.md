# ADR-016: Preserve erasure decisions across restores

## Status

Accepted. Implementation is pending.

## Context

A backup can contain a case and its files from before an erasure. The current
erasure log is part of the case database, so restoring an older backup can
also remove the evidence of a later erasure. The app needs that evidence even
when the case database has to roll back.

## Decision

Keep erasure decisions separately from case data and make the decision record
independently recoverable. Restore case data into an isolated environment.
Apply the relevant erasure decisions and verify that the erased case data and
files are gone before reopening the service. If the operator cannot verify
the decisions or their effects, the restored service stays offline.

Simon on the Streets controls the decision record. Mastek operates and
recovers it under [ADR-015][hosting]. Limit access to authorised roles and
use a separate recovery procedure so a case database restore cannot roll the
record back. Include the record and its recovery procedure in any supplier
handover.

Record approved erasure requests and permanent purges under the charity's
retention policy. Ordinary archiving remains reversible. Match each decision
to a permanent, non-reused case ID generated independently of case contents.
The current visible case reference can contain words from a location or note
and can be reused after a case is erased.

Persist the authorised decision before starting a purge. If a purge stops
partway through, keep the case unavailable to workers and show the purge as
incomplete. A retry must be safe. Mark the purge complete only after checking
that the case data and files are gone.

Store the permanent case ID, decision time, standard reason code and
completion status in the decision record. Keep case contents and free-text
explanations out of it. Retain the matching record for as long as any
recoverable copy could contain the erased case. The charity sets the
retention period for any separate proof of erasure.

Once permanent IDs are assigned, take and test a fresh backup. Restrict
earlier backups. Use one for recovery only when the operator can verify which
records the erasure decisions apply to before reopening the service.

For sensitive case fields, retain who made a change, which field changed and
when. Omit the old and new values themselves. Keep values for operational
choices such as case status where the history needs them. Permanent erasure
still removes the case-linked audit and access history, along with the rest of
the case data. This qualifies the append-only policy in [ADR-002][audit].

Remove sensitive values already copied into the audit history while
preserving who changed what and when. Apply the same cleanup to restored data
before reopening the service.

## Recovery verification

Before reopening, Mastek verifies that the decision record is current and
complete through the recovery cutover, applies outstanding erasure decisions
to the restored copy, and records the reconciliation outcome without case
contents. A missing, stale or incomplete record blocks reopening.

The restore drill uses a fictional case erased after the backup was taken
and another case that should survive. Verify that the erased case and its
linked records and files are absent and that the other case is still usable.

This extends the [retention and erasure workflow][retention] and the
[backup and restore procedure][backups].

[audit]: 002-audit-trail.md
[hosting]: 015-hosting-and-operational-ownership.md
[retention]: ../operations/data-retention.md
[backups]: ../operations/backups.md

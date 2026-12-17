# ADR-015: Charity-owned AWS accounts operated by Mastek

## Status

Accepted. AWS account acquisition and deployment design are in progress.

## Context

[ADR-012](012-development-migration.md) establishes where development happens
and records the separate demo arrangements. Simon on the Streets needs a
hosting arrangement it can retain if its technical operator changes. The
charity relies on Mastek to operate the AWS accounts because it lacks the
technical capacity to run them itself. Quick Capture remains community-led.
Mastek provides operational continuity as volunteer availability changes.

## Decision

The AWS accounts for the live service will belong to Simon on the Streets and
be in the charity's name. Mastek will operate the accounts on the charity's
behalf through delegated access. The charity retains ownership of the service
domain and emergency recovery access. A named charity representative must be
able to recover account control, appoint a replacement supplier and arrange
access to backups and recovery keys.

Simon on the Streets authorises go-live and approves each planned production
release before Mastek deploys it. The charity also approves material changes
to where or how live case data is handled. An agreed emergency procedure can
authorise Mastek to contain an incident or roll back a failed release and then
notify the charity. Release cadence will depend on feedback and volunteer
capacity.

The `open-cms` repository validates the application. A separate infrastructure
repository owns the AWS deployment design, including service and region
choices. It records the exact application revision to release and the
rollback procedure. Merging into `open-cms` `main` does not trigger a live
deployment.

Keep deployment configuration, release history and operating instructions
accessible to the charity and share them as openly as their contents allow.
Keep secrets and access credentials in the designated secure stores. A
replacement supplier must be able to take over using the materials and
recovery access the charity controls.

Mastek rehearses releases and recovery in a separate environment with
fictional data, separate access, secrets and storage. The live environment
needs its own restore drill before the charity authorises real case data.

Mastek monitors the service, checks backups, runs restore drills and leads the
technical response to incidents. Mastek alerts the charity when an incident
threatens service or data. The charity decides what to communicate to staff
and affected people. Record named contacts and agreed support hours in the
operating guide.

AWS credits are intended to cover hosting costs so the charity pays nothing
while the credits cover usage. Mastek monitors costs and alerts the charity
before projected usage exceeds the available credits or agreed budget. AWS,
Simon on the Streets and Mastek will work together to make best use of the
credits and seek to maintain them. The charity approves any spend it would
incur.

The fictional-data demo remains separate under the arrangements in
[ADR-012](012-development-migration.md) and
[ADR-009](009-shared-demo-account.md). The live deployment must satisfy the
[deployment requirements](../operations/deployment.md) and the
[go-live checklist](../operations/go-live-checklist.md).

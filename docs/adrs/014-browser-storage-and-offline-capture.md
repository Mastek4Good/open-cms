# ADR-014: Save drafts privately before submitting casework

## Status

Accepted. The first implementation will cover the interaction form.

## Context

Outreach workers can lose signal while recording a case or interaction. The
current browser drafts can survive the session that created them, and the
service worker attempts to cache authenticated responses. On a shared phone,
that can expose information to the next person using the browser.

## Decision

Keep changes awaiting a save in the open page for the current worker. Limit
the service worker cache to public app assets. Defer a persistent offline
queue until the charity confirms the need and agrees how phones and local
data will be protected.

Show the worker whether changes are unsaved, saving, saved or failed. Show
success after the server confirms the save. If a save fails, keep the draft
on the page so the worker can retry. Warn before leaving with unsaved changes
and let the worker stay or leave. Leaving discards the local draft. A request
already sent may still complete on the server.

The page stays marked as unsaved while any form has unsaved or unconfirmed
changes. If saving one form would replace the page, preserve the other drafts
or warn before discarding them.

Autosave work in progress to the server as a [draft][draft] after a short
pause, with a manual way to save it sooner. Only the worker who created the
draft can reopen it after closing or reloading the page. For an existing case,
the worker must still have access to it. Changes made offline stay in the open
page until the server confirms a save. Draft changes stay out of the case
record, case history and reporting until the worker explicitly submits them.
The interface distinguishes a saved draft from successful submission.

A worker can keep several drafts and discard any of them. Save typed text,
form selections and any transcript already returned. Files and original audio
stay in the open page and follow the form's existing rules at submission.
Tell the worker if a file or recording still needs their attention, including
when reopening a draft that had one selected.

Remove the draft after successful submission. Treat a retry after a lost
response as the same submission, so it creates one record and one set of
history and reporting effects. If a newer draft or live record exists, stop
the conflicting save or submission, preserve the worker's changes and let
them choose what to keep.

Expire abandoned drafts under the charity's agreed retention policy. When
a case is permanently erased, erase its linked drafts too. Preserve the
protection required for sensitive case fields while their values are in a
draft, and apply the existing [production security controls][security].

## Rollout

Start with the interaction form. On a phone, verify that a worker can lose
signal, reconnect, reopen a confirmed draft and submit it once. Then extend
the same flow to new cases, notes and edits. Unsaved-change warnings apply
across case forms, including forms that still require a manual save.

## Consequences

Closing or reloading the page can lose changes since the last confirmed draft
save. The app can show its own warning for navigation it controls. The browser
controls the warning for closing or reloading the tab and can omit it,
especially when a phone closes the browser in the background.
[Browser warning behaviour][beforeunload]

Rollout must clear case responses and drafts left in browser storage by
previous versions, so the policy also protects returning workers.

[beforeunload]: https://developer.mozilla.org/en-US/docs/Web/API/Window/beforeunload_event
[draft]: ../../GLOSSARY.md#draft
[security]: ../operations/security-controls.md

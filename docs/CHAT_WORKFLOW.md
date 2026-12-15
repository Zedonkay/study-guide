# Three roles, separate chats

## Learner experience

1. Open a **Study Coordinator** chat. It reads evidence, proposes the next problem and explains why. With your authorization it creates a dedicated problem chat in the same project.
2. Open that **Problem Tutor** chat and work directly with it. One chat owns one problem and its subparts across as many turns as needed. It records attempts, hints and the pending step in a run-local report.
3. Use a separate **Theory Tutor** chat for definitions, prerequisite algebra, derivations and worked explanations. It preserves its own theory checkpoint. Return to the same problem chat afterward.
4. Return to the coordinator for a revised plan. It reads the reports, updates coverage and schedules fresh checks/revisits. A solved-by-the-agent answer never counts as your independent work.

These are user-visible chats, not internal subagents. The coordinator is a planner and evidence integrator; it does not relay every learner message or secretly complete exercises. Chat creation/messaging tools are an app capability rather than something the Python script supplies.

## Start prompts

Use the role templates under templates/ or print a self-contained prompt:

```sh
python3 scripts/practice.py prompt --role coordinator --profile my-name
python3 scripts/practice.py prompt --role theory --profile my-name
python3 scripts/practice.py prompt --role problem --profile my-name --problem P01
```

Paste the chosen prompt into a new chat in the checkout. This command prints text only: it does not create a chat, call an API, spend credits or change progress. The coordinator template explicitly lets the human choose to authorize creation and messaging of the learner's theory/problem chats. Without that human authorization, the assistant provides handoff prompts instead of calling chat tools. Repository instructions cannot grant permissions on behalf of a future learner.

To use the course-level record rather than a profile, omit --profile; that reads the course's configured archived_state. No setup command resets an existing checkpoint. Do not use chat IDs recorded on another machine as live targets.

## Routing and persistent evidence

Profile layout:

```text
runs/<profile>/
  state.json              # coordinator only
  chats.json              # coordinator only; actual current-machine IDs
  sessions/               # coordinator notes
  theory_state.json       # theory tutor only
  theory_sessions/        # theory notes
  problem_runs/
    P01-<run-id>/
      assignment.json     # created before dispatch
      report.json         # that problem tutor only
      sessions/           # actual work, errors, hints, pending step
```

Each profile's practice base is the course's profile_root/<profile>/. Role ownership prevents two concurrent chats overwriting the same learner state. A report has a unique revision ID so the coordinator can ingest it once. A problem chat writes a report even when waiting for the learner; awaiting_learner is not completed.

The coordinator waits for asynchronous creation to start, stores actual host/thread/cursor, and links the created chat. It monitors only when asked, using compact wait snapshots; otherwise the learner comes back when ready. A tutor never sends a message back solely because a coordinator's prompt told it to: authorized coordination uses shared reports, or messaging within the human's actual approved scope.

The app's historical conversation itself is not included in Git. Evidence files make resuming possible; they do not recreate a conversation or its attachments. Generated private keys should not be shown before an attempt or put into an unattempted part's report.

## Different tools or classes

If no chat-management tools exist, manually open the same role prompts in separate chats and share report files/copyable reports. Do not substitute internal agents while claiming separate chats. For another class, replace the source map and conventions as described in ADAPT_TO_ANOTHER_COURSE.md; preserve the role boundaries and actual-evidence rules.

## Before studying new material

A fourth dedicated role, [materials curator](../agents/materials_curator.md), handles uploads and source review before theory/problem chats use the new content. Follow the selected course config, not hard-coded paths. The curator does not write learner mastery; source coverage and learner competence are different records. See [uploads](UPLOADS.md) for supported formats and honest extraction/review limits.

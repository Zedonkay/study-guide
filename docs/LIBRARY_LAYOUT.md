# Where things live

The root is the reusable toolkit. All class-specific material lives under `courses/`.

```text
README.md                       Start here
AGENTS.md                       Assistant routing and rules
course.json                     Default course selection only
agents/                         Coordinator, theory, problem, intake roles
scripts/                        Portable setup, intake and checks
templates/                      Copyable launch prompts / report examples
docs/                           How to upload, study, adapt and reproduce
tests/                          Workflow tests in disposable libraries
courses/
  <course-id>/                  Created by scripts/materials.py new
    README.md                   Human course landing page
    course.json                 Canonical paths and course conventions
    materials/
      inbox/                    New local uploads waiting for intake (ignored)
      intake/                   Imported originals, search text, review ledger
    notes/                      Reader, technical reference and source audit
    practice/                   Problem bank, exam map, course-level learner state
      sources/                  Practice exams and topic notes
      problems/                 Source-keyed problem packets
      sessions/                 Practice evidence
    theory/                     Theory workflow, curriculum, theory checkpoint
    artifacts/                  Built study outputs (PDFs etc.)
runs/                           Learner private profiles (ignored)
tmp/                            Temporary renders (ignored)
```

Each course gets its own folder and config. Root `course.json` selects the default; commands can explicitly choose `--course <id>` without changing that selection. Role instructions follow the selected config; they must not import one course's assumptions into another.

Learners use ignored `runs/<course>/<profile>/` according to the selected course configuration. Problem chats own their run-local evidence, theory tutor owns theory evidence, and coordinator owns shared practice progress. New-course intake begins with no learner mastery or verified source coverage.

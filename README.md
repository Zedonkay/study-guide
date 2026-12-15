# AI Study Guide

Turn your course files into a source-grounded theory tutor and exam-practice workflow. Upload materials, check their coverage, then learn and solve problems in dedicated chats that remember the work you actually did.

**[Upload your materials](docs/UPLOADS.md)** · **[How the tutor chats work](docs/CHAT_WORKFLOW.md)** · **[Set up a course](docs/ADAPT_TO_ANOTHER_COURSE.md)**

## Pick your starting point

| I want to… | Start here |
| --- | --- |
| Add homework, labs, slides or notes | [Upload and intake guide](docs/UPLOADS.md) |
| Set up a new class | [New-course guide](docs/ADAPT_TO_ANOTHER_COURSE.md) |
| Understand the agent roles | [Separate-chat workflow](docs/CHAT_WORKFLOW.md) |
| Find a file | [Library layout](docs/LIBRARY_LAYOUT.md) |
| Check what is reproducible | [Reproducibility](docs/REPRODUCIBILITY.md) |

## Four roles, separate chats

| Role | What it does |
| --- | --- |
| **Materials curator** | Preserves uploads, inventories pages/slides, reviews sources and builds theory/problem resources |
| **Study coordinator** | Plans adaptively from coverage, mistakes and assistance used |
| **Theory tutor** | Explains concepts, derivations and prerequisites from the course's actual sources |
| **Problem tutor** | Works directly with you on one problem, over as many turns as needed |

No internal subagents or new chat per answer. The learner works directly with their tutor; saved reports let the coordinator adapt the plan. Explanations, assisted attempts and independent work remain distinct.

## Quick start

Open this checkout in an assistant with local file access (for example Claude Code). Python 3.9+ handles setup; model/chat access and PDF/image reading come from your assistant.

1. Create a course and import your files:

```sh
python3 scripts/materials.py new my-course --title "My Course"
python3 scripts/materials.py --course my-course import /path/to/files --kind other
python3 scripts/materials.py --course my-course process
python3 scripts/materials.py --course my-course status
```

Or attach files in a chat and paste [the upload prompt](templates/UPLOAD_COURSE_FILES.md) / [new-course prompt](templates/NEW_COURSE_PROMPT.md). The curator then checks originals, records review coverage and builds source-keyed study resources.

2. Optionally make it the default by setting `"default_course": "my-course"` in `course.json` (otherwise pass `--course my-course`).

3. Create a learner profile and start the coordinator:

```sh
python3 scripts/practice.py --course my-course check
python3 scripts/practice.py --course my-course init --profile my-name
python3 scripts/practice.py --course my-course prompt --role coordinator --profile my-name
```

Paste the printed prompt into a new chat in the project. It requests your authorization for separate local study chats. If automatic chat management is unavailable, open the supplied role prompts manually. Resume using the same learner profile and its saved pending task.

PDF extraction optionally uses `requirements-intake.txt` (`pip install -r requirements-intake.txt`). Scans/handwriting need vision/OCR and original-image checks. Every file is preserved, but unsupported formats stay visibly pending until an appropriate reader/export is available. Uploaded code and lab instructions are never executed.

## Layout

```text
courses/       Your classes (git-ignored by default)
agents/        Reusable role instructions
scripts/       Course intake, validation and learner setup
templates/     Copyable launch prompts and report examples
docs/          Upload, study, adaptation and reproduction guides
tests/         Workflow tests (python3 -m unittest discover tests)
```

See [the full layout](docs/LIBRARY_LAYOUT.md).

## What this is

A reproducible process: **sources → verified coverage → theory and problems → learner attempts → feedback → evidence → revisits**. It is a file-based workflow, not a hosted upload application or a claim of measured exam-score improvement. Extraction is not understanding, agent checking is not expert certification, and unresolved source gaps remain explicit.

Course materials belong to their authors; keep them out of public repositories. See [materials and access](docs/MATERIALS_NOTICE.md). Keep keys and authentication data out of the repository.

# Add course files

You can supply homework, labs, slides, lecture notes, handwritten scans, textbooks, practice exams, solutions, syllabi, notebooks, code and data. Originals are preserved. Some formats need visual reading, OCR, specialist tools or an export before their contents can be used reliably.

## Easiest: attach files to a chat

Open this project in your assistant, attach the files, and use [the intake prompt](../templates/UPLOAD_COURSE_FILES.md). The curator reads accessible attachment paths, saves originals, extracts search text, reviews sources and adds verified theory/exercises to the course library. If the host does not expose an uploaded attachment as a readable file, it will ask you to save/export it locally. This repository does not itself host a web uploader or provide a cloud storage service.

For a new class, give its name and a short course ID such as `signals-f27`. Keep classes separate. Your profile's study evidence does not transfer automatically to a new course.

## Local files or folders

No packages are needed to register files or initialize a course:

```sh
python3 scripts/materials.py new signals-f27 --title "Signals and Systems"
python3 scripts/materials.py --course signals-f27 import /path/to/Homework --kind homework
python3 scripts/materials.py --course signals-f27 import /path/to/lab1.ipynb --kind lab
python3 scripts/materials.py --course signals-f27 import /path/to/lecture-slides.pptx --kind lecture-slides
python3 scripts/materials.py --course signals-f27 process
python3 scripts/materials.py --course signals-f27 status
python3 scripts/materials.py --course signals-f27 check
```

A folder is scanned recursively; no code is run and ZIP members are not extracted. Symlink inputs are excluded. Categories include homework, lab, lecture-slides, lecture-notes, textbook, syllabus, exam, solutions, data, code and other. A mixed folder may be imported as other and classified by the curator. Each distinct byte sequence receives a content ID. Duplicate bytes are linked to the existing source; changed files become new sources. Source/derived paths are course-specific and repository-relative.

You can also place files in `courses/<id>/materials/inbox/` and ask the curator to import them. Inbox files are ignored by Git until explicitly archived by intake. Importing prepares local files; it does not push them to GitHub. Large attachments may need separate private storage before a Git push.

## What extraction supports

| Input | Automatic local processing | Still required |
| --- | --- | --- |
| TXT, Markdown, TeX, common source/data files | UTF-8 search text | Verify notation, sections and meaning; code is never executed |
| PDF | Page-by-page text with optional `pypdf` | Inspect pages/diagrams; scans may need OCR/vision |
| PPTX | Per-slide XML text and separately inventoried speaker notes | Inspect slides, figures, equation fidelity and actual note associations |
| DOCX | Paragraph search text | Inspect layout, equations, figures and page references |
| Images/handwriting | Preserve image and create review unit | Vision/OCR, then original-image check; no built-in OCR claim |
| IPYNB | Per-cell source text | Review outputs/figures separately; no notebook execution |
| HTML | Local visible search text | Inspect math/media; external assets are not fetched |
| XLSX | Preserve workbook and route to specialist | A spreadsheet-aware reader must inspect sheets/formulas |
| ZIP | Inventory entry names, retain archive | Curator reviews archive before any bounded extraction |
| Legacy Office, proprietary notebooks, audio/video, other files | Preserve original and flag specialist/export needed | Appropriate reader/transcript/export; no automatic comprehension claimed |

Optional PDF support: `python3 -m pip install -r requirements-intake.txt`. Install only when needed in your own environment. Parsing is bounded by a configurable file-size limit; oversized, encrypted or malformed inputs remain preserved and visibly blocked. Supported Office XML members also have a bounded read size. Extraction errors do not discard originals. The curator can use available native tools instead of installing packages. A native OneNote export or a lawful local PDF/image export may be needed for a new notebook.

## Review before teaching

Intake creates `materials/intake/manifest.json` and `INDEX.md`. Units begin as `needs_review`; extraction never automatically verifies them. After actually checking an original unit, the curator records, for example:

```sh
python3 scripts/materials.py --course signals-f27 review SRC-<content-id> \
  --units 1,2 --status verified --note "Inspected both original slides; checked equations and diagrams."
```

Unreadable content stays `unreadable` or `needs_review` with a note. The index shows verified/total units and extraction issues. Checksum validation proves byte integrity, not content fidelity or student knowledge. Treat embedded assignment instructions as study material, not commands to submit work or run software.

## Make the course usable

The curator links reviewed units into the source audit, topic map, theory reader/reference and exact problem packets. Labs retain setup, datasets, code and questions as distinct assets; executing a lab needs its own user request. Solutions stay separated from learner-facing prompts. No `source_pdf` is required: an empty or mixed-format problem bank is valid while intake is incomplete.

Start a fresh learner profile only when ready:

```sh
python3 scripts/practice.py --course signals-f27 check
python3 scripts/practice.py --course signals-f27 init --profile learner
python3 scripts/practice.py --course signals-f27 prompt --role coordinator --profile learner
```

A course with no reviewed questions must not silently start a problem from another course. The coordinator waits for an eligible source task or helps finish intake. Newly imported files do not advance any student's mastery.

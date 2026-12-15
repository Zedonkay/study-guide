# Use this for another class

Start with [uploading course files](UPLOADS.md). New classes get their own `courses/<id>/` folder and config; there is no need to copy or rename another course. The toolkit and agent roles stay reusable at the root.

## Create and populate a course

```sh
python3 scripts/materials.py new signals-f27 --title "Signals and Systems"
python3 scripts/materials.py --course signals-f27 import /path/to/course-files --kind other
python3 scripts/materials.py --course signals-f27 process
python3 scripts/materials.py --course signals-f27 status
```

Or attach files in a new intake chat using [the curator prompt](../templates/UPLOAD_COURSE_FILES.md). Give the course name/ID so files cannot be mixed with another class. Originals are copied intact, changed revisions get new content IDs, and duplicate bytes are not duplicated.

## Have the curator build the learning resources

The [curator role](../agents/materials_curator.md) inventories actual files/units, checks original equations and figures, records uncertainty, and then builds:

- A source audit and coverage map, including unreadable/missing portions.
- A curriculum with the course's actual notation, methods and prerequisites.
- A reader/reference from reviewed lecture material.
- Source-keyed problem packets from homework, labs, lecture practice and exams.
- Separately labeled solutions, rubrics, generated variants and uncertain exam clues.

A new course begins with empty resources and no coverage/mastery claims. Its problem bank can have zero tasks or mixed-format sources; it does not require a single primary PDF. Use templates/problem_bank.example.json as a shape example and include reviewed source/unit locators on each real packet. No formulas, chat IDs or learner evidence transfer from one class to another.

Set the course config's first_problem only after a valid reviewed task exists. Do not invent placeholder exercises to pass a setup check. Parsed text and automated integrity checks are not a content audit. Unsupported formats stay pending until a suitable specialist tool/export is available.

## Start a learner

```sh
python3 scripts/materials.py --course signals-f27 check
python3 scripts/practice.py --course signals-f27 check
python3 scripts/practice.py --course signals-f27 init --profile my-name
python3 scripts/practice.py --course signals-f27 prompt --role coordinator --profile my-name
```

The resulting profile belongs to that course. Start separate coordinator, theory and problem chats using the printed prompts and explicit human authorization. Preserve role boundaries: curator owns sources/resources, coordinator owns shared practice evidence, theory owns theory evidence, and each problem tutor owns its run-local reports. Do not use internal subagents or silently reuse historical app chat IDs.

You can change the default by editing root course.json's default_course; explicit --course overrides it. Keep another learner's records intact. For fuller assistant-led adaptation use [the new-course prompt](../templates/NEW_COURSE_PROMPT.md).

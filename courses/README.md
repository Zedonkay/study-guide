# Course library

Each class lives in its own folder here, created with:

```sh
python3 scripts/materials.py new <course-id> --title "Course title"
```

Each class has its own configuration, source inventory, notes, practice bank and study checkpoints. Root `course.json` selects the default course; an explicit `--course <id>` always takes precedence.

Course folders are git-ignored in this toolkit repository so instructor materials and personal study records are not published by accident. See [materials and access](../docs/MATERIALS_NOTICE.md).

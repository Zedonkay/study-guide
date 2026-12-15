"""Shared, repository-relative course routing (standard library only)."""
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]

def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))

def slug(value):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', value):
        raise ValueError('Use 1-64 letters, numbers, underscores or hyphens, starting with a letter or number.')
    return value

def inside(base, relative):
    path = (Path(base) / relative).resolve()
    if not path.is_relative_to(ROOT):
        raise ValueError('Path escapes repository: ' + str(relative))
    return path

def course(identifier=None):
    if identifier is None:
        identifier = read(ROOT / 'course.json').get('default_course')
        if not identifier:
            raise ValueError('No default course. Run: python3 scripts/materials.py new <course-id> --title "Course title", then pass --course <course-id> or set default_course in course.json.')
    directory = ROOT / 'courses' / slug(identifier)
    return directory, read(directory / 'course.json')

def write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.tmp')
    temp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    temp.replace(path)

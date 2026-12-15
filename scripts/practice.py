#!/usr/bin/env python3
"""Portable setup and validation for source-grounded practice (Python 3.9+)."""
import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import sys

from library import ROOT, course

COURSE_ID = None

def read(path):
    return json.loads(path.read_text(encoding='utf-8'))

def inside(base, relative):
    path = (base / relative).resolve()
    if not path.is_relative_to(ROOT):
        raise ValueError('Path escapes repository: ' + relative)
    return path

def load():
    _, cfg = course(COURSE_ID)
    bank_path = inside(ROOT, cfg['problem_bank'])
    return cfg, read(bank_path), bank_path.parent

def profile_path(cfg, name):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', name):
        raise ValueError('Profile must be 1-64 letters, numbers, underscores or hyphens; start with a letter or number.')
    return inside(ROOT, cfg['profile_root']) / name

def check():
    cfg, bank, base = load()
    for role, relative in cfg.get('agent_roles', {}).items():
        if not inside(ROOT, relative).is_file():
            raise ValueError('Missing role: ' + role)
    if not inside(ROOT, cfg['chat_workflow']).is_file():
        raise ValueError('Missing chat workflow.')
    for key in ['practice_workflow','exam_map','archived_state','source_manifest','lecture_index','reader','reference','audit']:
        if not inside(ROOT, cfg[key]).is_file():
            raise ValueError('Missing ' + cfg[key])
    ids = [p['id'] for p in bank['problems']]
    if len(ids) != len(set(ids)):
        raise ValueError('Problem IDs must be present and unique.')
    if cfg.get('first_problem') is not None and cfg['first_problem'] not in ids:
        raise ValueError('First problem is absent from bank.')
    if bank.get('problem_count', len(ids)) != len(ids):
        raise ValueError('Problem count mismatch.')
    if 'points' in bank and sum(p.get('points', 0) for p in bank['problems']) != bank['points']:
        raise ValueError('Point total mismatch.')
    if bank.get('source_pdf') and not inside(base, bank['source_pdf']).is_file():
        raise ValueError('Missing practice PDF.')
    for problem in bank['problems']:
        if not inside(base, problem['packet']).is_file():
            raise ValueError('Missing packet ' + problem['id'])
    manifest_path = inside(ROOT, cfg['source_manifest'])
    for source in read(manifest_path)['sources']:
        # Manifest paths are relative to the manifest folder's parent unless path_base is "repository".
        p = inside(ROOT if source.get('path_base') == 'repository' else manifest_path.parent.parent, source['local_path'])
        data = p.read_bytes()
        if hashlib.sha256(data).hexdigest() != source['sha256']:
            raise ValueError('Source checksum differs: ' + str(p.relative_to(ROOT)))
        if len(data) != source['bytes']:
            raise ValueError('Source size differs: ' + str(p.relative_to(ROOT)))
    print('OK: course configuration, %d unique problem packets and source hashes.' % len(ids))
    print('This checks integrity and routing, not mathematical correctness or learning outcomes.')

def init(name):
    cfg, bank, _ = load()
    directory = profile_path(cfg, name)
    # Refuse overwrite even if a previous attempt created only part of a profile.
    directory.mkdir(parents=True, exist_ok=False)
    for child in ['sessions', 'theory_sessions', 'problem_runs']:
        (directory / child).mkdir()
    state = {
        'schema_version': 1, 'created': str(date.today()), 'profile': name,
        'course_id': cfg['course_id'], 'mode': 'coordinator_with_separate_problem_chats',
        'owner_chat': None, 'learner_baseline': 'Unknown; ask learner or use their explicit description.',
        'active_problem': None, 'next_problem': cfg['first_problem'],
        'pending_prompt': None, 'attempts': [],
        'topic_coverage': {p['topic']: {'status': 'unseen', 'independent_successes': 0, 'revisit': True} for p in bank['problems']},
        'ingested_report_ids': [],
        'coordinator_note': 'Coordinator owns this state; problem chats own run-local reports; theory chat owns theory_state.json. Do not copy evidence from other learners.'
    }
    (directory / 'state.json').write_text(json.dumps(state, indent=2) + '\n', encoding='utf-8')
    (directory / 'chats.json').write_text(json.dumps({'schema_version': 1, 'coordinator': None, 'theory': None, 'problems': {}, 'messaging_authorization': None}, indent=2) + '\n', encoding='utf-8')
    (directory / 'theory_state.json').write_text(json.dumps({'schema_version': 1, 'profile': name, 'current_topic': None, 'pending_question': None, 'evidence': []}, indent=2) + '\n', encoding='utf-8')
    print('Created ' + str(directory.relative_to(ROOT)))
    print('Tell your assistant: Read AGENTS.md. Use course ' + cfg['course_id'] + ' and start practice using profile ' + name + '.')

def status(name):
    cfg, _, _ = load()
    path = profile_path(cfg, name) / 'state.json' if name else inside(ROOT, cfg['archived_state'])
    state = read(path)
    print('State: ' + str(path.relative_to(ROOT)))
    print('Active: ' + str(state.get('active_problem')))
    print('Next: ' + str(state.get('next_problem')))
    print('Pending: ' + str(state.get('pending_prompt')))
    print('Recorded attempts: ' + str(len(state.get('attempts', []))))
    for topic, evidence in state.get('topic_coverage', {}).items():
        print('  %s: %s' % (topic, evidence.get('status', 'unknown')))

def prompt(role, name, problem_id):
    cfg, bank, _ = load()
    if name:
        base = profile_path(cfg, name)
        if not (base / 'state.json').is_file():
            raise ValueError('Initialize the profile before printing a launch prompt.')
        learner = 'Use profile ' + name + ' at ' + str(base.relative_to(ROOT)) + '.'
    else:
        learner = 'Use the selected course only; preserve existing learner progress and do not reuse historical app chat IDs.' if role == 'intake' else 'Use the course-level learner checkpoint; preserve actual progress and do not reuse historical app chat IDs.'
    templates = {'coordinator': 'START_PRACTICE_COORDINATOR.md', 'theory': 'START_THEORY_TUTOR.md', 'problem': 'START_PROBLEM_TUTOR.md', 'intake': 'UPLOAD_COURSE_FILES.md'}
    template = (ROOT / 'templates' / templates[role]).read_text(encoding='utf-8')
    template = template.replace('<profile-name>', name or 'course-level record')
    if role == 'problem':
        if not problem_id or problem_id not in {p['id'] for p in bank['problems']}:
            raise ValueError('Choose a valid --problem from the source bank.')
        template = template.replace('<problem-id>', problem_id).replace('<assigned-run-path>', 'Create a unique run under this learner base/problem_runs; do not overwrite another run')
    print('Selected course: ' + cfg['course_id'] + '. Read courses/' + cfg['course_id'] + '/course.json.\n' + learner + '\n\n' + template)


def main():
    global COURSE_ID
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--course', help='Course ID; defaults to course.json selection.')
    subs = parser.add_subparsers(dest='command', required=True)
    subs.add_parser('check')
    init_parser = subs.add_parser('init')
    init_parser.add_argument('--profile', required=True)
    status_parser = subs.add_parser('status')
    status_parser.add_argument('--profile')
    prompt_parser = subs.add_parser('prompt', help='Print a separate-chat role prompt; no API calls or state changes.')
    prompt_parser.add_argument('--role', required=True, choices=['coordinator', 'theory', 'problem', 'intake'])
    prompt_parser.add_argument('--profile')
    prompt_parser.add_argument('--problem')
    args = parser.parse_args()
    COURSE_ID = args.course
    try:
        if args.command == 'check': check()
        elif args.command == 'init': init(args.profile)
        elif args.command == 'prompt': prompt(args.role, args.profile, args.problem)
        else: status(args.profile)
    except (OSError, ValueError, KeyError) as exc:
        print('Error: ' + str(exc), file=sys.stderr)
        return 1
    return 0

if __name__ == '__main__':
    sys.exit(main())

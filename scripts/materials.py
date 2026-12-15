#!/usr/bin/env python3
"""Import course files, extract bounded search text, and track explicit source review."""
import argparse
from datetime import datetime, timezone
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import shutil
import sys
import zipfile
import xml.etree.ElementTree as ET
from library import ROOT, course, inside, read, slug, write

KINDS = ['homework','lab','lecture-slides','lecture-notes','textbook','syllabus','exam','solutions','data','code','other']
TEXT = {'.txt','.md','.rst','.csv','.tsv','.json','.yaml','.yml','.tex','.py','.m','.sv','.v','.c','.cpp','.h','.js','.ts','.r','.jl'}
IMAGES = {'.png','.jpg','.jpeg','.webp','.tif','.tiff','.heic','.gif','.bmp'}
MAX_MEMBER = 20 * 1024 * 1024

def now(): return datetime.now(timezone.utc).isoformat()

def digest(path):
    result=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024*1024),b''):result.update(chunk)
    return result.hexdigest()
def relative(path): return Path(path).relative_to(ROOT).as_posix()

def empty_state(course_id):
    return {'schema_version':1,'course_id':course_id,'mode':'coordinator_with_separate_problem_chats','active_problem':None,'next_problem':None,'pending_prompt':None,'attempts':[],'topic_coverage':{},'ingested_report_ids':[]}

def initialize(identifier, title):
    identifier=slug(identifier); base=ROOT/'courses'/identifier
    base.mkdir(parents=True, exist_ok=False)
    for name in ['materials/inbox','materials/intake/originals','materials/intake/extracted','notes','practice/problems','practice/sources','practice/sessions','theory','artifacts']:
        (base/name).mkdir(parents=True, exist_ok=True)
    placeholders={
        'README.md':f'# {title}\n\nNew course; no source coverage or learner mastery established. Start with docs/UPLOADS.md at the repository root.\n',
        'materials/INDEX.md':'# Course sources\n\nSee intake/INDEX.md for imported files and review coverage. No material reviewed yet.\n',
        'notes/READER.md':'# Course reader\n\nPending source review and synthesis. Do not teach this placeholder as extracted course content.\n',
        'notes/REFERENCE.md':'# Technical reference\n\nPending verified source coverage.\n',
        'notes/SOURCE_AUDIT.md':'# Source audit\n\nNo sources verified yet. Track page/slide/image review in materials/intake/manifest.json.\n',
        'practice/EXAM_MAP.md':'# Exam map\n\nNo confirmed exam guidance. Map verified syllabus/exam information without inventing coverage.\n',
        'theory/WORKFLOW.md':'# Theory workflow\n\nUse agents/theory_tutor.md and this course configuration. Read verified originals before teaching; preserve uncertainty.\n',
        'theory/CURRICULUM.md':'# Curriculum\n\nPending review of syllabus and source material.\n'}
    for path,text in placeholders.items(): (base/path).write_text(text,encoding='utf-8')
    write(base/'practice/state.json',empty_state(identifier))
    write(base/'theory/progress.json',{'schema_version':1,'current_topic':None,'evidence':[]})
    write(base/'practice/problem_bank.json',{'schema_version':1,'problem_count':0,'problems':[]})
    write(base/'practice/sources/manifest.json',{'schema_version':1,'sources':[]})
    write(base/'materials/intake/manifest.json',{'schema_version':1,'course_id':identifier,'sources':[]})
    paths={'practice_workflow':'docs/CHAT_WORKFLOW.md','exam_map':relative(base/'practice/EXAM_MAP.md'),'problem_bank':relative(base/'practice/problem_bank.json'),'archived_state':relative(base/'practice/state.json'),'source_manifest':relative(base/'practice/sources/manifest.json'),'lecture_index':relative(base/'materials/INDEX.md'),'reader':relative(base/'notes/READER.md'),'reference':relative(base/'notes/REFERENCE.md'),'audit':relative(base/'notes/SOURCE_AUDIT.md'),'theory_workflow':relative(base/'theory/WORKFLOW.md'),'theory_progress':relative(base/'theory/progress.json'),'curriculum':relative(base/'theory/CURRICULUM.md'),'intake_manifest':relative(base/'materials/intake/manifest.json')}
    write(base/'course.json',dict(schema_version=1,course_id=identifier,title=title,first_problem=None,profile_root='runs/'+identifier,materials_visibility='private',agent_roles={'coordinator':'agents/coordinator.md','theory':'agents/theory_tutor.md','problem':'agents/problem_owner.md','intake':'agents/materials_curator.md'},chat_workflow='docs/CHAT_WORKFLOW.md',delegation_mode='separate_learner_facing_chats',**paths))
    refresh(base,read(base/'materials/intake/manifest.json'))
    print('Created '+relative(base)+'. Default course unchanged.')

def paths(identifier):
    base,cfg=course(identifier); manifest=inside(ROOT,cfg['intake_manifest'])
    return base,manifest

class Lock:
    def __init__(self,path):self.path=path.with_suffix('.lock')
    def __enter__(self):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        self.handle=self.path.open('x');self.handle.write(now());self.handle.close();return self
    def __exit__(self,*args):self.path.unlink()

def refresh(base, manifest):
    lines=['# Uploaded course materials','','Imported originals are preserved. Extracted text is a search aid; verified means an explicit source review, not automatic extraction.','','| ID | Category | File | Extraction | Review |','| --- | --- | --- | --- | --- |']
    for s in manifest['sources']:
        verified=sum(u['review']=='verified' for u in s.get('units',[]));total=len(s.get('units',[]))
        name=s['filename'].replace('|','\\|').replace('\n',' ')
        lines.append(f"| {s['id']} | {s['kind']} | {name} | {s.get('extraction','pending')} | {verified}/{total} units verified |")
    (base/'materials/intake/INDEX.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')

def import_files(identifier, inputs, kind):
    base,path=paths(identifier)
    files=[]
    for name in inputs:
        p=Path(name).expanduser()
        if p.is_symlink():raise ValueError('Symlink inputs are not imported: '+str(p))
        if p.is_dir():files.extend(x for x in sorted(p.rglob('*')) if x.is_file() and not x.is_symlink() and x.name!='.DS_Store')
        elif p.is_file():files.append(p)
        else:raise ValueError('Input file does not exist: '+str(p))
    # Never import the intake store into itself recursively.
    store=(base/'materials/intake').resolve()
    if any(x.resolve().is_relative_to(store) for x in files):raise ValueError('Do not reimport the intake store.')
    with Lock(path):
        manifest=read(path)
        for p in files:
            checksum=digest(p)
            existing=next((s for s in manifest['sources'] if s['sha256']==checksum),None)
            if existing:
                if p.name not in existing['aliases']:existing['aliases'].append(p.name)
                print('Already imported: '+existing['id']+' ('+p.name+')');continue
            sid='SRC-'+checksum[:16]
            dest=store/'originals'/sid/p.name;dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(p,dest)
            assert digest(dest)==checksum
            manifest['sources'].append({'id':sid,'filename':p.name,'aliases':[p.name],'kind':kind,'path':relative(dest),'sha256':checksum,'bytes':dest.stat().st_size,'imported_at':now(),'extraction':'pending','units':[],'issues':[]})
            # Persist each completed import so interruption is resumable.
            write(path,manifest)
            print('Imported '+sid+' ('+p.name+')')
        write(path,manifest);refresh(base,manifest)

def xml_text(blob):
    root=ET.fromstring(blob)
    return '\n'.join(''.join(n.itertext()) for n in root.iter() if n.tag.rsplit('}',1)[-1] in ['p','tr'])

def member(z,name):
    if z.getinfo(name).file_size>MAX_MEMBER:raise ValueError('Office XML member exceeds bounded extraction size.')
    return z.read(name)

def extract_file(p,limit):
    suffix=p.suffix.lower()
    if p.stat().st_size>limit:return [],'blocked',['File exceeds extraction size limit; inspect in a suitable tool. Original preserved.']
    if suffix=='.pdf':
        try:from pypdf import PdfReader
        except ImportError:return [],'blocked',['PDF extraction needs optional pypdf, or the assistant PDF tool. Original preserved; not reviewed.']
        r=PdfReader(p)
        if r.is_encrypted:return [],'blocked',['Encrypted PDF: provide an accessible export; no bypass attempted.']
        units=[];issues=[]
        for i,page in enumerate(r.pages,1):
            try:text=page.extract_text() or ''
            except Exception as exc:text='';issues.append('Page '+str(i)+': '+type(exc).__name__)
            units.append(('page',i,text))
        return units,'extracted',issues+(['Some pages have little/no text: inspect images or OCR before review.'] if any(len(t.strip())<30 for _,_,t in units) else [])
    if suffix in ['.pptx','.docx','.xlsx']:
        with zipfile.ZipFile(p) as z:
            entries=z.infolist()
            if len(entries)>10000 or sum(i.file_size for i in entries)>limit*4:
                return [],'blocked',['Office archive exceeds bounded entry/expanded-size limits; use a specialist export.']
            if suffix=='.pptx':
                import re
                names=sorted((n for n in z.namelist() if re.fullmatch(r'ppt/slides/slide\d+\.xml',n)),key=lambda n:int(re.search(r'(\d+)\.xml',n).group(1)))
                units=[]
                for i,n in enumerate(names,1):
                    tree=ET.fromstring(member(z,n));text='\n'.join(e.text or '' for e in tree.iter() if e.tag.endswith('}t'))
                    units.append(('slide',i,text))
                notes=sorted(n for n in z.namelist() if n.startswith('ppt/notesSlides/notesSlide') and n.endswith('.xml'))
                for n in notes: units.append(('speaker-notes',len(units)+1,xml_text(member(z,n))))
                return units,'extracted',['Slide graphics, layouts, equations and speaker-note associations require original visual inspection.']
            if suffix=='.docx':return [('document',1,xml_text(member(z,'word/document.xml')))],'extracted',['Text extraction does not preserve page layout, drawings or equation fidelity. Inspect original document.']
            # Preserve spreadsheets for a purpose-built reader; do not approximate cached/formula values.
            return [('workbook',1,'Workbook preserved; use a spreadsheet-aware reader to inspect sheets, values and formulas.')],'needs_specialist',['Spreadsheet extraction requires sheet/formula inspection; no values evaluated.']
    if suffix in TEXT or suffix=='.ipynb':
        text=p.read_text(encoding='utf-8-sig')
        if suffix=='.ipynb':
            notebook=json.loads(text);return [('cell',i+1,''.join(c.get('source',[]))) for i,c in enumerate(notebook.get('cells',[]))],'extracted',['Notebook outputs/figures not included in search text; code was not executed.']
        return [('document',1,text)],'extracted',['Code/data is read as text, never executed.'] if suffix in {'.py','.m','.sv','.js','.c','.cpp'} else []
    if suffix in {'.html','.htm'}:
        class Text(HTMLParser):
            def __init__(self):super().__init__();self.parts=[];self.skip=0
            def handle_starttag(self,tag,attrs):
                if tag in ['script','style']:self.skip+=1
            def handle_endtag(self,tag):
                if tag in ['script','style']:self.skip=max(0,self.skip-1)
            def handle_data(self,data):
                if not self.skip:self.parts.append(data)
        h=Text();h.feed(p.read_text(encoding='utf-8'));return [('document',1,'\n'.join(h.parts))],'extracted',['External/embedded resources not fetched; inspect math and images separately.']
    if suffix in IMAGES:return [('image',1,'Image original preserved; requires visual reading/OCR and explicit review.')],'needs_vision',['No OCR or handwriting understanding claimed.']
    if suffix=='.zip':
        with zipfile.ZipFile(p) as z:
            if len(z.infolist())>10000:return [],'blocked',['Archive has too many entries for automatic inventory; use a specialist reader.']
            text='\n'.join(i.filename for i in z.infolist())
        return [('archive',1,text)],'needs_specialist',['Archive inventoried only. No members extracted or executed; curator must inspect paths/types before any extraction.']
    return [('file',1,'Original preserved; convert/export/transcribe with an appropriate tool.')],'needs_specialist',['Unsupported automatic text extraction for '+(suffix or 'unknown extension')+'. No content review claimed.']

def process(identifier,limit):
    base,path=paths(identifier)
    with Lock(path):
        manifest=read(path)
        for source in manifest['sources']:
            if source['extraction'] not in ['pending','blocked']:continue
            p=inside(ROOT,source['path'])
            if digest(p)!=source['sha256']:raise ValueError('Original hash changed: '+source['id'])
            try:units,status,issues=extract_file(p,limit)
            except Exception as exc:units=[];status='blocked';issues=[type(exc).__name__+': '+str(exc)]
            source['extraction']=status;source['issues']=issues
            source['units']=[]
            folder=base/'materials/intake/extracted'/source['id'];folder.mkdir(parents=True,exist_ok=True)
            for kind,index,text in units:
                out=folder/f'{index:04d}.txt';out.write_text(text,encoding='utf-8')
                source['units'].append({'id':index,'type':kind,'search_text':relative(out),'review':'needs_review','review_note':None})
            source['processed_at']=now();write(path,manifest)
            print(source['id']+': '+status+', '+str(len(units))+' review units')
        refresh(base,manifest)

def review(identifier,sid,units,status,note):
    if not note.strip():raise ValueError('Provide a substantive original-source review note.')
    base,path=paths(identifier)
    with Lock(path):
        manifest=read(path);source=next((s for s in manifest['sources'] if s['id']==sid),None)
        if source is None:raise ValueError('Unknown source ID.')
        requested={int(x) for x in units.split(',')};known={u['id'] for u in source['units']}
        if not requested or not requested<=known:raise ValueError('Choose existing unit numbers, comma separated.')
        if status=='verified' and source['extraction'] in ['pending','blocked']:raise ValueError('Blocked sources cannot be marked verified.')
        for unit in source['units']:
            if unit['id'] in requested:unit.update(review=status,review_note=note,reviewed_at=now())
        write(path,manifest);refresh(base,manifest)
        print('Recorded explicit '+status+' for '+sid+' units '+units+'.')

def check(identifier):
    base,path=paths(identifier);manifest=read(path);seen=set();verified=0;total=0
    for source in manifest['sources']:
        if source['id'] in seen:raise ValueError('Duplicate source ID.')
        seen.add(source['id']);p=inside(ROOT,source['path'])
        if p.stat().st_size!=source['bytes'] or digest(p)!=source['sha256']:raise ValueError('Original integrity failure: '+source['id'])
        for u in source['units']:
            if not inside(ROOT,u['search_text']).is_file():raise ValueError('Missing extracted unit.')
            total+=1;verified+=u['review']=='verified'
    print(f'OK: {len(seen)} originals intact; {verified}/{total} units explicitly verified. Extraction alone is not verification.')

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--course')
    sub=parser.add_subparsers(dest='action',required=True)
    new=sub.add_parser('new');new.add_argument('id');new.add_argument('--title',required=True)
    imp=sub.add_parser('import');imp.add_argument('paths',nargs='+');imp.add_argument('--kind',choices=KINDS,default='other')
    proc=sub.add_parser('process');proc.add_argument('--max-megabytes',type=int,default=50)
    rev=sub.add_parser('review');rev.add_argument('source');rev.add_argument('--units',required=True);rev.add_argument('--status',choices=['verified','needs_review','unreadable'],required=True);rev.add_argument('--note',required=True)
    sub.add_parser('check');sub.add_parser('status')
    args=parser.parse_args()
    try:
        if args.action=='new':initialize(args.id,args.title)
        elif args.action=='import':import_files(args.course,args.paths,args.kind)
        elif args.action=='process':
            if args.max_megabytes<1:raise ValueError('Extraction limit must be positive.')
            process(args.course,args.max_megabytes*1024*1024)
        elif args.action=='review':review(args.course,args.source,args.units,args.status,args.note)
        elif args.action=='check':check(args.course)
        else:
            base,_=paths(args.course);print((base/'materials/intake/INDEX.md').read_text())
    except (OSError,ValueError,KeyError) as exc:
        print('Error: '+str(exc),file=sys.stderr);return 1
    return 0
if __name__=='__main__':sys.exit(main())

"""Workflow-level checks in disposable course libraries; never touch real learner state."""
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

REPO=Path(__file__).resolve().parents[1]

class IntakeTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='study-intake-')
        self.root=Path(self.temp.name)/'library';self.root.mkdir()
        for folder in ['scripts','agents','templates','docs']:
            shutil.copytree(REPO/folder,self.root/folder,ignore=shutil.ignore_patterns('__pycache__'))
        (self.root/'course.json').write_text(json.dumps({'default_course':'sample'}))
        self.call('materials','new','sample','--title','Sample Course')
        self.base=self.root/'courses/sample'
        self.inputs=Path(self.temp.name)/'uploads';self.inputs.mkdir()
    def tearDown(self):self.temp.cleanup()
    def call(self,script,*args,success=True):
        result=subprocess.run([sys.executable,str(self.root/'scripts'/(script+'.py')),*args],cwd=self.root,capture_output=True,text=True)
        self.assertEqual(result.returncode==0,success,(result.stdout,result.stderr))
        return result
    def manifest(self):return json.loads((self.base/'materials/intake/manifest.json').read_text())
    def process(self):return self.call('materials','--course','sample','process')
    def add(self,p,kind='other'):return self.call('materials','--course','sample','import',str(p),'--kind',kind)
    def test_empty_course_and_profile_routing(self):
        self.call('practice','--course','sample','check')
        result=self.call('practice','--course','sample','init','--profile','learner')
        self.assertIn('Use course sample',result.stdout)
        p=self.root/'runs/sample/learner/state.json';before=p.read_bytes()
        self.assertIsNone(json.loads(before)['next_problem'])
        for role in ['coordinator','theory','intake']:
            self.call('practice','--course','sample','prompt','--role',role,'--profile','learner')
        self.assertEqual(p.read_bytes(),before)
        self.call('practice','--course','sample','init','--profile','learner',success=False)
        self.call('practice','--course','sample','init','--profile','../escape',success=False)
    def test_dedup_revisions_review_and_hash_check(self):
        p=self.inputs/'notes.md';p.write_text('# Lecture\nEquation: x + y = 3\n')
        self.add(p,'lecture-notes');self.add(p,'lecture-notes')
        self.assertEqual(len(self.manifest()['sources']),1)
        self.process();s=self.manifest()['sources'][0]
        self.assertEqual(s['units'][0]['review'],'needs_review')
        self.call('materials','--course','sample','review',s['id'],'--units','1','--status','verified','--note','Inspected the original text and equation.')
        self.assertEqual(self.manifest()['sources'][0]['units'][0]['review'],'verified')
        self.process();self.assertEqual(self.manifest()['sources'][0]['units'][0]['review'],'verified')
        p.write_text('A different revision.');self.add(p);self.assertEqual(len(self.manifest()['sources']),2)
        self.call('materials','--course','sample','check')
        archived=self.root/s['path'];archived.write_text('tampered')
        self.call('materials','--course','sample','check',success=False)
    def test_office_units_images_notebook_and_archive(self):
        with zipfile.ZipFile(self.inputs/'slides.pptx','w') as z:
            for n in [2,1]:z.writestr(f'ppt/slides/slide{n}.xml',f'<p xmlns:a="urn:test"><a:t>Slide {n}</a:t></p>')
            z.writestr('ppt/notesSlides/notesSlide1.xml','<root><p>Speaker note</p></root>')
        with zipfile.ZipFile(self.inputs/'notes.docx','w') as z:z.writestr('word/document.xml','<doc><p>Text equation</p></doc>')
        with zipfile.ZipFile(self.inputs/'lab.zip','w') as z:z.writestr('../../never-extracted.txt','no execution')
        (self.inputs/'scan.png').write_bytes(b'original image bytes for routing test')
        (self.inputs/'lab.ipynb').write_text(json.dumps({'cells':[{'source':['raise RuntimeError("MUST NOT EXECUTE")']}]}))
        self.add(self.inputs);self.process()
        byname={s['filename']:s for s in self.manifest()['sources']}
        self.assertEqual([u['type'] for u in byname['slides.pptx']['units']],['slide','slide','speaker-notes'])
        self.assertEqual((self.root/byname['slides.pptx']['units'][0]['search_text']).read_text(),'Slide 1')
        self.assertEqual(byname['scan.png']['extraction'],'needs_vision')
        self.assertEqual(byname['lab.zip']['extraction'],'needs_specialist')
        self.assertFalse((self.root.parent/'never-extracted.txt').exists())
        self.assertTrue(all(u['review']=='needs_review' for s in byname.values() for u in s['units']))
    def test_failures_are_preserved_and_retriable(self):
        p=self.inputs/'broken.docx';p.write_bytes(b'not an Office archive');self.add(p);self.process()
        source=self.manifest()['sources'][0]
        self.assertEqual(source['extraction'],'blocked')
        self.assertTrue((self.root/source['path']).is_file())
        self.call('materials','--course','sample','review',source['id'],'--units','1','--status','verified','--note','Not allowed',success=False)
        self.call('materials','--course','sample','process','--max-megabytes','0',success=False)
        self.call('materials','new','../escape','--title','Bad',success=False)
        self.call('materials','--course','sample','import',str(self.base/'materials/intake'),success=False)
    @unittest.skipUnless(importlib.util.find_spec('pypdf'),'optional pypdf unavailable')
    def test_pdf_page_inventory(self):
        from pypdf import PdfWriter
        writer=PdfWriter();writer.add_blank_page(width=100,height=100);writer.add_blank_page(width=100,height=100)
        p=self.inputs/'scan.pdf'
        with p.open('wb') as stream:writer.write(stream)
        self.add(p);self.process();source=self.manifest()['sources'][0]
        self.assertEqual(len(source['units']),2)
        self.assertTrue(all(u['review']=='needs_review' for u in source['units']))
        self.assertTrue(source['issues'])

if __name__=='__main__':unittest.main()

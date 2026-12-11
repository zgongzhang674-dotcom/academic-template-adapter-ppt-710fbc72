#!/usr/bin/env python3
"""Runtime inventory, actual rendering, PDF evidence and contract checks."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from deck import Package, inventory, read_json, write_json, sha


def run(argv, timeout=90):
    start = time.monotonic()
    try:
        p = subprocess.run(argv, capture_output=True, text=True, errors='replace', timeout=timeout)
        return {'command': argv, 'returncode': p.returncode, 'stdout': p.stdout[-18000:],
                'stderr': p.stderr[-6000:], 'seconds': round(time.monotonic()-start, 3)}
    except (FileNotFoundError, subprocess.TimeoutExpired) as e:
        return {'command': argv, 'returncode': None, 'error': str(e), 'seconds': round(time.monotonic()-start,3)}


def contract_fields(case):
    contract = case.get('output_contract', {})
    if isinstance(contract, list):
        return [x if isinstance(x,str) else x.get('name',x.get('field')) for x in contract if isinstance(x,(str,dict))]
    if isinstance(contract, dict):
        if 'properties' in contract:
            return list(contract['properties'])
        if isinstance(contract.get('fields'),list):
            return [x if isinstance(x,str) else x.get('name',x.get('field')) for x in contract['fields']]
        return list(contract)
    return []


def start(case_path, out):
    case = read_json(case_path)
    out = Path(out); out.mkdir(parents=True,exist_ok=True)
    required = [x for x in contract_fields(case) if x]
    result = {x: None for x in required}
    result.update({'case_id':case.get('case_id',case.get('id')), 'status':'partial',
                   'uncertainty':['Initial checkpoint. Source reading, authoring and rendering not yet complete.'],
                   'sources':[], 'changes':[], 'artifacts':{}})
    if not (out/'result.json').exists():
        write_json(out/'result.json',result)
    tools = {x:shutil.which(x) for x in ('python3','soffice','libreoffice','pdftotext','pdftoppm','pdfinfo','pdffonts','fc-list','fc-match','tesseract')}
    inputs = [{'path':str(p),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
              for p in Path(case_path).parent.rglob('*') if p.is_file() and not p.is_symlink()]
    report = {'case_id': result['case_id'],'case_path':str(Path(case_path).resolve()),'python':sys.version,
              'tools':tools,'inputs':inputs,'output_contract':case.get('output_contract'),
              'contract_fields_detected':required,
              'note':'Read task.md and environment/resources.yaml; field detection is assistance, not an interpretation of their semantics.'}
    write_json(out/'input-manifest.json',report)
    print(json.dumps(report,ensure_ascii=False))


def render(deck, out, timeout):
    deck = Path(deck).resolve(); out = Path(out).resolve(); out.mkdir(parents=True,exist_ok=True)
    logs = []
    report = {'status':'partial','pptx':str(deck),'pptx_sha256':sha(deck.read_bytes()),'renderer':None,
              'pdf':None,'previews':[],'logs':logs,'limitations':['LibreOffice rendering does not certify PowerPoint animation/playback or scientific correctness.']}
    renderer = shutil.which('soffice') or shutil.which('libreoffice')
    if not renderer:
        report['error'] = 'No Office renderer found. Deliver editable deck and record export_failed; use another listed renderer if available.'
        write_json(out/'render.json',report); return 2
    logs.append(run([renderer,'--version'],15))
    report['renderer'] = logs[-1]['stdout'].strip()
    with tempfile.TemporaryDirectory(prefix='slide-render-') as temp:
        temp = Path(temp)
        profile = (temp/'profile').as_uri()
        command = [renderer,'-env:UserInstallation='+profile,'--headless','--convert-to','pdf:impress_pdf_Export','--outdir',str(temp),str(deck)]
        logs.append(run(command,timeout))
        generated = temp/(deck.stem+'.pdf')
        if logs[-1]['returncode'] != 0 or not generated.exists() or generated.stat().st_size < 100:
            report['error'] = 'Office export failed or produced no new PDF'
            write_json(out/'render.json',report); return 2
        pdf = out/(deck.stem+'.pdf')
        shutil.copyfile(generated,pdf)
    report['pdf'] = str(pdf)
    report['pdf_sha256'] = sha(pdf.read_bytes())
    logs.append(run(['pdfinfo',str(pdf)],20))
    page_match = re.search(r'^Pages:\s+(\d+)',logs[-1].get('stdout',''),re.M)
    report['pdf_pages'] = int(page_match[1]) if page_match else None
    report['pptx_pages'] = len(Package(deck).slides())
    # Temporary preview directory prevents stale pages from a previous run being counted.
    with tempfile.TemporaryDirectory(prefix='slide-png-') as temp:
        logs.append(run(['pdftoppm','-png','-scale-to','1600',str(pdf),str(Path(temp)/'page')],timeout))
        if logs[-1]['returncode'] == 0:
            for p in sorted(Path(temp).glob('page-*.png'),key=lambda p:int(p.stem.rsplit('-',1)[1])):
                n = int(p.stem.rsplit('-',1)[1])
                dest = out/f'slide-{n:03d}.png'
                shutil.copyfile(p,dest)
                report['previews'].append({'slide':n,'path':str(dest),'sha256':sha(dest.read_bytes())})
    logs.append(run(['pdftotext','-layout',str(pdf),str(out/'rendered-text.txt')],30))
    report['render_text_mismatches'] = []
    if logs[-1]['returncode'] == 0:
        rendered_pages = (out/'rendered-text.txt').read_text(encoding='utf-8').split('\f')
        logs.append(run(['pdftotext','-bbox-layout',str(pdf),str(out/'rendered-words.html')],30))
        word_pages=[]
        if logs[-1]['returncode']==0:
            word_root=ET.parse(out/'rendered-words.html').getroot()
            word_pages=[e for e in word_root.iter() if e.tag.split('}')[-1]=='page']
        compact = lambda t: re.sub(r'\s+', '', t).replace('\u00ad','')
        for s in inventory(Package(deck))['slides']:
            visible = compact(rendered_pages[s['number']-1]) if s['number']<=len(rendered_pages) else ''
            for obj in s['shapes']:
                obj_visible=visible
                if obj['rect_pt'] and s['number']<=len(word_pages):
                    x,y,w,h=obj['rect_pt']; words=[]
                    for word in word_pages[s['number']-1].iter():
                        if word.tag.split('}')[-1]!='word': continue
                        cx=(float(word.get('xMin'))+float(word.get('xMax')))/2
                        cy=(float(word.get('yMin'))+float(word.get('yMax')))/2
                        if x-2<=cx<=x+w+2 and y-2<=cy<=y+h+2:
                            words.append((float(word.get('yMin')),float(word.get('xMin')),word.text or ''))
                    obj_visible=compact(' '.join(v[2] for v in sorted(words)))
                missing = [line for line in obj['text'].split('\n') if compact(line) and compact(line) not in obj_visible]
                if missing:
                    report['render_text_mismatches'].append({'slide':s['number'],'shape':obj['id'],'missing_text':missing,
                                                           'action':'Inspect actual PDF; missing objects or extraction-order differences require review.'})
    else:
        report['render_text_mismatches'].append({'action':'PDF text comparison unavailable; inspect all pages and record limitation.'})
    logs.append(run(['pdffonts',str(pdf)],20))
    report['pdf_fonts'] = logs[-1].get('stdout','')
    report['font_substitutions'] = []
    fonts = set()
    for s in inventory(Package(deck))['slides']:
        for e in s['shapes']:
            for key in ('latin','east_asian'):
                f = e['style'].get(key)
                if f and not f.startswith('+'):
                    fonts.add(f)
    # Also examine the actual primary theme Latin/East Asian faces; script-specific faces are not all used.
    pkg = Package(deck)
    from deck import NS
    for part in pkg.data:
        if '/theme/' in part and part.endswith('.xml'):
            root = pkg.get(part)
            for branch in ('majorFont','minorFont'):
                for tag in ('latin','ea'):
                    for e in root.findall(f'.//a:{branch}/a:{tag}',NS):
                        if e.get('typeface'):
                            fonts.add(e.get('typeface'))
    for face in sorted(fonts):
        probe = run(['fc-match','-f','%{family}\n',face],10)
        matched = probe.get('stdout','').strip()
        report['font_substitutions'].append({'requested':face,'matched':matched or None,
                                           'exact_family':face.casefold() in [x.strip().casefold() for x in matched.split(',')]})
    report['status'] = 'rendered_not_visually_reviewed' if (report['pdf_pages']==report['pptx_pages']==len(report['previews']) and not report['render_text_mismatches']) else 'partial'
    if report['status']=='partial':
        report['error']='Page count, preview generation or rendered text requires review'
    write_json(out/'render.json',report)
    print(json.dumps({k:v for k,v in report.items() if k not in ('logs','pdf_fonts','previews')},ensure_ascii=False))
    return 0 if report['status']=='rendered_not_visually_reviewed' else 2


def extract(pdf, out):
    pdf = Path(pdf).resolve(); out=Path(out); out.mkdir(parents=True,exist_ok=True)
    log = run(['pdftotext','-layout',str(pdf),str(out/'source.txt')],60)
    info = run(['pdfinfo',str(pdf)],20)
    pages=[]
    if log['returncode']==0:
        for i,text in enumerate((out/'source.txt').read_text(encoding='utf-8').split('\f'),1):
            if not text.strip():
                continue
            page=out/f'page-{i:03d}.txt'; page.write_text(text,encoding='utf-8')
            pages.append({'pdf_page':i,'path':str(page),'characters':len(text.strip())})
    write_json(out/'source-index.json',{'source':str(pdf),'sha256':sha(pdf.read_bytes()),'pages':pages,'commands':[log,info],
                                     'warning':'Empty/sparse text requires rendered page inspection/OCR. Extracted text is not an answer layer.'})
    return 0 if log['returncode']==0 else 2


def crop(pdf,page,bbox,dpi,out):
    try:
        try:
            import pymupdf as fitz
        except ImportError:
            import fitz
    except ImportError as e:
        raise RuntimeError('PDF crop requires PyMuPDF. Use environment PDF tool, or install PyMuPDF only if allowed.') from e
    doc=fitz.open(pdf)
    if not 1<=page<=len(doc):
        raise ValueError('PDF page is 1-based and outside the actual file')
    p=doc[page-1]; r=fitz.Rect(bbox)
    if r.is_empty or not p.rect.contains(r):
        raise ValueError('Crop bbox must be fully inside the PDF page in points')
    Path(out).parent.mkdir(parents=True,exist_ok=True)
    p.get_pixmap(clip=r,dpi=dpi,alpha=False).save(out)
    write_json(str(out)+'.source.json',{'file':str(Path(pdf).resolve()),'sha256':sha(Path(pdf).read_bytes()),
                                      'pdf_page':page,'bbox_pt':bbox,'dpi':dpi,'artifact':str(out),
                                      'review_required':'Verify all axes, legend, units and panel labels; this crop is not a native data chart.'})


def check(case_path,result_path):
    case=read_json(case_path); result=read_json(result_path); errors=[]
    fields=[x for x in contract_fields(case) if x]
    for key in fields:
        if key not in result:
            errors.append('Missing original contract field: '+key)
        elif result[key] is None:
            errors.append('Unresolved contract field: '+key)
    if result.get('case_id') != case.get('case_id',case.get('id')):
        errors.append('case_id mismatch')
    if not result.get('status'):
        errors.append('Missing honest status')
    contract=case.get('output_contract',{})
    schema_status='not_a_JSON_schema'
    if isinstance(contract,dict) and 'properties' in contract:
        try:
            import jsonschema
            jsonschema.validate(result,contract)
            schema_status='passed'
        except ImportError:
            schema_status='unavailable; Agent must validate types against original contract'
        except Exception as e:
            errors.append('Contract schema: '+str(e)); schema_status='failed'
    def paths(v):
        if isinstance(v,str) and (v.startswith('/app/output/') or v.startswith(str(Path(result_path).parent.resolve())+os.sep)):
            if not Path(v).exists():
                errors.append('Referenced artifact missing: '+v)
        elif isinstance(v,dict):
            for child in v.values(): paths(child)
        elif isinstance(v,list):
            for child in v: paths(child)
    paths(result)
    report={'status':'passed' if not errors else 'failed','errors':errors,'schema_validation':schema_status,
            'note':'This checks fields and existing artifact paths, not scientific quality. Partial outputs may still have unresolved fields.'}
    write_json(Path(result_path).parent/'contract-check.json',report)
    print(json.dumps(report,ensure_ascii=False)); return 2 if errors else 0


def main():
    p=argparse.ArgumentParser(description=__doc__); subs=p.add_subparsers(dest='cmd',required=True)
    s=subs.add_parser('start'); s.add_argument('--case',default='/input/case.json'); s.add_argument('--out',default='/app/output')
    s=subs.add_parser('render'); s.add_argument('deck'); s.add_argument('--out',required=True); s.add_argument('--timeout',type=int,default=120)
    s=subs.add_parser('extract'); s.add_argument('pdf'); s.add_argument('--out',required=True)
    s=subs.add_parser('crop'); s.add_argument('pdf'); s.add_argument('--page',type=int,required=True); s.add_argument('--bbox',type=float,nargs=4,required=True); s.add_argument('--dpi',type=int,default=220); s.add_argument('--out',required=True)
    s=subs.add_parser('check-result'); s.add_argument('--case',default='/input/case.json'); s.add_argument('--result',default='/app/output/result.json')
    a=p.parse_args()
    try:
        if a.cmd=='start': start(a.case,a.out)
        elif a.cmd=='render': return render(a.deck,a.out,a.timeout)
        elif a.cmd=='extract': return extract(a.pdf,a.out)
        elif a.cmd=='crop': crop(a.pdf,a.page,a.bbox,a.dpi,a.out)
        elif a.cmd=='check-result': return check(a.case,a.result)
    except Exception as e:
        print(json.dumps({'status':'failed','error_type':type(e).__name__,'message':str(e)},ensure_ascii=False),file=sys.stderr)
        return 2
    return 0


if __name__=='__main__':
    sys.exit(main())

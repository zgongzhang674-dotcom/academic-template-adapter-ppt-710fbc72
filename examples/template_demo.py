"""Reproduce the public-paper template study. External templates/PDF are supplied separately; this is not an official case or a generic scientific summarizer."""
import argparse, copy, json, pathlib, subprocess, sys, time

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--demo',required=True,help='Directory produced by paper_demo.py --refine')
p.add_argument('--templates',required=True,help='Directory with uccs-wide.pptx, uw-wide.pptx and uw-standard.pptx from the cited official sources')
p.add_argument('--out',required=True);p.add_argument('--refine',action='store_true')
p.add_argument('--skill',help='Optional baseline Skill directory for matched engine comparisons')
args=p.parse_args()
skill=pathlib.Path(args.skill).resolve() if args.skill else pathlib.Path(__file__).resolve().parents[1]
work=pathlib.Path(args.out).resolve();work.mkdir(parents=True,exist_ok=True)
templates=pathlib.Path(args.templates).resolve();demo=pathlib.Path(args.demo).resolve()
base=json.loads((demo/'plan.json').read_text(encoding='utf-8'));source=demo/'presentation.pptx'
if len(base['slides'])!=6 or base.get('case_id')!='public-resnet-demo-not-official':
    raise ValueError('This example expects the explicitly illustrative six-page public ResNet demo; make an original plan for other inputs.')
rows=[]
for name,layout in [('uccs-wide','ppt/slideLayouts/slideLayout2.xml'),('uw-wide','ppt/slideLayouts/slideLayout3.xml'),('uw-standard','ppt/slideLayouts/slideLayout3.xml')]:
    out=work/name;out.mkdir(parents=True,exist_ok=True)
    plan=copy.deepcopy(base)
    for i,s in enumerate(plan['slides'],1):
        title=s['operations'][0]['paragraphs']
        if args.refine:
            title=[['Residual learning: evidence and limits','Depth can hinder optimization','Add the identity before ReLU','34 layers: error falls by 3.51 pp','More layers can raise test error','Residual learning helps; validate depth'][i-1]]
        s.update(layout=layout,from_deck=str(source),from_slide=i,placeholder_map={'0':'0'},operations=[{'op':'text','target':{'ph':0},'paragraphs':title}])
        if args.refine:
            s['adaptation_reason']='Actual template render review: preserve scientific values, shorten the title without changing the claim, keep native arrows/bars legible on the dark background, and reflow 4:3 content within inspected template rails.'
            if name.startswith('uw'):
                s['scheme_color_map']={'accent1':'accent3'}
            if name=='uw-standard':
                s.update(content_rect_pt=[38,132,612,310],content_font_scale=.75,min_content_font_pt=14)
                if i==3:
                    s['operations'] += [{'op':'text','target':{'name':n},'paragraphs':['ReLU'],'insets_pt':[2,2,2,2],
                                          'reason':'Keep the unchanged activation label on one line without reducing its font or moving audited node endpoints.'} for n in ('relu1','relu2')]
                if i==4:
                    s['operations'].append({'op':'move','target':{'name':'Matched error difference'},'rect_pt':[370,146,264,28],
                                             'reason':'Reserve a complete line above the plot for the exact percentage-point difference.'})
    pp=out/'plan.json';pp.write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding='utf-8')
    tp=templates/f'{name}.pptx';deck=out/'presentation.pptx';start=time.monotonic()
    cmds=[['deck.py','build','--template',str(tp),'--plan',str(pp),'--out',str(deck)],
          ['deck.py','audit',str(deck),'--template',str(tp),'--plan',str(pp),'--out',str(out/'structure.json')],
          ['runtime.py','render',str(deck),'--out',str(out/'render')]]
    exits=[]
    for n,c in enumerate(cmds):
        r=subprocess.run([sys.executable,'-B',str(skill/'scripts'/c[0])]+c[1:],capture_output=True,text=True,errors='replace')
        (out/f'command-{n+1}.log').write_text(r.stdout+'\n'+r.stderr,encoding='utf-8');exits.append(r.returncode)
        if n==0 and r.returncode:break
    report=dict(template=name,version=skill.name,seconds=round(time.monotonic()-start,3),exits=exits)
    for f in ('structure','render/render'):
        path=out/(f+'.json')
        if path.exists():
            data=json.loads(path.read_text(encoding='utf-8'))
            report[f]= {k:data[k] for k in ('status','issues','pdf_pages','pptx_pages','font_substitutions','render_text_mismatches') if k in data}
    rows.append(report)
    print(json.dumps(report,ensure_ascii=False),flush=True)
(work/'comparison.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')

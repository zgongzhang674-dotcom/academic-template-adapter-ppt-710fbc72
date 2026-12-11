#!/usr/bin/env python3
"""Six-slide local demonstration using the actual public CVPR 2016 ResNet PDF.

Not an official case or a reproduction of training. Supply the real PDF explicitly.
"""
import argparse
import json
from pathlib import Path
import sys
import zipfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import deck,runtime,science
from make_example import template

def text(name,rect,lines,size=20):
    return {'op':'textbox','name':name,'rect_pt':rect,'paragraphs':lines,'font_size':size,'reason':'Source-grounded scientific explanation within measured template rails'}

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--paper',required=True);ap.add_argument('--out',required=True);ap.add_argument('--refine',action='store_true',help='Apply the documented second-pass visual and scientific refinements');a=ap.parse_args()
    paper=Path(a.paper).resolve();out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
    tp=out/'template.pptx';template(tp)
    with zipfile.ZipFile(tp) as z:parts={n:z.read(n) for n in z.namelist()}
    key='ppt/slideMasters/slideMaster1.xml';parts[key]=parts[key].replace(b'SYNTHETIC EXAMPLE | NOT RESEARCH FINDINGS',b'PUBLISHED PAPER DEMO | NO NEW EXPERIMENTS')
    with zipfile.ZipFile(tp,'w',zipfile.ZIP_DEFLATED) as z:
        for k,v in parts.items():z.writestr(k,v)
    runtime.extract(paper,out/'source-text')
    runtime.crop(paper,5,[80,248,516,391],240,out/'figure4.png')
    context={'dataset':'ImageNet','split':'validation','protocol':'10-crop','metric':'top-1 error','unit':'%','comparison':'option A, no added parameters'}
    data=[]
    for depth,plain,residual in [('18','27.94','27.88'),('34','28.54','25.03')]:
        for series,value in [('Plain',plain),('ResNet',residual)]:
            data.append({'id':series.lower()+depth,'category':depth+' layers','series':series,'value':value,'context':context,
                         'row_text':depth+' layers '+plain+' '+residual})
    sources=[{'id':'method','file':str(paper),'page':3,'section':'3.2','figure':'2 (PDF p.2)','expected_sha256':deck.sha(paper.read_bytes())},
      {'id':'curves','file':str(paper),'page':5,'figure':'4','locator':'both panels; thin=train, bold=center-crop validation'},
      {'id':'paired','file':str(paper),'page':5,'table':'2','data':data},
      {'id':'limits','file':str(paper),'page':7,'table':'6','locator':'CIFAR-10 test, augmentation; ResNet-110 best and mean/std; 1202 one reported error'},
      {'id':'discussion','file':str(paper),'page':8,'section':'4.2 Exploring Over 1000 layers'}]
    def slide(title,role,seconds,ids,ops,notes,layout='Content',values=None):
        return {'layout':layout,'role':role,'purpose':title,'duration_seconds':seconds,
          'claims':[{'text':title,'source_ids':ids,'value_ids':values or []}],
          'notes':notes,'uncertainty':['Published results; no new training was run.'],
          'operations':[{'op':'text','target':{'ph':0},'paragraphs':[title]},
             {'op':'delete','target':{'ph':7},'reason':'Use content-specific editable evidence instead of duplicate body prose'}]+ops}
    nodes=[{'id':'input','text':'x','kind':'text','rect_pt':[45,280,60,60]},
      {'id':'weight1','text':'weight\nlayer','rect_pt':[145,275,120,70]},
      {'id':'relu1','text':'ReLU','rect_pt':[300,285,80,50]},
      {'id':'weight2','text':'weight\nlayer','rect_pt':[415,275,120,70]},
      {'id':'add','text':'+','kind':'ellipse','rect_pt':[585,286,48,48],'fill':'accent1','text_color':'bg1'},
      {'id':'relu2','text':'ReLU','rect_pt':[680,285,80,50]},
      {'id':'output','text':'output','kind':'text','rect_pt':[805,280,110,60]}]
    edges=[{'from':a,'to':b} for a,b in zip(['input','weight1','relu1','weight2','add','relu2'],['weight1','relu1','weight2','add','relu2','output'])]
    edges.append({'name':'identity shortcut','from':'input','to':'add','from_port':'right','to_port':'top','via':[[120,310],[120,185],[609,185]],'color':'accent2'})
    chart={'op':'chart','target':{'ph':7},'name':'ImageNet Table 2 comparison','rect_pt':[80,145,800,285],
      'categories':['18 layers','34 layers'],'series':[{'name':'Plain','values':['27.94','28.54'],'value_ids':['plain18','plain34'],'color':'accent2'},
      {'name':'ResNet','values':['27.88','25.03'],'value_ids':['resnet18','resnet34'],'color':'accent1'}],
      'axis_title':'Top-1 error (%)','axis_min':0,'axis_max':35,'axis_major_unit':10,'label_format':'0.00','font_size':18,
      'source_ids':['paired'],'context':context}
    slides=[
      slide('Residual learning changes the optimization problem','cover',30,['method','paired'],[
        text('Talk scope',[40,275,880,100],['A source-based reading of He et al., CVPR 2016','Question → mechanism → matched results → limits'],24)],
        'A five-minute reading of the published work, not a new experiment.',layout='Cover'),
      slide('Adding depth can increase training error','question',50,['curves'],[
        {'op':'image','path':str(out/'figure4.png'),'name':'Original Figure 4','rect_pt':[40,135,880,295],'source_ids':['curves']},
        text('Source and encoding',[40,445,880,36],['He et al., Fig. 4: thin = training; bold = center-crop validation.'],16)],
        'Inspect the plain-network panel: the deeper model has higher training error. Next, examine the shortcut.'),
      slide('An identity shortcut adds x to the residual branch','method',65,['method'],[
        {'op':'diagram','nodes':nodes,'edges':edges,'source_ids':['method']},
        text('Shortcut label',[265,148,310,35],['identity shortcut: x'],22),
        text('Residual label',[500,230,100,32],['F(x)'],22),
        text('Definition',[160,390,660,45],['y = F(x) + x; ReLU follows addition.'],24),
        text('Source',[40,458,880,24],['He et al., Fig. 2 and §3.2. Schematic: dimension-preserving case.'],16)],
        'Two weight layers form the residual branch. The shortcut bypasses them and joins at addition. Dimension changes require explicit handling.'),
      slide('At 34 layers, top-1 error falls by 3.51 percentage points','result',65,['paired'],[],
        'Compare matched depths under the same 10-crop protocol. This is a difference in reported error rates; the table supplies no confidence intervals.',values=['delta34']),
      slide('Greater depth does not guarantee better test performance','limitations',50,['limits','discussion'],[
        {'op':'table','name':'CIFAR-10 reported limits','rect_pt':[70,165,820,175],'font_size':22,
         'rows':[['Layers','Parameters','Test error (%)'],['110','1.7M','6.43 best; 6.61 ± 0.16'],['1202','19.4M','7.93']],
         'column_weights':[1,1.2,2.8],'source_ids':['limits']},
        text('Caution',[70,365,820,62],['Different parameter counts; not an isolated depth effect.','110 layers: five runs. No interval supplied for 1202.'],20),
        text('Source',[40,458,880,24],['He et al., Table 6 and §4.2; CIFAR-10 test, with augmentation.'],16)],
        'The authors discuss overfitting as an explanation. Keep dataset, parameter counts and unequal uncertainty reporting visible.'),
      slide('Separate optimization evidence from generalization claims','conclusion',40,['paired','method','limits'],[
        text('Takeaways',[60,150,840,260],['Use matched comparisons to support performance claims.','Show the actual shortcut and addition order.','Keep evaluation conditions and uncertainty visible.'],26),
        text('Source',[40,458,880,24],['Sources: He et al., CVPR 2016, Fig. 2; Tables 2 and 6.'],16)],
        'The source supports specific comparisons, not a universal guarantee that deeper is always better.')]
    # Replace the already removed body with a chart at explicit bounds.
    chart.pop('target');slides[3]['operations'] += [chart,text('Conditions',[40,440,880,48],['He et al., Table 2: ImageNet validation, 10-crop, option A.','Lower is better; no confidence intervals supplied.'],16)]
    if a.refine:
        slides[1]['operations'][2]['rect_pt']=[40,150,880,280]
        slides[1]['operations'] += [text('Panel headings',[75,112,380,32],['Plain networks'],20),text('Panel headings',[540,112,380,32],['Residual networks'],20)]
        slides[2]['operations'][4]['rect_pt']=[530,230,90,32]
        slides[3]['operations'][0]['paragraphs']=['Residual learning lowers error at 34 layers']
        slides[3]['operations'].append(text('Matched error difference',[610,112,285,35],['28.54 → 25.03: −3.51 pp'],21))
        slides[4]['operations'][2]['rows']=[['Layers','Parameters','Test error (%)'],['110','1.7M','6.61 ± 0.16 SD; best 6.43'],['1202','19.4M','7.93; uncertainty unreported']]
        slides[4]['operations'][3]['paragraphs']=['Different parameter counts; not an isolated depth effect.','110 layers: mean ± SD over five runs.']
        slides[5]['operations'][0]['paragraphs']=['Residual learning helps; depth still needs validation']
        slides[5]['claims']=[{'text':'Residual learning helps optimization in the matched comparison; greater depth does not guarantee generalization.','source_ids':['method','paired','limits','discussion'],'value_ids':['delta34']}]
        slides[5]['operations'][2]['paragraphs']=['ImageNet, 34 layers: 3.51 pp lower top-1 error.','The identity input joins the residual before ReLU.','CIFAR-10: 1202 layers did not outperform 110.']
        slides[5]['operations'][2]['font_size']=26
        slides[5]['notes']='Close with the actual findings: matched ImageNet improvement, the residual mechanism, and the CIFAR generalization limit. Table 2 is validation with 10 crops; Table 6 is a different dataset and test protocol.'
    plan={'case_id':'public-resnet-demo-not-official','slide_count':6,'sources':sources,
      'constraints':{'slide_count':6,'talk_seconds':300,'required_roles':['question','method','result','limitations','conclusion'],
        'required_source_ids':['curves','method','paired','limits'],'require_object_sources':True,'require_chart_value_ids':True},
      'calculations':[{'id':'delta34','operation':'percentage_points_delta','inputs':['plain34','resnet34'],'result':'3.51','unit':'percentage points'}], 'slides':slides}
    deck.write_json(out/'plan.json',plan);report=science.verify(plan);deck.write_json(out/'science-check.json',report)
    if report['status']!='mechanical_checks_passed':raise RuntimeError(json.dumps(report))
    deck.build(tp,out/'plan.json',out/'presentation.pptx')
    audit=deck.audit(out/'presentation.pptx',tp,out/'plan.json');deck.write_json(out/'structure.json',audit)
    if audit['status']!='structure_pass':raise RuntimeError(json.dumps(audit['issues']))
    return runtime.render(out/'presentation.pptx',out/'render',120)

if __name__=='__main__':raise SystemExit(main())

#!/usr/bin/env python3
"""Create original synthetic fixtures at runtime, never formal test answers.

Only standard library. Produces actual editable PPTX template and a plan.
"""
import argparse
import json
from pathlib import Path
import sys
import zipfile
from xml.sax.saxutils import escape

A='http://schemas.openxmlformats.org/drawingml/2006/main'
P='http://schemas.openxmlformats.org/presentationml/2006/main'
R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
PKG='http://schemas.openxmlformats.org/package/2006/relationships'
CT='http://schemas.openxmlformats.org/package/2006/content-types'
EMU=12700


def relationships(rows):
    return '<Relationships xmlns="'+PKG+'">'+''.join(f'<Relationship Id="rId{i}" Type="{R}/{kind}" Target="{target}"/>' for i,(kind,target) in enumerate(rows,1))+'</Relationships>'


def shape(id,idx,kind,name,rect,size,text=''):
    x,y,w,h=[round(v*EMU) for v in rect]
    return f'''<p:sp><p:nvSpPr><p:cNvPr id="{id}" name="{name}"/><p:cNvSpPr/><p:nvPr><p:ph type="{kind}" idx="{idx}"/></p:nvPr></p:nvSpPr><p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr><p:txBody><a:bodyPr wrap="square" lIns="0" rIns="0" tIns="0" bIns="0"/><a:lstStyle><a:lvl1pPr><a:defRPr sz="{size*100}"><a:solidFill><a:schemeClr val="tx1"/></a:solidFill><a:latin typeface="+mn-lt"/><a:ea typeface="+mn-ea"/></a:defRPr></a:lvl1pPr></a:lstStyle><a:p><a:pPr><a:defRPr sz="{size*100}"/></a:pPr><a:r><a:t>{escape(text)}</a:t></a:r></a:p></p:txBody></p:sp>'''


def tree(content):
    return '<p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>'+content+'</p:spTree>'


def template(path,width=960,height=540):
    header=f'xmlns:p="{P}" xmlns:a="{A}" xmlns:r="{R}"'
    palette={'dk1':'172C45','lt1':'FFFFFF','dk2':'26384B','lt2':'F2F5F7','accent1':'155C7B','accent2':'D16838','accent3':'48866B','accent4':'776D9B','accent5':'468B99','accent6':'B78A42','hlink':'0563C1','folHlink':'954F72'}
    theme=f'''<a:theme xmlns:a="{A}" name="Synthetic Academic"><a:themeElements><a:clrScheme name="Evidence">'''+''.join(f'<a:{k}><a:srgbClr val="{v}"/></a:{k}>' for k,v in palette.items())+'''</a:clrScheme><a:fontScheme name="Academic">'''+''.join(f'<a:{b}><a:latin typeface="Nimbus Sans"/><a:ea typeface="Noto Sans CJK SC"/><a:cs typeface="Nimbus Sans"/></a:{b}>' for b in ('majorFont','minorFont'))+'''</a:fontScheme><a:fmtScheme name="Academic"><a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst><a:lnStyleLst><a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln w="25400"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln w="38100"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln></a:lnStyleLst><a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst><a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst></a:fmtScheme></a:themeElements></a:theme>'''
    footer=shape(90,50,'ftr','Example disclosure',[40,height-38,width-100,22],11,'SYNTHETIC EXAMPLE | NOT RESEARCH FINDINGS')
    footer=footer.replace('<p:ph type="ftr" idx="50"/>','')
    layouts={}
    specs=[('Cover',[40,140,width-80,100],[40,270,width-80,100]),('Content',[40,30,width-80,80],[40,140,width-80,300]),('Two panels',[40,30,width-80,80],[40,140,(width-120)/2,300])]
    for n,(name,title,body) in enumerate(specs,1):
        content=shape(2,0,'title','Title',title,32)+shape(3,7,'body','Body',body,24)
        if n==3:
            content+=shape(4,19,'pic','Figure',[width/2+20,140,(width-120)/2,300],18)
        layouts[f'ppt/slideLayouts/slideLayout{n}.xml']=f'<p:sldLayout {header} type="obj" preserve="1"><p:cSld name="{name}">{tree(content)}</p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>'
    master=f'<p:sldMaster {header}><p:cSld><p:bg><p:bgPr><a:solidFill><a:schemeClr val="bg1"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>{tree(footer)}</p:cSld><p:clrMap accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" bg1="lt1" bg2="lt2" folHlink="folHlink" hlink="hlink" tx1="dk1" tx2="dk2"/><p:sldLayoutIdLst>'+''.join(f'<p:sldLayoutId id="{2147483649+n}" r:id="rId{n}"/>' for n in range(1,4))+'</p:sldLayoutIdLst><p:txStyles><p:titleStyle/><p:bodyStyle/><p:otherStyle/></p:txStyles></p:sldMaster>'
    data={
      '_rels/.rels':relationships([('officeDocument','ppt/presentation.xml')]),
      'ppt/presentation.xml':f'<p:presentation {header}><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst><p:sldIdLst/><p:sldSz cx="{round(width*EMU)}" cy="{round(height*EMU)}"/><p:notesSz cx="6858000" cy="9144000"/></p:presentation>',
      'ppt/_rels/presentation.xml.rels':relationships([('slideMaster','slideMasters/slideMaster1.xml')]),
      'ppt/slideMasters/slideMaster1.xml':master,
      'ppt/slideMasters/_rels/slideMaster1.xml.rels':relationships([('slideLayout',f'../slideLayouts/slideLayout{n}.xml') for n in range(1,4)]+[('theme','../theme/theme1.xml')]),
      'ppt/theme/theme1.xml':theme,**layouts}
    for n in range(1,4):
        data[f'ppt/slideLayouts/_rels/slideLayout{n}.xml.rels']=relationships([('slideMaster','../slideMasters/slideMaster1.xml')])
    types={'ppt/presentation.xml':'presentation.main','ppt/slideMasters/slideMaster1.xml':'slideMaster',**{k:'slideLayout' for k in layouts}}
    overrides=''.join(f'<Override PartName="/{k}" ContentType="application/vnd.openxmlformats-officedocument.presentationml.{v}+xml"/>' for k,v in types.items())
    data['[Content_Types].xml']=f'<Types xmlns="{CT}"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>{overrides}<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/></Types>'
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        for k,v in data.items(): z.writestr(k,v.encode('utf-8'))


def create(folder,width=960):
    folder=Path(folder).resolve(); folder.mkdir(parents=True,exist_ok=True)
    template(folder/'template.pptx',width)
    source=folder/'source.md'
    source.write_text('# Synthetic study for interface demonstration\n\n## Question\nCompare three illustrative conditions A, B and C.\n\n## Method\nAll values are fixed demonstration data, not measurements. Units are arbitrary.\n\n## Results\nA=10; B=12; C=11 arbitrary units. B exceeds A by 2 units.\n\n## Limits\nNo replicates, uncertainty intervals or causal interpretation are provided.\n',encoding='utf-8')
    srcs=[{'id':k,'file':str(source),'section':k} for k in ('Question','Method','Results','Limits')]
    titles=['Synthetic comparison of three conditions','Compare A, B and C under one definition','All values are illustrative inputs','B exceeds A by 2 arbitrary units','The example supports no causal inference']
    bodies=[['Template inheritance and evidence demonstration','Not research findings'],['Question: which supplied value is highest?','Use the same arbitrary units for A, B and C'],['A = 10; B = 12; C = 11 arbitrary units','No sampling procedure or replicates were supplied'],['Condition B has the highest supplied value','The difference B minus A is 2 units'],['No uncertainty intervals or repeated measurements','No conclusion about a real population is supported']]
    secs=['Question','Question','Method','Results','Limits']
    slides=[]
    for i,(title,body,section) in enumerate(zip(titles,bodies,secs)):
        slides.append({'layout':'Cover' if i==0 else 'Content','purpose':section,
                       'claims':[{'text':'Synthetic demonstration: '+title,'source_ids':[section]}],
                       'operations':[{'op':'text','target':{'ph':0},'paragraphs':[title]}, {'op':'text','target':{'ph':7},'paragraphs':body}],
                       'notes':'Explain that this is a synthetic example. '+source.read_text(encoding='utf-8').split('## '+section+'\n')[1].split('\n\n')[0],
                       'uncertainty':['No real-world inference is supported.']})
    plan={'case_id':'synthetic-example','slide_count':5,'sources':srcs,'slides':slides}
    (folder/'plan.json').write_text(json.dumps(plan,indent=2,ensure_ascii=False),encoding='utf-8')
    (folder/'case.json').write_text(json.dumps({'case_id':'synthetic-example','output_contract':{'presentation':'path to editable PPTX','evidence':'page-level mapping','rendered':'real previews','status':'honest status'}},indent=2),encoding='utf-8')
    print(json.dumps({'example_only':True,'directory':str(folder),'template':str(folder/'template.pptx'),'plan':str(folder/'plan.json')}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',required=True);p.add_argument('--width',type=int,default=960)
    a=p.parse_args();create(a.out,a.width)

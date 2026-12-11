#!/usr/bin/env python3
"""Refine the generated synthetic result slide after visual comparison.

Requires tests/integration.py output. No official case data or answers.
"""
import argparse,copy,json,pathlib,sys,xml.etree.ElementTree as ET
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
import deck,runtime

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--validation-dir',required=True)
    ap.add_argument('--out',required=True)
    a=ap.parse_args();base=pathlib.Path(a.validation_dir).resolve();out=pathlib.Path(a.out).resolve()
    plan=deck.read_json(base/'narrow/output/plan.json')
    s=plan['slides'][3]
    s['layout']='Content'
    s['operations']=[
      {'op':'delete','target':{'ph':7},'reason':'Move duplicate explanation into existing speaker notes; preserve values and headline'},
      {'op':'move','target':{'id':90},'rect_pt':[40,140,640,280]},
      {'op':'textbox','name':'Figure scope and source','rect_pt':[45,440,630,38],'font_size':14,
       'paragraphs':['Source: synthetic example, Results; arbitrary units','No replicates or uncertainty intervals were supplied'],
       'reason':'Attach the interpretation limit and source to the enlarged evidence panel'}]
    s['notes']+=' B is the largest supplied value. B minus A equals 2 arbitrary units; this is not a population or causal claim.'
    out.mkdir(parents=True,exist_ok=True);deck.write_json(out/'plan.json',plan)
    template=base/'narrow/template.pptx';path=out/'presentation.pptx'
    deck.build(template,out/'plan.json',path)
    pkg=deck.Package(path);part=pkg.slides()[3]
    chart_ns='http://schemas.openxmlformats.org/drawingml/2006/chart';c=lambda n:'{'+chart_ns+'}'+n
    chart_shape=deck.find_shape(pkg.get(part),{'id':90})
    rid=chart_shape.find('.//'+c('chart')).get(deck.q('r:id'))
    row=next(r for r in pkg.rels(part) if r['Id']==rid)
    cp=deck.resolve(part,row['Target']);cr=pkg.get(cp)
    values_before=[ET.tostring(e) for e in cr.iter() if e.tag in (c('cat'),c('val'))]
    for series in cr.findall('.//'+c('barChart')+'/'+c('ser')):
        old=series.find(c('dLbls'))
        if old is not None:series.remove(old)
        labels=ET.Element(c('dLbls'))
        tx=ET.SubElement(labels,c('txPr'));deck.sub(tx,'a:bodyPr');deck.sub(tx,'a:lstStyle')
        p=deck.sub(tx,'a:p');pp=deck.sub(p,'a:pPr');deck.sub(pp,'a:defRPr',sz=1800)
        ET.SubElement(labels,c('dLblPos'),{'val':'outEnd'})
        ET.SubElement(labels,c('showLegendKey'),{'val':'0'})
        ET.SubElement(labels,c('showVal'),{'val':'1'})
        ET.SubElement(labels,c('showCatName'),{'val':'0'})
        ET.SubElement(labels,c('showSerName'),{'val':'0'})
        ET.SubElement(labels,c('showPercent'),{'val':'0'})
        ET.SubElement(labels,c('showBubbleSize'),{'val':'0'})
        index=next((i for i,e in enumerate(series) if e.tag in (c('cat'),c('val'))),len(series))
        series.insert(index,labels)
    for axis in cr.findall('.//'+c('valAx'))+cr.findall('.//'+c('catAx')):
        for name in ('majorTickMark','minorTickMark'):
            tick=axis.find(c(name))
            if tick is None:
                tick=ET.Element(c(name));anchor=next((i for i,e in enumerate(axis) if e.tag==c('tickLblPos')),len(axis));axis.insert(anchor,tick)
            tick.set('val','none')
    assert values_before==[ET.tostring(e) for e in cr.iter() if e.tag in (c('cat'),c('val'))]
    pkg.put(cp,cr);pkg.save(path)
    log=deck.read_json(out/'changes.json');log['deck_sha256']=deck.sha(path.read_bytes())
    log['slides'][3]['changes'].append({'action':'show_native_chart_value_labels','source_data_unchanged':True,'size_pt':18})
    deck.write_json(out/'changes.json',log)
    structure=deck.audit(path,template,out/'plan.json');deck.write_json(out/'structure.json',structure)
    assert structure['status']=='structure_pass'
    code=runtime.render(path,out/'render',120)
    deck.write_json(out/'comparison-measures.json',{'kind':'same-source same-template local revision; not official benchmark',
      'old_chart_rect_pt':[385,150,285,240],'new_chart_rect_pt':[40,140,640,280],
      'old_chart_frame_fraction':285*240/(720*540),'new_chart_frame_fraction':640*280/(720*540),
      'frame_area_multiplier':640*280/(285*240),'source_values_unchanged':True,
      'target_template_parts_unchanged':all(x['layout_same_bytes_as_template'] and x['master_same_bytes_as_template'] and x['theme_same_bytes_as_template'] for x in structure['inheritance']),
      'visual_review':'pending'})
    return code

if __name__=='__main__':sys.exit(main())

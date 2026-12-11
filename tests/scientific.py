#!/usr/bin/env python3
"""Controlled source/unit/chart/arrow checks against a generated paper_demo."""
import argparse,copy,json,pathlib,sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
import deck,science,scientific_objects as objects

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--demo',required=True);p.add_argument('--out',required=True);a=p.parse_args()
    demo=pathlib.Path(a.demo).resolve();out=pathlib.Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
    plan=deck.read_json(demo/'plan.json');checks=[]
    def check(name,fn):
        try:detail=fn();checks.append({'name':name,'passed':True,'detail':detail})
        except Exception as e:checks.append({'name':name,'passed':False,'error':str(e)})
    def require(ok,message='Check failed'):
        if not ok:raise AssertionError(message)
    def valid():
        report=science.verify(plan);require(report['status']=='mechanical_checks_passed',str(report['errors']))
        audit=deck.audit(demo/'presentation.pptx',demo/'template.pptx',demo/'plan.json');require(audit['status']=='structure_pass')
        require(sum(r.get('workbook_matches_cache') is True for r in audit['native_objects']['records'])==2)
        require(sum(r.get('anchor_geometry_checked') is True for r in audit['native_objects']['records'])==7)
        render=deck.read_json(demo/'render/render.json');require(render['pptx_sha256']==deck.sha((demo/'presentation.pptx').read_bytes()))
        require(render['status']=='rendered_not_visually_reviewed' and render['pdf_pages']==6)
        return {'actual_source_rows':4,'derived_difference_pp':'3.51','native_series':2,'audited_arrow_paths':7,'real_pdf_pages':6}
    check('actual_paper_native_output_and_source_checks',valid)
    def reject(name,mutate):
        def run():
            altered=copy.deepcopy(plan);mutate(altered);r=science.verify(altered)
            require(r['status']=='failed','Defect was not detected');return r['errors']
        check(name,run)
    reject('wrong_pdf_page',lambda p:p['sources'][2].update(page=4))
    reject('numeric_substring_is_not_evidence',lambda p:p['sources'][2]['data'][2].update(value='8.54'))
    reject('incorrect_percentage_point_calculation',lambda p:p['calculations'][0].update(result='3.5'))
    reject('relative_percent_is_not_percentage_points',lambda p:p['calculations'][0].update(unit='% relative'))
    def chart_of(p):return next(x for x in p['slides'][3]['operations'] if x['op']=='chart')
    reject('swapped_category_value_bindings',lambda p:chart_of(p)['series'][0].update(value_ids=['plain34','plain18']))
    reject('wrong_test_protocol',lambda p:chart_of(p).update(context={**chart_of(p)['context'],'protocol':'single center crop'}))
    reject('fixed_slide_count_violation',lambda p:p['slides'].pop())
    reject('talk_budget_violation',lambda p:p['slides'][0].update(duration_seconds=1000))
    def mismatched_cache():
        pkg=deck.Package(demo/'presentation.pptx');part=pkg.slides()[3];cp=pkg.target(part,'chart');cr=pkg.get(cp)
        cr.find('.//{'+objects.C+'}val//{'+objects.C+'}pt/{'+objects.C+'}v').text='99.99';pkg.put(cp,cr)
        damaged=out/'cache-mismatch.pptx';pkg.save(damaged);r=objects.audit_objects(deck.Package(damaged))
        require(any(e['error']=='chart_workbook_cache_mismatch' for e in r['errors']));return r['errors']
    check('saved_chart_cache_vs_embedded_workbook',mismatched_cache)
    def broken_route():
        pkg=deck.Package(demo/'presentation.pptx');part=pkg.slides()[2];root=pkg.get(part)
        nv=next(e for e in root.findall('.//p:cNvPr',deck.NS) if e.get('descr','').startswith('Scientific fixed route: '))
        data=json.loads(nv.get('descr').split(': ',1)[1]);data['to']='99999';nv.set('descr','Scientific fixed route: '+json.dumps(data));pkg.put(part,root)
        damaged=out/'broken-arrow.pptx';pkg.save(damaged);r=objects.audit_objects(deck.Package(damaged))
        require(any(e['error']=='diagram_route_endpoint_mismatch' for e in r['errors']));return r['errors']
    check('saved_arrow_endpoint_identity',broken_route)
    def deterministic():
        deck.build(demo/'template.pptx',demo/'plan.json',out/'repeat.pptx')
        require((out/'repeat.pptx').read_bytes()==(demo/'presentation.pptx').read_bytes());return {'byte_identical':True}
    check('native_workbook_and_arrows_deterministic',deterministic)
    report={'checks':checks,'count':len(checks),'passed':sum(x['passed'] for x in checks),
      'scope':'Controlled local faults and public-source example; not official Harness gain or a visual-quality score.'}
    deck.write_json(out/'checks.json',report);print(json.dumps(report,ensure_ascii=False,indent=2));return 0 if all(x['passed'] for x in checks) else 1

if __name__=='__main__':raise SystemExit(main())

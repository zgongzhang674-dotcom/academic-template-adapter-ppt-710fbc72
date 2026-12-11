#!/usr/bin/env python3
"""Check declared source rows, units, arithmetic and talk constraints.

Literal checks do not establish that a scientific interpretation is correct.
"""
import argparse
from decimal import Decimal
import json
from pathlib import Path
import re
import shutil
import subprocess
import unicodedata
from deck import read_json,write_json,sha

def norm(t):
    return re.sub(r'\s+',' ',unicodedata.normalize('NFKC',t)).strip()

def verify(plan):
    errors=[];pending=[];checked=[];records={};used=set();sources={s['id']:s for s in plan.get('sources',[])}
    for sid,s in sources.items():
        path=Path(s['file'])
        if not path.is_file():errors.append('Missing source '+sid);continue
        if s.get('expected_sha256') and sha(path.read_bytes())!=s['expected_sha256']:errors.append('Changed source '+sid)
        excerpt=s.get('excerpt');rows=s.get('data',[])
        if not excerpt and not rows:continue
        text=None
        if path.suffix.lower()=='.pdf':
            if shutil.which('pdftotext') and isinstance(s.get('page'),int):
                p=subprocess.run(['pdftotext','-f',str(s['page']),'-l',str(s['page']),'-layout',str(path),'-'],capture_output=True,text=True,errors='replace',timeout=45)
                if p.returncode==0:text=p.stdout
            if text is None:pending.append('PDF text unavailable for '+sid+'; inspect the actual page')
        else:text=path.read_text(encoding='utf-8-sig')
        if excerpt and text is not None:
            ok=norm(excerpt) in norm(text);checked.append({'source':sid,'kind':'literal_excerpt','matched':ok})
            if not ok:errors.append('Source excerpt absent: '+sid)
        for row in rows:
            rid=row['id']
            if rid in records:errors.append('Duplicate value ID '+rid)
            records[rid]={**row,'source_id':sid}
            value=Decimal(str(row['value']))
            if not value.is_finite():errors.append('Non-finite source value '+rid)
            quote=row.get('row_text','')
            if not quote:errors.append('Numeric source row needs row_text: '+rid)
            tokens=re.findall(r'(?<![\d.])[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?(?![\d.])',norm(quote).replace('−','-'))
            if value not in [Decimal(v) for v in tokens]:errors.append('Source value is not a complete numeric token in its declared row: '+rid)
            if text is not None:
                ok=norm(quote) in norm(text);checked.append({'value_id':rid,'kind':'literal_table_row','matched':ok,'page':s.get('page')})
                if not ok:errors.append('Table row absent from actual source page: '+rid)
    for calc in plan.get('calculations',[]):
        try:
            refs=[records[i] for i in calc['inputs']];a,b=[Decimal(str(x['value'])) for x in refs]
            if refs[0].get('context')!=refs[1].get('context'):raise ValueError('Incompatible calculation conditions')
            kind=calc['operation']
            if kind=='percentage_points_delta':
                if any(x.get('context',{}).get('unit')!='%' for x in refs) or calc.get('unit')!='percentage points':raise ValueError('Percentage-point units do not match')
                actual=a-b
            elif kind=='relative_percent_reduction':
                if not a or calc.get('unit')!='% relative':raise ValueError('Relative-percent units or denominator invalid')
                actual=(a-b)/a*100
            elif kind=='difference':
                if calc.get('unit')!=refs[0].get('context',{}).get('unit'):raise ValueError('Difference units do not match')
                actual=a-b
            else:raise ValueError('Unsupported calculation')
            if abs(actual-Decimal(str(calc['result'])))>Decimal(str(calc.get('tolerance','0.000001'))):raise ValueError('Arithmetic result does not match')
            if calc['id'] in records:raise ValueError('Duplicate calculation ID')
            records[calc['id']]={'value':str(actual),'unit':calc['unit'],'inputs':calc['inputs']}
            checked.append({'calculation':calc['id'],'actual':str(actual),'unit':calc['unit'],'checked':True})
        except (KeyError,ValueError,ArithmeticError) as e:errors.append('Calculation '+calc.get('id','?')+': '+str(e))
    slides=plan.get('slides',[]);constraints=plan.get('constraints',{})
    if constraints.get('slide_count',plan.get('slide_count',len(slides)))!=len(slides):errors.append('Exact slide count mismatch')
    roles={s.get('role') for s in slides}
    for role in constraints.get('required_roles',[]):
        if role not in roles:errors.append('Required page role absent: '+role)
    durations=[s.get('duration_seconds') for s in slides]
    if 'talk_seconds' in constraints:
        if any(not isinstance(t,(int,float)) or t<=0 for t in durations):errors.append('Missing positive slide time allocation')
        elif sum(durations)>constraints['talk_seconds']:errors.append('Allocated talk exceeds given time')
    for n,s in enumerate(slides,1):
        for claim in s.get('claims',[]):
            used.update(claim.get('source_ids',[]))
            for value in claim.get('value_ids',[]):
                if value not in records:errors.append(f'Slide {n}: unknown claim value {value}')
        for op in s.get('operations',[]):
            ids=op.get('source_ids',[]);used.update(ids)
            if op['op'] in ('image','chart','diagram','table') and constraints.get('require_object_sources') and not ids:
                errors.append(f'Slide {n}: scientific object lacks source mapping')
            if any(i not in sources for i in ids):errors.append(f'Slide {n}: unknown object source')
            if op['op']=='chart':
                for series in op['series']:
                    vids=series.get('value_ids',[])
                    if not vids and constraints.get('require_chart_value_ids'):errors.append(f'Slide {n}: chart values are not bound to source records')
                    if vids and len(vids)!=len(op['categories']):errors.append(f'Slide {n}: chart value binding count mismatch')
                    for cat,value,rid in zip(op['categories'],series['values'],vids):
                        r=records.get(rid,{})
                        if r.get('source_id') not in ids:errors.append(f'Slide {n}: chart record source not cited: {rid}')
                        if str(r.get('category'))!=str(cat) or r.get('series')!=series['name'] or Decimal(str(r.get('value','NaN')))!=Decimal(str(value)):
                            errors.append(f'Slide {n}: chart category/series/value binding mismatch: {rid}')
                        if r.get('context')!=op.get('context'):errors.append(f'Slide {n}: chart conditions differ from source: {rid}')
    for sid in constraints.get('required_source_ids',[]):
        if sid not in used:errors.append('Mandatory evidence omitted: '+sid)
    return {'status':'failed' if errors else 'partial' if pending else 'mechanical_checks_passed',
      'errors':errors,'pending':pending,'checks':checked,'declared_page_count':len(slides),
      'allocated_seconds':sum(durations) if durations and all(isinstance(t,(int,float)) for t in durations) else None,
      'scientific_interpretation':'requires_source_and_render_review',
      'limitation':'Literal table rows do not prove column meaning, statistical validity or interpretation. Read the actual captions and conditions. Time allocations are a plan, not measured delivery time.'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--plan',required=True);p.add_argument('--out',required=True);a=p.parse_args()
    result=verify(read_json(a.plan));write_json(a.out,result);print(json.dumps(result,ensure_ascii=False));raise SystemExit(0 if result['status']=='mechanical_checks_passed' else 2)

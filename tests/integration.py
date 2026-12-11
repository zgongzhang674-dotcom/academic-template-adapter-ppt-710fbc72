"""Local synthetic integration checks, not official cases or Agent benchmarks."""
import copy,io,json,os,pathlib,struct,sys,time,zipfile,zlib
import xml.etree.ElementTree as ET
ROOT=pathlib.Path(__file__).resolve().parents[1]
SKILL=ROOT
sys.path.insert(0,str(SKILL/'scripts'));sys.path.insert(0,str(SKILL/'examples'))
import deck,runtime,make_example
import argparse
_parser=argparse.ArgumentParser(description=__doc__)
_parser.add_argument('--out',required=True)
WORK=pathlib.Path(_parser.parse_args().out).resolve();WORK.mkdir(parents=True,exist_ok=True)
OUT=WORK/'validation';OUT.mkdir(exist_ok=True)
results=[]
def check(name,fn):
    start=time.monotonic()
    try:
        evidence=fn();results.append({'name':name,'status':'passed','seconds':round(time.monotonic()-start,3),'evidence':evidence})
    except Exception as e:
        results.append({'name':name,'status':'failed','error':repr(e)});raise
    finally:
        deck.write_json(OUT/'checks.json',{'kind':'local synthetic integration checks','checks':results})

def expect_error(fn,contains):
    try:fn()
    except Exception as e:
        assert contains.lower() in str(e).lower(),str(e)
        return str(e)
    raise AssertionError('Expected explicit error')

def buildplan(template,plan,folder):
    folder.mkdir(parents=True,exist_ok=True);deck.write_json(folder/'plan.json',plan)
    deck.build(template,folder/'plan.json',folder/'presentation.pptx')
    return folder/'presentation.pptx'

def png(path,w=800,h=240):
    raw=bytearray()
    for y in range(h):
        raw.append(0)
        for x in range(w):
            color=(255,255,255)
            if x==40 or y==205:color=(30,45,55)
            for left,height in [(120,100),(340,120),(560,110)]:
                if left<x<left+100 and 205-height<y<205:color=(21,92,123)
            raw.extend(color)
    glyphs={
      'A':['01110','10001','10001','11111','10001','10001','10001'],
      'B':['11110','10001','10001','11110','10001','10001','11110'],
      'C':['01111','10000','10000','10000','10000','10000','01111'],
      '0':['01110','10001','10011','10101','11001','10001','01110'],
      '1':['00100','01100','00100','00100','00100','00100','01110'],
      '2':['01110','10001','00001','00010','00100','01000','11111'],
      '5':['11111','10000','11110','00001','00001','10001','01110']}
    def label(x,y,text,scale=3):
        for j,c in enumerate(text):
            for yy,row in enumerate(glyphs[c]):
                for xx,v in enumerate(row):
                    if v=='1':
                        for dy in range(scale):
                            for dx in range(scale):
                                px=x+j*6*scale+xx*scale+dx;py=y+yy*scale+dy
                                if 0<=px<w and 0<=py<h:
                                    k=py*(w*3+1)+1+px*3;raw[k:k+3]=bytes([25,40,50])
    for x,val,cat,y in [(160,'10','A',75),(380,'12','B',55),(600,'11','C',65)]:
        label(x,y,val);label(x+8,214,cat)
    for val,y in [('0',190),('5',140),('10',90),('15',40)]:label(0,y,val,2)
    def chunk(k,v):return struct.pack('>I',len(v))+k+v+struct.pack('>I',zlib.crc32(k+v)&0xffffffff)
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b''))

def embed_chart(path):
    p=deck.Package(path);part=p.slides()[3];root=p.get(part)
    wb=io.BytesIO()
    with zipfile.ZipFile(wb,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml','<Types xmlns="'+make_example.CT+'"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
        z.writestr('_rels/.rels',make_example.relationships([('officeDocument','xl/workbook.xml')]))
        z.writestr('xl/workbook.xml','<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="'+make_example.R+'"><sheets><sheet name="Data" sheetId="1" r:id="rId1"/></sheets></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels',make_example.relationships([('worksheet','worksheets/sheet1.xml')]))
        rows=''.join(f'<row r="{i}"><c r="A{i}" t="inlineStr"><is><t>{label}</t></is></c><c r="B{i}"><v>{value}</v></c></row>' for i,(label,value) in enumerate(zip('ABC',[10,12,11]),1))
        z.writestr('xl/worksheets/sheet1.xml','<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'+rows+'</sheetData></worksheet>')
    wp='ppt/embeddings/data.xlsx';p.data[wp]=wb.getvalue();p.type(wp,'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    cp='ppt/charts/chart1.xml';rid=p.link(cp,'package',wp)
    cats=''.join(f'<c:pt idx="{i}"><c:v>{label}</c:v></c:pt>' for i,label in enumerate('ABC'))
    vals=''.join(f'<c:pt idx="{i}"><c:v>{v}</c:v></c:pt>' for i,v in enumerate([10,12,11]))
    chart=f'''<c:chartSpace xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" xmlns:a="{make_example.A}" xmlns:r="{make_example.R}"><c:lang val="en-US"/><c:chart><c:autoTitleDeleted val="1"/><c:plotArea><c:layout/><c:barChart><c:barDir val="col"/><c:grouping val="clustered"/><c:ser><c:idx val="0"/><c:order val="0"/><c:tx><c:v>Arbitrary units</c:v></c:tx><c:cat><c:strRef><c:f>Data!$A$1:$A$3</c:f><c:strCache><c:ptCount val="3"/>{cats}</c:strCache></c:strRef></c:cat><c:val><c:numRef><c:f>Data!$B$1:$B$3</c:f><c:numCache><c:formatCode>0</c:formatCode><c:ptCount val="3"/>{vals}</c:numCache></c:numRef></c:val></c:ser><c:axId val="1"/><c:axId val="2"/></c:barChart><c:catAx><c:axId val="1"/><c:scaling><c:orientation val="minMax"/></c:scaling><c:axPos val="b"/><c:crossAx val="2"/><c:crosses val="autoZero"/></c:catAx><c:valAx><c:axId val="2"/><c:scaling><c:orientation val="minMax"/><c:min val="0"/><c:max val="15"/></c:scaling><c:axPos val="l"/><c:numFmt formatCode="0" sourceLinked="0"/><c:crossAx val="1"/><c:crosses val="autoZero"/></c:valAx></c:plotArea><c:plotVisOnly val="1"/></c:chart><c:externalData r:id="{rid}"><c:autoUpdate val="0"/></c:externalData></c:chartSpace>'''
    p.data[cp]=chart.encode();p.type(cp,'application/vnd.openxmlformats-officedocument.drawingml.chart+xml');r=p.link(part,'chart',cp)
    gf=ET.fromstring(f'<p:graphicFrame xmlns:p="{make_example.P}" xmlns:a="{make_example.A}" xmlns:r="{make_example.R}" xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"><p:nvGraphicFramePr><p:cNvPr id="90" name="Native chart"/><p:cNvGraphicFramePr/><p:nvPr/></p:nvGraphicFramePr><p:xfrm/><a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/chart"><c:chart r:id="{r}"/></a:graphicData></a:graphic></p:graphicFrame>')
    deck.setbox(gf,[500,140,390,250]);root.find('p:cSld/p:spTree',deck.NS).append(gf);p.put(part,root);p.save(path)
    return {'chart_sha256':deck.sha(p.data[cp]),'workbook_sha256':deck.sha(wb.getvalue())}

wide=OUT/'wide';make_example.create(wide)
plan=deck.read_json(wide/'plan.json')
# Add a real full figure and native data table while retaining source statements.
png(wide/'bars.png')
plan['slides'][2]['operations'][1]={'op':'table','target':{'ph':7},'rows':[['Condition','Value (arbitrary units)'],['A',10],['B',12],['C',11]],'font_size':22}
plan['slides'][2]['claims']=[{'text':'A=10; B=12; C=11 arbitrary units','source_ids':['Results']}]
plan['slides'][3]['layout']='Two panels'
plan['slides'][3]['operations'].append({'op':'image','target':{'ph':19},'path':str(wide/'bars.png'),'alt':'Synthetic A B C bars; exact values are in table'})
plan['slides'][4]['operations'][0]['paragraphs']=['合成示例不支持真实研究中的因果推断']
plan['slides'][4]['operations'][1]['paragraphs']=['未提供重复测量或置信区间','保留不确定性，不把示例数值写成科学结论']
wide_deck=buildplan(wide/'template.pptx',plan,wide/'output')

def initial_check():
    r=deck.audit(wide_deck,wide/'template.pptx',wide/'output/plan.json');deck.write_json(wide/'output/structure.json',r)
    assert r['status']=='structure_pass',r['issues']
    p=deck.Package(wide_deck)
    assert len(p.slides())==5
    assert sum(len(p.get(s).findall('.//a:tbl',deck.NS)) for s in p.slides())==1
    assert all(p.target(s,'notesSlide') for s in p.slides())
    assert all(row['theme_same_bytes_as_template'] and row['layout_same_bytes_as_template'] and row['master_same_bytes_as_template'] for row in r['inheritance'])
    return {'slides':5,'native_tables':1,'all_template_chains_unchanged':True,'issues':r['issues']}
check('five_slide_content_template_evidence_roundtrip',initial_check)
check('real_wide_deck_PDF_PNG',lambda: {'render_exit':runtime.render(wide_deck,wide/'output/render',120)} if True else None)
assert deck.read_json(wide/'output/render/render.json')['pdf_pages']==5
assert not deck.read_json(wide/'output/render/render.json')['render_text_mismatches']

def repeat():
    p2=buildplan(wide/'template.pptx',plan,OUT/'repeat')
    assert p2.read_bytes()==wide_deck.read_bytes()
    return {'byte_identical':True,'sha256':deck.sha(p2.read_bytes())}
check('deterministic_repeat_build',repeat)

source=wide/'source-with-chart.pptx';source.write_bytes(wide_deck.read_bytes())
# Replace the source figure on slide 4 with an actual native chart + workbook.
p=deck.Package(source);sp=p.slides()[3];rt=p.get(sp);shape=deck.find_shape(rt,{'ph':19});rt.find('p:cSld/p:spTree',deck.NS).remove(shape);p.put(sp,rt);p.save(source)
chart_proof=embed_chart(source)
narrow=OUT/'narrow';make_example.create(narrow,720)
adapt=copy.deepcopy(plan)
for i,s in enumerate(adapt['slides'],1):
    s['from_deck']=str(source);s['from_slide']=i;s['placeholder_map']={'0':'0','7':'7'};s['operations']=[]
    if i==4:
        s['operations']=[{'op':'move','target':{'id':90},'rect_pt':[385,150,285,240]}]
adapted=buildplan(narrow/'template.pptx',adapt,narrow/'output')
def migration():
    p=deck.Package(adapted);r=deck.audit(adapted,narrow/'template.pptx');deck.write_json(narrow/'output/structure.json',r)
    assert r['status']=='structure_pass',r['issues']
    assert any(deck.sha(v)==chart_proof['chart_sha256'] for k,v in p.data.items() if '/charts/' in k and k.endswith('.xml'))
    assert any(deck.sha(v)==chart_proof['workbook_sha256'] for k,v in p.data.items() if k.endswith('.xlsx'))
    assert p.size==[720,540]
    return {'slides':5,'size_pt':p.size,'chart_and_workbook_byte_preserved':True,'issues':r['issues']}
check('cross_template_native_chart_and_workbook_migration',migration)
check('real_4_by_3_PDF_PNG',lambda:{'render_exit':runtime.render(adapted,narrow/'output/render',120)})
assert deck.read_json(narrow/'output/render/render.json')['pdf_pages']==5
assert not deck.read_json(narrow/'output/render/render.json')['render_text_mismatches']

clone={'case_id':'clones','sources':plan['sources'],'slide_count':2,'slides':[copy.deepcopy(adapt['slides'][0]) for _ in range(2)]}
for i,s in enumerate(clone['slides']):s['notes']='Unique clone '+str(i)
cloned=buildplan(narrow/'template.pptx',clone,OUT/'clones')
def unique_notes():
    p=deck.Package(cloned);parts=[p.target(s,'notesSlide') for s in p.slides()]
    assert len(set(parts))==2
    for i,n in enumerate(parts):
        assert 'Unique clone '+str(i) in deck.txt(p.get(n))
        assert 'Unique clone '+str(1-i) not in deck.txt(p.get(n))
    return {'separate_notes_parts':True,'original_notes_retained':all('Sources' in deck.txt(p.get(n)) for n in parts)}
check('repeated_reference_clones_have_independent_notes',unique_notes)

def bad_plan(kind):
    bad=copy.deepcopy(plan)
    if kind=='layout':bad['slides'][1]['layout']='not a real layout'
    if kind=='figure':bad['slides'][3]['operations'][-1]['path']='/no/such/figure.png'
    if kind=='source':bad['slides'][1]['claims'][0]['source_ids']=['invented']
    if kind=='placeholder':bad['slides'][0]['operations'][0]['target']={'ph':12345}
    return bad
for kind,part in [('layout','Layout'),('figure','No such file'),('source','unresolved'),('placeholder','selector')]:
    check('reject_missing_'+kind,lambda k=kind,p=part:expect_error(lambda:buildplan(wide/'template.pptx',bad_plan(k),OUT/('bad-'+k)),p))

def defect_comparison():
    p=deck.Package(wide_deck)
    root=p.get(p.slides()[3]);pic=deck.find_shape(root,{'ph':19});deck.setbox(pic,[500,150,300,300]);p.put(p.slides()[3],root)
    root=p.get(p.slides()[4]);body=deck.find_shape(root,{'ph':7});deck.setbox(body,[40,490,800,100]);p.put(p.slides()[4],root)
    bad=OUT/'deliberately-defective.pptx';p.save(bad)
    baseline=deck.audit(bad,wide/'template.pptx');fixed=deck.audit(wide_deck,wide/'template.pptx')
    codes=[x['code'] for x in baseline['issues']]
    assert 'image_distortion' in codes and 'outside_slide' in codes
    assert not any(x['severity']=='error' for x in fixed['issues'])
    return {'kind':'controlled defect injection, not a base Agent benchmark','before':baseline['issues'],'after':fixed['issues']}
check('controlled_geometry_defects_detected_and_corrected',defect_comparison)

def font_missing():
    p=deck.Package(wide_deck)
    for n in p.data:
        if '/theme/' in n and n.endswith('.xml'):p.data[n]=p.data[n].replace(b'Nimbus Sans',b'NoSuchAcademicFont987')
    out=OUT/'missing-font';out.mkdir(exist_ok=True);path=out/'presentation.pptx';p.save(path)
    runtime.render(path,out/'render',120);r=deck.read_json(out/'render/render.json')
    assert any(x['requested']=='NoSuchAcademicFont987' and not x['exact_family'] for x in r['font_substitutions'])
    return {'substitution_reported':True}
check('missing_font_is_reported',font_missing)

def export_missing():
    old=os.environ['PATH'];os.environ['PATH']='/no/tools'
    try:code=runtime.render(wide_deck,OUT/'no-renderer',10)
    finally:os.environ['PATH']=old
    r=deck.read_json(OUT/'no-renderer/render.json');assert code==2 and r['status']=='partial' and r['pdf'] is None
    return {'honest_partial':True,'no_fake_pdf':True}
check('missing_renderer_honest_partial',export_missing)

def contracts():
    out=OUT/('contract-'+str(time.time_ns()));runtime.start(wide/'case.json',out)
    assert runtime.check(wide/'case.json',out/'result.json')==2
    r=deck.read_json(out/'result.json');r.update(presentation=str(wide_deck),evidence=str(wide/'output/evidence.json'),rendered=str(wide/'output/render/presentation.pdf'),status='partial')
    deck.write_json(out/'result.json',r);assert runtime.check(wide/'case.json',out/'result.json')==0
    return {'incomplete_fields_rejected':True,'original_fields_preserved':True}
check('original_contract_checkpoint_and_validation',contracts)
print(json.dumps({'checks':len(results),'passed':sum(r['status']=='passed' for r in results)},indent=2))

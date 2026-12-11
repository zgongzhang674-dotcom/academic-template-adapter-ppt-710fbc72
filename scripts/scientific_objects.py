"""Native charts and connected scientific schematics; no raster substitution."""
import copy
from decimal import Decimal, InvalidOperation
import io
import json
import math
import re
import xml.etree.ElementTree as ET
import zipfile
import deck as d

C='http://schemas.openxmlformats.org/drawingml/2006/chart'
X='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
ET.register_namespace('c',C)

def ce(parent,name,**attrs):
    return ET.SubElement(parent,'{'+C+'}'+name,{k:str(v) for k,v in attrs.items()})

def number(value):
    try: x=Decimal(str(value))
    except InvalidOperation as e: raise ValueError('Chart values must be explicit numbers') from e
    if not x.is_finite(): raise ValueError('Non-finite chart value')
    return str(x)

def rich(parent, text=None, size=18):
    body=parent
    d.sub(body,'a:bodyPr');d.sub(body,'a:lstStyle');p=d.sub(body,'a:p')
    pp=d.sub(p,'a:pPr');rp=d.sub(pp,'a:defRPr',sz=round(size*100))
    d.sub(d.sub(rp,'a:solidFill'),'a:schemeClr',val='tx1')
    d.sub(rp,'a:latin',typeface='+mn-lt');d.sub(rp,'a:ea',typeface='+mn-ea')
    if text is not None:
        r=d.sub(p,'a:r');r.append(copy.deepcopy(rp));r[-1].tag=d.q('a:rPr');d.sub(r,'a:t').text=str(text)

def workbook(categories, series):
    q=lambda x:'{'+X+'}'+x
    ws=ET.Element(q('worksheet'));data=ET.SubElement(ws,q('sheetData'))
    rows=[['Category']+[s['name'] for s in series]]+[[c]+[s['values'][i] for s in series] for i,c in enumerate(categories)]
    for i,row in enumerate(rows,1):
        rr=ET.SubElement(data,q('row'),{'r':str(i)})
        for j,v in enumerate(row):
            attrs={'r':chr(65+j)+str(i)}
            if i==1 or j==0:
                attrs['t']='inlineStr';cell=ET.SubElement(rr,q('c'),attrs)
                ET.SubElement(ET.SubElement(cell,q('is')),q('t')).text=str(v)
            else: ET.SubElement(ET.SubElement(rr,q('c'),attrs),q('v')).text=number(v)
    wb=ET.Element(q('workbook'));sheet=ET.SubElement(ET.SubElement(wb,q('sheets')),q('sheet'),{'name':'Data','sheetId':'1',d.q('r:id'):'rId1'})
    rel=lambda kind,target: d.xml(ET.fromstring('<Relationships xmlns="'+d.NS['rel']+'"><Relationship Id="rId1" Type="'+d.REL+kind+'" Target="'+target+'"/></Relationships>'))
    ct='<Types xmlns="'+d.NS['ct']+'"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>'
    entries={'[Content_Types].xml':ct.encode(),'_rels/.rels':rel('officeDocument','xl/workbook.xml'),
             'xl/workbook.xml':ET.tostring(wb,encoding='utf-8',xml_declaration=True),
             'xl/_rels/workbook.xml.rels':rel('worksheet','worksheets/sheet1.xml'),
             'xl/worksheets/sheet1.xml':ET.tostring(ws,encoding='utf-8',xml_declaration=True)}
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
        for name,data in sorted(entries.items()):
            info=zipfile.ZipInfo(name,(2020,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,data)
    return buf.getvalue()

def chart(pkg,part,root,op,target=None):
    cats=op['categories'];series=op['series'];fs=float(op.get('font_size',18))
    if not cats or not series or len(series)>8 or len(set(cats))!=len(cats):
        raise ValueError('Chart needs distinct categories and 1-8 series')
    for s in series:
        if len(s['values'])!=len(cats): raise ValueError('Chart series/category length mismatch')
        for v in s['values']: number(v)
    vals=[Decimal(number(v)) for s in series for v in s['values']]
    minimum=Decimal(number(op.get('axis_min',min(Decimal(0),min(vals)))))
    maximum=Decimal(number(op.get('axis_max',max(Decimal(1),max(vals))*Decimal('1.15'))))
    if minimum>min(vals) or maximum<max(vals) or minimum>=maximum:
        raise ValueError('Chart axis excludes supplied values')
    if minimum>0 and not op.get('truncated_axis_reason'):
        raise ValueError('Nonzero bar-chart baseline requires explicit justification')
    wp=pkg.unique('ppt/embeddings','xlsx');pkg.data[wp]=workbook(cats,series)
    pkg.type(wp,'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    cp=pkg.unique('ppt/charts','xml');wr=pkg.link(cp,'package',wp)
    cs=ET.Element('{'+C+'}chartSpace');ce(cs,'lang',val='en-US');ch=ce(cs,'chart');ce(ch,'autoTitleDeleted',val=1)
    area=ce(ch,'plotArea');ce(area,'layout');bar=ce(area,'barChart');ce(bar,'barDir',val='col');ce(bar,'grouping',val='clustered');ce(bar,'varyColors',val=0)
    for j,s in enumerate(series):
        se=ce(bar,'ser');ce(se,'idx',val=j);ce(se,'order',val=j)
        sr=ce(ce(se,'tx'),'strRef');ce(sr,'f').text=f'Data!${chr(66+j)}$1'
        cache=ce(sr,'strCache');ce(cache,'ptCount',val=1);ce(ce(cache,'pt',idx=0),'v').text=s['name']
        sp=ce(se,'spPr');d.sub(d.sub(sp,'a:solidFill'),'a:schemeClr',val=s.get('color','accent'+str(j+1)))
        d.sub(d.sub(sp,'a:ln'),'a:noFill');ce(se,'invertIfNegative',val=0)
        labels=ce(se,'dLbls');ce(labels,'numFmt',formatCode=op.get('label_format','0.##'),sourceLinked=0)
        rich(ce(labels,'txPr'),size=fs);ce(labels,'dLblPos',val='outEnd')
        for key,val in [('showLegendKey',0),('showVal',1),('showCatName',0),('showSerName',0),('showPercent',0),('showBubbleSize',0)]:ce(labels,key,val=val)
        sr=ce(ce(se,'cat'),'strRef');ce(sr,'f').text=f'Data!$A$2:$A${len(cats)+1}'
        cache=ce(sr,'strCache');ce(cache,'ptCount',val=len(cats))
        for i,v in enumerate(cats): ce(ce(cache,'pt',idx=i),'v').text=str(v)
        sr=ce(ce(se,'val'),'numRef');ce(sr,'f').text=f'Data!${chr(66+j)}$2:${chr(66+j)}${len(cats)+1}'
        cache=ce(sr,'numCache');ce(cache,'formatCode').text=op.get('label_format','0.##');ce(cache,'ptCount',val=len(cats))
        for i,v in enumerate(s['values']):ce(ce(cache,'pt',idx=i),'v').text=number(v)
    ce(bar,'gapWidth',val=op.get('gap_width',110));ce(bar,'overlap',val=0);ce(bar,'axId',val=1);ce(bar,'axId',val=2)
    for kind,aid,pos,cross in [('catAx',1,'b',2),('valAx',2,'l',1)]:
        ax=ce(area,kind);ce(ax,'axId',val=aid);sc=ce(ax,'scaling');ce(sc,'orientation',val='minMax')
        if kind=='valAx':ce(sc,'max',val=maximum);ce(sc,'min',val=minimum)
        ce(ax,'delete',val=0);ce(ax,'axPos',val=pos)
        if kind=='valAx' and op.get('axis_title'):
            ti=ce(ax,'title');rich(ce(ce(ti,'tx'),'rich'),op['axis_title'],fs);ce(ti,'overlay',val=0)
        if kind=='valAx':ce(ax,'numFmt',formatCode=op.get('axis_format','0'),sourceLinked=0)
        ce(ax,'majorTickMark',val='none');ce(ax,'minorTickMark',val='none');ce(ax,'tickLblPos',val='nextTo')
        rich(ce(ax,'txPr'),size=fs);ce(ax,'crossAx',val=cross);ce(ax,'crosses',val='autoZero')
        if kind=='valAx':
            ce(ax,'crossBetween',val='between')
            if op.get('axis_major_unit'):ce(ax,'majorUnit',val=number(op['axis_major_unit']))
    if len(series)>1:
        legend=ce(ch,'legend');ce(legend,'legendPos',val='b');ce(legend,'overlay',val=0);rich(ce(legend,'txPr'),size=fs)
    ce(ch,'plotVisOnly',val=1);ce(ch,'dispBlanksAs',val='gap')
    sp=ce(cs,'spPr');d.sub(sp,'a:noFill');d.sub(d.sub(sp,'a:ln'),'a:noFill');rich(ce(cs,'txPr'),size=fs)
    ed=ce(cs,'externalData');ed.set(d.q('r:id'),wr);ce(ed,'autoUpdate',val=0)
    pkg.put(cp,cs);pkg.type(cp,'application/vnd.openxmlformats-officedocument.drawingml.chart+xml')
    rid=pkg.link(part,'chart',cp);shape=ET.Element(d.q('p:graphicFrame'));nv=d.sub(shape,'p:nvGraphicFramePr')
    d.sub(nv,'p:cNvPr',id=d.sid(target) if target is not None else d.new_id(root),name=op.get('name','Native scientific chart'))
    d.sub(nv,'p:cNvGraphicFramePr');np=d.sub(nv,'p:nvPr')
    if target is not None and d.ph(target):np.append(copy.deepcopy(target.find('.//p:ph',d.NS)))
    d.setbox(shape,op.get('rect_pt') or d.inherited_box(pkg,part,target))
    gd=d.sub(d.sub(shape,'a:graphic'),'a:graphicData',uri=C);ce(gd,'chart').set(d.q('r:id'),rid)
    d.replace_shape(root,target,shape)
    return shape

def anchor(node,port):
    x,y,w,h=node['rect_pt']
    return {'top':([x+w/2,y],0),'left':([x,y+h/2],1),'bottom':([x+w/2,y+h],2),'right':([x+w,y+h/2],3)}[port]

def diagram(root,op):
    nodes=op['nodes'];edges=op['edges'];mapping={}
    if not nodes or len({n['id'] for n in nodes})!=len(nodes):raise ValueError('Diagram node IDs must be nonempty and unique')
    tree=root.find('p:cSld/p:spTree',d.NS);insert_at=len(tree)
    for n in nodes:
        kind=n.get('kind','roundRect')
        if kind not in ('text','rect','roundRect','ellipse'):raise ValueError('Unsupported native node geometry')
        sh=d.textbox(root,n['id'],n['rect_pt'],n['text'],n.get('font_size',22),n.get('text_color','tx1'))
        sh.find('.//p:cNvPr',d.NS).set('descr','Scientific diagram node: '+n['id'])
        sp=sh.find('p:spPr',d.NS);sp.find('a:prstGeom',d.NS).set('prst','rect' if kind=='text' else kind)
        for e in list(sp):
            if e.tag==d.q('a:noFill'):sp.remove(e)
        if kind=='text':d.sub(sp,'a:noFill')
        else:d.sub(d.sub(sp,'a:solidFill'),'a:schemeClr',val=n.get('fill','bg1'))
        ln=d.sub(sp,'a:ln',w=round(n.get('line_width',1.5)*d.EMU))
        if kind=='text':d.sub(ln,'a:noFill')
        else:d.sub(d.sub(ln,'a:solidFill'),'a:schemeClr',val=n.get('line_color','accent1'))
        body=sh.find('p:txBody',d.NS);body.find('a:bodyPr',d.NS).set('anchor','ctr')
        for p in body.findall('a:p',d.NS):
            pp=p.find('a:pPr',d.NS)
            if pp is None:pp=ET.Element(d.q('a:pPr'));p.insert(0,pp)
            pp.set('algn','ctr')
        mapping[n['id']]={**n,'shape_id':d.sid(sh)}
    for edge in edges:
        if edge['from'] not in mapping or edge['to'] not in mapping:raise ValueError('Diagram connector endpoint is unknown')
        a,ai=anchor(mapping[edge['from']],edge.get('from_port','right'))
        b,bi=anchor(mapping[edge['to']],edge.get('to_port','left'))
        pts=[a]+edge.get('via',[])+[b]
        if any(len(p)!=2 or not all(math.isfinite(float(v)) for v in p) for p in pts):raise ValueError('Invalid connector route')
        x=min(p[0] for p in pts);y=min(p[1] for p in pts);w=max(.01,max(p[0] for p in pts)-x);h=max(.01,max(p[1] for p in pts)-y)
        routed=len(pts)>2
        sh=ET.Element(d.q('p:sp' if routed else 'p:cxnSp'));nv=d.sub(sh,'p:nvSpPr' if routed else 'p:nvCxnSpPr')
        metadata={'from':mapping[edge['from']]['shape_id'],'to':mapping[edge['to']]['shape_id'],
                  'from_port':edge.get('from_port','right'),'to_port':edge.get('to_port','left'),'route_pt':pts}
        d.sub(nv,'p:cNvPr',id=d.new_id(root),name=edge.get('name',edge['from']+' -> '+edge['to']),descr='Scientific fixed route: '+json.dumps(metadata))
        # Some Office importers reroute attached custom connectors through nodes.
        # Keep a native editable fixed route and audit its endpoints explicitly.
        # Moving a node in an editor requires updating/rebuilding its arrows.
        d.sub(nv,'p:cNvSpPr' if routed else 'p:cNvCxnSpPr');d.sub(nv,'p:nvPr')
        sp=d.sub(sh,'p:spPr');d.setbox(sh,[x,y,w,h]);geom=d.sub(sp,'a:custGeom')
        for k in ('avLst','gdLst','ahLst','cxnLst'):d.sub(geom,'a:'+k)
        d.sub(geom,'a:rect',l=0,t=0,r='r',b='b');path=d.sub(d.sub(geom,'a:pathLst'),'a:path',w=round(w*d.EMU),h=round(h*d.EMU),fill='none')
        for i,p in enumerate(pts):d.sub(d.sub(path,'a:moveTo' if i==0 else 'a:lnTo'),'a:pt',x=round((p[0]-x)*d.EMU),y=round((p[1]-y)*d.EMU))
        d.sub(sp,'a:noFill');ln=d.sub(sp,'a:ln',w=round(edge.get('width',2)*d.EMU));d.sub(d.sub(ln,'a:solidFill'),'a:schemeClr',val=edge.get('color','accent1'))
        if edge.get('dash'):d.sub(ln,'a:prstDash',val='dash')
        d.sub(ln,'a:tailEnd',type='triangle',w='med',len='med');tree.insert(insert_at,sh);insert_at+=1
    return mapping

def audit_objects(pkg):
    """Read native saved data, not just the plan. Verify caches against workbook."""
    records=[];errors=[]
    for slide,part in enumerate(pkg.slides(),1):
        root=pkg.get(part);ids={e.get('id') for e in root.findall('.//p:cNvPr',d.NS)}
        for co in root.findall('.//p:cxnSp',d.NS)+root.findall('.//p:sp',d.NS):
            for endpoint in ('stCxn','endCxn'):
                e=co.find('.//a:'+endpoint,d.NS)
                if e is not None and e.get('id') not in ids:errors.append({'slide':slide,'error':'dangling_connector','shape':d.sid(co)})
            nv=co.find('.//p:cNvPr',d.NS);desc=nv.get('descr','') if nv is not None else ''
            if desc.startswith('Scientific fixed route: '):
                meta=json.loads(desc.split(': ',1)[1]);valid=True
                route=co.find('p:spPr/a:custGeom/a:pathLst/a:path',d.NS);x,y,w,h=d.box(co)
                points=[[x+int(p.get('x'))*w/int(route.get('w')),y+int(p.get('y'))*h/int(route.get('h'))] for p in route.findall('.//a:pt',d.NS)]
                if len(points)!=len(meta['route_pt']) or any(abs(a-b)>.1 for p,q in zip(points,meta['route_pt']) for a,b in zip(p,q)):valid=False
                for key,point in [('from',points[0]),('to',points[-1])]:
                    if meta[key] not in ids:valid=False;continue
                    node=d.find_shape(root,{'id':meta[key]});expected,_=anchor({'rect_pt':d.box(node)},meta[key+'_port'])
                    if any(abs(a-b)>.1 for a,b in zip(expected,point)):valid=False
                records.append({'slide':slide,'connector':d.sid(co),'fixed_route':True,'source_node':meta['from'],'target_node':meta['to'],'anchor_geometry_checked':valid})
                if not valid:errors.append({'slide':slide,'error':'diagram_route_endpoint_mismatch','shape':d.sid(co)})
        for rr in pkg.rels(part):
            if not rr['Type'].endswith('/chart'):continue
            cp=d.resolve(part,rr['Target']);cr=pkg.get(cp);wp=pkg.target(cp,'package')
            if not wp or wp not in pkg.data:errors.append({'slide':slide,'error':'chart_workbook_missing'});continue
            if not zipfile.is_zipfile(io.BytesIO(pkg.data[wp])):
                records.append({'slide':slide,'chart':cp,'workbook_matches_cache':None,'limitation':'Unsupported non-XLSX workbook; inspect using the actual authoring tool.'});continue
            with zipfile.ZipFile(io.BytesIO(pkg.data[wp])) as z:
                if 'xl/worksheets/sheet1.xml' not in z.namelist():
                    records.append({'slide':slide,'chart':cp,'workbook_matches_cache':None,'limitation':'Unsupported workbook sheet layout; inspect with available Office tool.'});continue
                ws=ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
                strings=[]
                if 'xl/sharedStrings.xml' in z.namelist():
                    strings=[''.join(e.itertext()) for e in ET.fromstring(z.read('xl/sharedStrings.xml'))]
                cells={}
                for e in ws.findall('.//{'+X+'}c'):
                    v=e.find('{'+X+'}v');value=v.text if v is not None else ''.join(e.find('{'+X+'}is').itertext()) if e.find('{'+X+'}is') is not None else ''
                    cells[e.get('r')]=strings[int(value)] if e.get('t')=='s' else value
            def values_at(formula):
                if not formula:return None
                m=re.fullmatch(r"(?:'Data'|Data)!\$?([A-Z]+)\$?(\d+)(?::\$?([A-Z]+)\$?(\d+))?",formula)
                if not m or (m[3] and m[3]!=m[1]):return None
                return [cells.get(m[1]+str(i)) for i in range(int(m[2]),int(m[4] or m[2])+1)]
            for j,s in enumerate(cr.findall('.//{'+C+'}barChart/{'+C+'}ser')):
                cats=[v.text for v in s.findall('.//{'+C+'}cat//{'+C+'}pt/{'+C+'}v')]
                vals=[v.text for v in s.findall('.//{'+C+'}val//{'+C+'}pt/{'+C+'}v')]
                names=[v.text for v in s.findall('./{'+C+'}tx//{'+C+'}v')]
                cf=s.find('.//{'+C+'}cat//{'+C+'}f');vf=s.find('.//{'+C+'}val//{'+C+'}f');nf=s.find('./{'+C+'}tx//{'+C+'}f')
                source_cats=values_at(cf.text if cf is not None else None);source_vals=values_at(vf.text if vf is not None else None)
                if source_cats is None or source_vals is None:
                    records.append({'slide':slide,'chart':cp,'series':names,'workbook_matches_cache':None,'limitation':'Unsupported workbook reference; inspect with available Office tool.'});continue
                try:
                    valid=(cats==source_cats and len(vals)==len(source_vals) and bool(vals) and all(v is not None and Decimal(v)==Decimal(a) for a,v in zip(vals,source_vals)) and (nf is None or names==values_at(nf.text)))
                except InvalidOperation:valid=False
                records.append({'slide':slide,'chart':cp,'series':names,'categories':cats,'values':vals,'workbook_matches_cache':valid})
                if not valid:errors.append({'slide':slide,'error':'chart_workbook_cache_mismatch','chart':cp,'series':j})
    return {'records':records,'errors':errors}

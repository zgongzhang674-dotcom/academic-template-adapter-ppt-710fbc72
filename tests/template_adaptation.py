"""Checks for observed real-template faults. Not an official or visual-quality score."""
import argparse,copy,json,pathlib,sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
import deck,scientific_objects as objects,runtime

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--templates',required=True);p.add_argument('--demo',required=True)
    p.add_argument('--candidate',required=True,help='Output of examples/template_demo.py --refine')
    p.add_argument('--out',required=True);a=p.parse_args()
    templates=pathlib.Path(a.templates).resolve();demo=pathlib.Path(a.demo).resolve()
    candidate=pathlib.Path(a.candidate).resolve();out=pathlib.Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
    source=deck.Package(demo/'presentation.pptx');base=deck.read_json(demo/'plan.json');checks=[]
    def require(ok,msg='Check failed'):
        if not ok:raise AssertionError(msg)
    def check(name,fn):
        try:detail=fn();checks.append(dict(name=name,passed=True,detail=detail))
        except Exception as e:checks.append(dict(name=name,passed=False,error=str(e)))
    def uccs_inheritance():
        pkg=deck.Package(templates/'uccs-wide.pptx');part='ppt/slideLayouts/slideLayout2.xml'
        obj=deck.find_shape(pkg.get(part),{'ph':1});master=pkg.target(part,'slideMaster')
        body=next(s for s in deck.shapes(pkg.get(master)) if deck.ph(s) and deck.ph(s)['type']=='body')
        box=deck.inherited_box(pkg,part,obj);style=deck.style(pkg,part,obj)
        require(box==deck.box(body) and box is not None,'Content must inherit the actual master body rectangle')
        require(style['size_pt']==28 and style['latin']=='Arial Black',str(style))
        return dict(rect_pt=box,primary_style=style)
    check('actual_obj_to_master_body_and_txStyles',uccs_inheritance)
    def image_slot():
        plan=copy.deepcopy(base);plan['slides']=[copy.deepcopy(base['slides'][1])];plan['slide_count']=1;plan.pop('constraints',None)
        spec=plan['slides'][0];op=copy.deepcopy(next(o for o in spec['operations'] if o['op']=='image'))
        op.pop('rect_pt',None);op['target']={'ph':1}
        spec.update(layout='ppt/slideLayouts/slideLayout2.xml',operations=[{'op':'text','target':{'ph':0},'paragraphs':['Original source figure']},op])
        dest=out/'image-slot';dest.mkdir(exist_ok=True);deck.write_json(dest/'plan.json',plan)
        deck.build(templates/'uccs-wide.pptx',dest/'plan.json',dest/'presentation.pptx')
        audit=deck.audit(dest/'presentation.pptx',templates/'uccs-wide.pptx',dest/'plan.json')
        require(audit['status']=='structure_pass',str(audit['issues']))
        require(runtime.render(dest/'presentation.pptx',dest/'render',120)==0)
        return {'real_pdf_pages':1,'master_body_geometry_used':True,'still_requires_visual_review':True}
    check('original_figure_in_inherited_content_slot',image_slot)
    def saved_artifacts():
        rows=[]
        for name in ('uccs-wide','uw-wide','uw-standard'):
            directory=candidate/name;pkg=deck.Package(directory/'presentation.pptx')
            audit=deck.audit(directory/'presentation.pptx',templates/(name+'.pptx'),directory/'plan.json')
            render=deck.read_json(directory/'render/render.json')
            require(audit['status']=='structure_pass',str(audit['issues']))
            require(render['pptx_sha256']==deck.sha((directory/'presentation.pptx').read_bytes()))
            require(render['pdf_pages']==6 and render['status']=='rendered_not_visually_reviewed')
            native=audit['native_objects']['records']
            require(sum(r.get('anchor_geometry_checked') is True for r in native)==7)
            require(sum(r.get('workbook_matches_cache') is True for r in native)==2)
            rows.append(dict(template=name,pages=6,unchanged_template_parts=True,arrows=7,chart_series=2))
        return rows
    check('three_templates_real_render_hashes_and_native_objects',saved_artifacts)
    def repeated_template_graphics():
        import pymupdf
        rows=[]
        for name in ('uw-wide','uw-standard'):
            pkg=deck.Package(templates/(name+'.pptx'));layout='ppt/slideLayouts/slideLayout3.xml'
            pictures=[deck.inherited_box(pkg,layout,s) for s in deck.shapes(pkg.get(layout)) if s.tag==deck.q('p:pic') and deck.ph(s) is None]
            report=deck.read_json(candidate/name/'render/render.json')
            doc=pymupdf.open(report['pdf']);require(len(pictures)==2,'Template graphics changed; inspect reference again')
            for x,y,w,h in pictures:
                rect=pymupdf.Rect(x,y,x+w,y+h)
                pix=[page.get_pixmap(matrix=pymupdf.Matrix(2,2),clip=rect,alpha=False) for page in doc]
                require(len(set(pix[0].samples))>8,'The reference region is unexpectedly blank')
                require(len({deck.sha(p.samples) for p in pix})==1,'Repeated template graphic differs; inspect all pages')
            rows.append({'template':name,'identical_nonblank_logo_regions':len(pictures),'pages':len(doc)})
        return rows
    check('actual_pdf_template_graphics_on_every_page',repeated_template_graphics)
    def preserved_content():
        workbooks={deck.sha(source.data[source.target(deck.resolve(part,r['Target']),'package')]) for part in source.slides() for r in source.rels(part) if r['Type'].endswith('/chart')}
        source_images={deck.sha(source.data[deck.resolve(part,r['Target'])]) for part in source.slides() for r in source.rels(part) if r['Type'].endswith('/image')}
        for name in ('uccs-wide','uw-wide','uw-standard'):
            pkg=deck.Package(candidate/name/'presentation.pptx')
            actual={deck.sha(pkg.data[pkg.target(deck.resolve(part,r['Target']),'package')]) for part in pkg.slides() for r in pkg.rels(part) if r['Type'].endswith('/chart')}
            images={deck.sha(pkg.data[deck.resolve(part,r['Target'])]) for part in pkg.slides() for r in pkg.rels(part) if r['Type'].endswith('/image')}
            require(workbooks==actual and source_images==images,'Data workbook or original research image changed')
            for old,new in zip(source.slides(),pkg.slides()):
                require(deck.txt(source.get(source.target(old,'notesSlide'))) in deck.txt(pkg.get(pkg.target(new,'notesSlide'))),'Source speaker notes omitted')
        return {'original_workbook_bytes':True,'original_figure_bytes':True,'source_notes_retained':True}
    check('workbooks_images_and_notes_preserved',preserved_content)
    def palette():
        summary=deck.template_summary(deck.Package(templates/'uw-standard.pptx'))
        colors=summary['theme_colors']['ppt/theme/theme1.xml']
        require(colors['lt1']['val']=='E8D3A2' and colors['accent3']['val']=='FFFFFF')
        return {'lt1_is_gold_not_white':True,'actual_palette_exposed':True}
    check('inspect_reports_actual_theme_values',palette)
    def repeat():
        for name in ('uccs-wide','uw-wide','uw-standard'):
            target=out/'repeat'/name/'presentation.pptx'
            deck.build(templates/(name+'.pptx'),candidate/name/'plan.json',target)
            require(target.read_bytes()==(candidate/name/'presentation.pptx').read_bytes(),name+' build was not deterministic')
        return {'byte_identical_decks':3}
    check('repeated_real_template_builds',repeat)
    def copy_on_write():
        pkg=deck.Package(source.path);part=pkg.slides()[3];root=pkg.get(part)
        old_chart=pkg.target(part,'chart');old_bytes=pkg.data[old_chart];wb=pkg.target(old_chart,'package');data=pkg.data[wb]
        deck.adapt_native_style(pkg,part,root,{'scheme_color_map':{'accent1':'accent3'},'content_font_scale':.75,'min_content_font_pt':14,'adaptation_reason':'Controlled test'})
        new_chart=pkg.target(part,'chart')
        require(new_chart!=old_chart and pkg.data[old_chart]==old_bytes,'Shared source chart mutated')
        require(pkg.data[pkg.target(new_chart,'package')]==data,'Native data changed during style adaptation')
        return {'source_chart_unchanged':True,'new_chart_part':True,'same_workbook_bytes':True}
    check('chart_style_copy_on_write',copy_on_write)
    def invalid_options():
        cases=[{'scheme_color_map':{'accent1':'#fff'}},{'content_font_scale':.1,'min_content_font_pt':14},
               {'content_font_scale':.75,'min_content_font_pt':-1},{'content_font_scale':.75,'min_content_font_pt':float('nan')}]
        count=0
        for options in cases+[{'scheme_color_map':{'accent1':'accent3'},'adaptation_reason':''}]:
            config={'adaptation_reason':'Controlled rejection',**options};pkg=deck.Package(source.path);part=pkg.slides()[3]
            try:deck.adapt_native_style(pkg,part,pkg.get(part),config)
            except ValueError:count+=1
        require(count==5,'Invalid adaptation option accepted');return {'invalid_options_rejected':count}
    check('invalid_palette_font_floor_or_missing_reason_rejected',invalid_options)
    def invalid_geometry():
        count=0
        for rect in ([0,0,-1,100],[0,0,10000,100],[0,0,float('nan'),100]):
            pkg=deck.Package(templates/'uw-standard.pptx')
            try:deck.migrate(pkg,source,source.slides()[0],'ppt/slides/probe.xml','ppt/slideLayouts/slideLayout3.xml',
                             {'content_rect_pt':rect,'adaptation_reason':'Controlled rejection','placeholder_map':{'0':'0'}},[])
            except ValueError:count+=1
        shape=deck.find_shape(source.get(source.slides()[0]),{'ph':0})
        try:deck.text_body(shape,['unchanged'],insets_pt=[-1,0,0,0])
        except ValueError:count+=1
        require(count==4);return {'invalid_content_rectangles_and_insets_rejected':4}
    check('invalid_reflow_bounds_and_text_insets_rejected',invalid_geometry)
    report=dict(checks=checks,count=len(checks),passed=sum(c['passed'] for c in checks),scope=__doc__)
    deck.write_json(out/'checks.json',report);print(json.dumps(report,ensure_ascii=False,indent=2))
    return 0 if all(c['passed'] for c in checks) else 1

if __name__=='__main__':raise SystemExit(main())

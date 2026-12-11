#!/usr/bin/env python3
"""Template-bound OOXML editing. Python 3.10+, standard library only.

Does not infer science, fabricate data, or silently shrink text. See interface.md.
"""
import argparse
import copy
import hashlib
import io
import json
import math
import os
from pathlib import Path
import posixpath as pp
import re
import struct
import sys
import unicodedata
import xml.etree.ElementTree as ET
import zipfile

NS = {
    'p': 'http://schemas.openxmlformats.org/presentationml/2006/main',
    'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
    'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
    'rel': 'http://schemas.openxmlformats.org/package/2006/relationships',
    'ct': 'http://schemas.openxmlformats.org/package/2006/content-types',
}
for k, v in NS.items():
    ET.register_namespace(k, v)
REL = NS['r'] + '/'
EMU = 12700  # drawing coordinates exposed by this tool are points, never inches
SLIDE_CT = 'application/vnd.openxmlformats-officedocument.presentationml.slide+xml'
NOTE_CT = 'application/vnd.openxmlformats-officedocument.presentationml.notesSlide+xml'
EXTRA_NAMESPACES = {}


def q(name):
    p, n = name.split(':')
    return '{' + NS[p] + '}' + n


def sub(parent, tag, **attrs):
    return ET.SubElement(parent, q(tag), {k: str(v) for k, v in attrs.items()})


def xml(root):
    data = ET.tostring(root, encoding='utf-8', xml_declaration=True)
    # Markup-compatibility attributes refer to prefixes as strings. ElementTree
    # otherwise drops declarations used only in mc:Ignorable / Choice Requires.
    needed = set()
    for e in root.iter():
        for key, value in e.attrib.items():
            if key.endswith('}Ignorable') or key == 'Requires':
                needed.update(value.split())
    for prefix in needed:
        if prefix in EXTRA_NAMESPACES and ('xmlns:'+prefix+'=').encode() not in data:
            pos = data.index(b'>', data.index(b'?>')+2 if b'?>' in data else 0)
            declaration = (' xmlns:'+prefix+'="'+EXTRA_NAMESPACES[prefix]+'"').encode()
            data = data[:pos] + declaration + data[pos:]
    # LibreOffice's OPC loader requires these package roots in the default
    # namespace even though a prefixed XML spelling is namespace-equivalent.
    if root.tag == q('rel:Relationships'):
        data = data.replace(b'xmlns:rel=', b'xmlns=').replace(b'rel:', b'')
    elif root.tag == q('ct:Types'):
        data = data.replace(b'xmlns:ct=', b'xmlns=').replace(b'ct:', b'')
    return data


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def relpath(part):
    return pp.join(pp.dirname(part), '_rels', pp.basename(part) + '.rels')


def resolve(part, target):
    path = pp.normpath(pp.join(pp.dirname(part), target)) if not target.startswith('/') else target[1:]
    if path.startswith('../') or path.startswith('/'):
        raise ValueError('Unsafe package relationship: ' + target)
    return path


class Package:
    def __init__(self, path):
        self.path = str(Path(path).resolve())
        with zipfile.ZipFile(path) as z:
            if len(z.namelist()) != len(set(z.namelist())):
                raise ValueError('Duplicate ZIP entries')
            if sum(x.file_size for x in z.infolist()) > 512 * 1024 * 1024:
                raise ValueError('Package exceeds 512 MB expanded limit')
            self.data = {n: z.read(n) for n in z.namelist() if not n.endswith('/')}
        self.ct = ET.fromstring(self.data['[Content_Types].xml'])
        roots = self.rels('')
        main = [r for r in roots if r.get('Type', '').endswith('/officeDocument')]
        if len(main) != 1:
            raise ValueError('One officeDocument relationship required')
        self.main = resolve('', main[0]['Target'])
        self.root = self.get(self.main)
        if self.root.tag != q('p:presentation'):
            raise ValueError('Requires transitional PPTX/POTX; convert Strict/ODP using available Office tool first')
        size = self.root.find('p:sldSz', NS)
        self.size = [int(size.get('cx')) / EMU, int(size.get('cy')) / EMU]
        self.imported = {}

    def get(self, part):
        for _, (prefix, uri) in ET.iterparse(io.BytesIO(self.data[part]),events=('start-ns',)):
            if prefix and uri not in NS.values() and not re.fullmatch(r'ns\d+',prefix):
                EXTRA_NAMESPACES[prefix] = uri
                ET.register_namespace(prefix,uri)
        return ET.fromstring(self.data[part])

    def put(self, part, root):
        self.data[part] = xml(root)

    def rels(self, part):
        name = relpath(part) if part else '_rels/.rels'
        return [dict(r.attrib) for r in ET.fromstring(self.data[name])] if name in self.data else []

    def setrels(self, part, rows):
        root = ET.Element(q('rel:Relationships'))
        for row in rows:
            ET.SubElement(root, q('rel:Relationship'), row)
        self.put(relpath(part) if part else '_rels/.rels', root)

    def link(self, part, kind, target, external=False):
        rows = self.rels(part)
        used = {r['Id'] for r in rows}
        n = 1
        while 'rId' + str(n) in used:
            n += 1
        rid = 'rId' + str(n)
        row = {'Id': rid, 'Type': REL + kind, 'Target': target if external else pp.relpath(target, pp.dirname(part))}
        if external:
            row['TargetMode'] = 'External'
        rows.append(row)
        self.setrels(part, rows)
        return rid

    def target(self, part, kind):
        rows = [r for r in self.rels(part) if r['Type'].endswith('/' + kind)]
        return resolve(part, rows[0]['Target']) if rows else None

    def slides(self):
        rs = {r['Id']: r for r in self.rels(self.main)}
        return [resolve(self.main, rs[x.get(q('r:id'))]['Target'])
                for x in self.root.findall('p:sldIdLst/p:sldId', NS)]

    def content_type(self, part):
        for x in self.ct:
            if x.get('PartName') == '/' + part:
                return x.get('ContentType')
        for x in self.ct:
            if x.get('Extension') == part.rsplit('.', 1)[-1]:
                return x.get('ContentType')
        return 'application/octet-stream'

    def type(self, part, mime):
        for x in self.ct:
            if x.get('PartName') == '/' + part:
                x.set('ContentType', mime)
                return
        sub(self.ct, 'ct:Override', PartName='/' + part, ContentType=mime)

    def unique(self, directory, extension):
        n = 1
        while f'{directory}/adapt{n}.{extension}' in self.data:
            n += 1
        return f'{directory}/adapt{n}.{extension}'

    def import_part(self, src, part):
        key = (src.path, part)
        if key in self.imported:
            return self.imported[key]
        dest = self.unique(pp.dirname(part), part.rsplit('.', 1)[-1])
        self.imported[key] = dest  # before recursion: charts/notes may contain cycles
        self.data[dest] = src.data[part]
        self.type(dest, src.content_type(part))
        rows = []
        for r in src.rels(part):
            row = dict(r)
            if r.get('TargetMode') != 'External':
                target = self.import_part(src, resolve(part, r['Target']))
                row['Target'] = pp.relpath(target, pp.dirname(dest))
            rows.append(row)
        if rows:
            self.setrels(dest, rows)
        return dest

    def save(self, path):
        # Strip stale template previews; do not leave a misleading thumbnail.
        for part in list(self.data):
            if part.endswith('.rels'):
                root = self.get(part)
                for r in list(root):
                    if r.get('Type', '').endswith('/thumbnail'):
                        root.remove(r)
                self.put(part, root)
        self.put(self.main, self.root)
        self.type(self.main, 'application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml')
        self.put('[Content_Types].xml', self.ct)
        # Remove unreachable old sample slides, keeping all connected master/layout parts.
        keep = {'[Content_Types].xml', '_rels/.rels'}
        stack = [resolve('', r['Target']) for r in self.rels('') if r.get('TargetMode') != 'External']
        while stack:
            part = stack.pop()
            if part in keep:
                continue
            if part not in self.data:
                raise ValueError('Missing relationship target: ' + part)
            keep.add(part)
            rp = relpath(part)
            if rp in self.data:
                keep.add(rp)
                stack.extend(resolve(part, r['Target']) for r in self.rels(part) if r.get('TargetMode') != 'External')
        for x in list(self.ct):
            if x.get('PartName') and x.get('PartName')[1:] not in keep:
                self.ct.remove(x)
        self.put('[Content_Types].xml', self.ct)
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_suffix(path.suffix + '.tmp')
        with zipfile.ZipFile(temp, 'w', zipfile.ZIP_DEFLATED) as z:
            for n in sorted(keep):
                # Stable timestamps support byte-reproducible builds.
                info = zipfile.ZipInfo(n, (2020, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, self.data[n])
        os.replace(temp, path)


def shapes(root):
    tree = root.find('p:cSld/p:spTree', NS)
    return list(tree) if tree is not None else []


def ph(shape):
    p = shape.find('.//p:ph', NS)
    return None if p is None else {'idx': p.get('idx', '0'), 'type': p.get('type', 'obj')}


def txt(shape):
    return '\n'.join(''.join(t.text or '' for t in p.findall('.//a:t', NS)) for p in shape.findall('.//a:p', NS))


def sid(shape):
    n = shape.find('.//p:cNvPr', NS)
    return n.get('id') if n is not None else None


def box(shape):
    x = shape.find('p:spPr/a:xfrm', NS)
    if x is None:
        x = shape.find('p:xfrm', NS)
    if x is None:
        x = shape.find('p:grpSpPr/a:xfrm', NS)
    if x is None:
        return None
    off, ext = x.find('a:off', NS), x.find('a:ext', NS)
    if off is None or ext is None:
        return None
    return [int(off.get('x')) / EMU, int(off.get('y')) / EMU,
            int(ext.get('cx')) / EMU, int(ext.get('cy')) / EMU]


def chain(pkg, part, shape):
    result = [shape]
    p = ph(shape)
    if p is None:
        return result
    if pkg.get(part).tag == q('p:sld'):
        layout = pkg.target(part, 'slideLayout')
        if layout:
            candidates = [x for x in shapes(pkg.get(layout)) if ph(x) and ph(x)['idx'] == p['idx']]
            result.extend(candidates[:1])
            if candidates:
                p = ph(candidates[0])
            part = layout
    master = pkg.target(part, 'slideMaster')
    if master:
        typ = p['type']
        if typ in ('ctrTitle', 'vertTitle'):
            typ = 'title'
        elif typ in ('obj', 'subTitle', 'pic', 'chart', 'tbl', 'dgm', 'media', 'clipArt', 'vertBody', 'vertObj'):
            typ = 'body'
        candidates = [x for x in shapes(pkg.get(master)) if ph(x) and ph(x)['type'] == typ]
        result.extend(candidates[:1])
    return result


def inherited_box(pkg, part, shape):
    return next((box(x) for x in chain(pkg, part, shape) if box(x) is not None), None)


def style(pkg, part, shape):
    size, latin, east, color = None, None, None, None
    first = shape.find('p:txBody/a:p', NS)
    pp0 = first.find('a:pPr', NS) if first is not None else None
    level = int(pp0.get('lvl', '0')) if pp0 is not None else 0
    candidates = []
    for s in chain(pkg, part, shape):
        for p in s.findall('p:txBody/a:p', NS):
            pp0 = p.find('a:pPr', NS)
            if (int(pp0.get('lvl','0')) if pp0 is not None else 0) == level:
                candidates.extend(p.findall('a:r/a:rPr',NS)+p.findall('a:pPr/a:defRPr',NS)+p.findall('a:endParaRPr',NS))
                break
        candidates.extend(s.findall(f'p:txBody/a:lstStyle/a:lvl{level+1}pPr/a:defRPr',NS))
        candidates.extend(s.findall('p:txBody/a:lstStyle/a:defPPr/a:defRPr',NS))
    parent = pkg.target(part,'slideLayout') if pkg.get(part).tag == q('p:sld') else part
    master = pkg.target(parent,'slideMaster') if parent else None
    placeholder = ph(shape)
    typ = placeholder['type'] if placeholder else None
    branch = 'titleStyle' if typ in ('title','ctrTitle','vertTitle') else 'bodyStyle' if typ in ('body','obj','pic','chart','tbl','dgm','media','clipArt','vertBody','vertObj') else 'otherStyle'
    if master:
        candidates.extend(pkg.get(master).findall(f'p:txStyles/p:{branch}/a:lvl{level+1}pPr/a:defRPr',NS))
    candidates.extend(pkg.root.findall(f'p:defaultTextStyle/a:lvl{level+1}pPr/a:defRPr',NS))
    for e in candidates:
        if size is None and e.get('sz'):
            size = int(e.get('sz')) / 100
        for tag, current in [('a:latin', latin), ('a:ea', east)]:
            f = e.find(tag, NS)
            if f is not None and current is None:
                if tag == 'a:latin':
                    latin = f.get('typeface')
                else:
                    east = f.get('typeface')
        c = e.find('a:solidFill/*', NS)
        if color is None and c is not None:
            color = {'kind': c.tag.split('}')[-1], 'value': c.get('val')}
    return {'size_pt': size, 'latin': latin, 'east_asian': east, 'color': color}


def shape_info(pkg, part, shape):
    n = shape.find('.//p:cNvPr', NS)
    return {'id': sid(shape), 'name': n.get('name') if n is not None else None,
            'type': shape.tag.split('}')[-1], 'placeholder': ph(shape),
            'rect_pt': inherited_box(pkg, part, shape), 'text': txt(shape),
            'style': style(pkg, part, shape)}


def inventory(pkg):
    layouts = []
    for part in sorted(pkg.data):
        if part.endswith('.xml') and '/slideLayouts/' in part and '/_rels/' not in part:
            root = pkg.get(part)
            if root.tag != q('p:sldLayout'):
                continue
            cs = root.find('p:cSld', NS)
            layouts.append({'part': part, 'name': cs.get('name', '') if cs is not None else '',
                            'type': root.get('type'), 'master': pkg.target(part, 'slideMaster'),
                            'shapes': [shape_info(pkg, part, s) for s in shapes(root) if sid(s)]})
    return {'file': pkg.path, 'sha256': sha(Path(pkg.path).read_bytes()), 'size_pt': pkg.size,
            'layouts': layouts, 'slides': [
                {'number': i, 'part': part, 'layout': pkg.target(part, 'slideLayout'),
                 'shapes': [shape_info(pkg, part, s) for s in shapes(pkg.get(part)) if sid(s)],
                 'notes': txt(pkg.get(pkg.target(part, 'notesSlide'))) if pkg.target(part, 'notesSlide') else ''}
                for i, part in enumerate(pkg.slides(), 1)],
            'theme_fonts': sorted(set(re.findall(r'typeface="([^"]*)"', '\n'.join(
                v.decode('utf-8', errors='replace') for k, v in pkg.data.items() if '/theme/' in k and k.endswith('.xml')))) - {''})}


def template_summary(pkg):
    """Compact inspection without sample paragraphs; colors remain actual theme values."""
    info = inventory(pkg)
    layouts = []
    themes = {}
    for layout in info['layouts']:
        master = layout['master']
        theme = pkg.target(master, 'theme') if master else None
        cmap = pkg.get(master).find('p:clrMap', NS) if master else None
        layouts.append({**{k:layout[k] for k in ('part','name','type','master')},
                        'theme':theme, 'master_color_map':dict(cmap.attrib) if cmap is not None else {},
                        'placeholders':[{k:s[k] for k in ('id','name','placeholder','rect_pt','style')} for s in layout['shapes'] if s['placeholder']]})
        if theme and theme not in themes:
            colors = pkg.get(theme).find('a:themeElements/a:clrScheme', NS)
            themes[theme] = {c.tag.split('}')[-1]:dict(list(c)[0].attrib) for c in colors if len(c)} if colors is not None else {}
    return {'file':info['file'],'sha256':info['sha256'],'size_pt':info['size_pt'],
            'layouts':layouts,'theme_colors':themes,'theme_fonts':info['theme_fonts'],
            'slides':[{'number':s['number'],'layout':s['layout'],'shape_count':len(s['shapes'])} for s in info['slides']],
            'limits':'Primary paragraph style only; color transforms, overrides, mixed runs, fonts and backgrounds need actual render review. Use full inspect for existing slide content.'}


def pick_layout(pkg, identifier):
    ls = inventory(pkg)['layouts']
    hits = [x for x in ls if x['part'] == identifier or x['name'] == identifier]
    if len(hits) != 1:
        raise ValueError('Layout must resolve uniquely; inspect and use exact part: ' + str(identifier))
    return hits[0]['part']


def find_shape(root, selector):
    candidates = []
    for s in shapes(root):
        n = s.find('.//p:cNvPr', NS)
        if not sid(s):
            continue
        if 'ph' in selector and ph(s) and ph(s)['idx'] == str(selector['ph']):
            candidates.append(s)
        elif 'id' in selector and sid(s) == str(selector['id']):
            candidates.append(s)
        elif 'name' in selector and n.get('name') == selector['name']:
            candidates.append(s)
    if len(candidates) != 1:
        raise ValueError('Shape selector must resolve uniquely: ' + str(selector))
    return candidates[0]


def new_id(root):
    return max([int(x.get('id')) for x in root.findall('.//p:cNvPr', NS)] + [1]) + 1


def setbox(shape, rect):
    if len(rect) != 4 or rect[2] <= 0 or rect[3] <= 0 or not all(math.isfinite(float(v)) for v in rect):
        raise ValueError('Invalid rect_pt')
    if shape.tag == q('p:graphicFrame'):
        x = shape.find('p:xfrm', NS)
        if x is None:
            x = sub(shape, 'p:xfrm')
    else:
        tag = 'p:grpSpPr' if shape.tag == q('p:grpSp') else 'p:spPr'
        sp = shape.find(tag, NS)
        if sp is None:
            sp = sub(shape, tag)
        x = sp.find('a:xfrm', NS)
        if x is None:
            x = ET.Element(q('a:xfrm'))
            sp.insert(0, x)
    for tag in ('a:off', 'a:ext'):
        e = x.find(tag, NS)
        if e is not None:
            x.remove(e)
    x.insert(0, ET.Element(q('a:off'), {'x': str(round(rect[0] * EMU)), 'y': str(round(rect[1] * EMU))}))
    x.insert(1, ET.Element(q('a:ext'), {'cx': str(round(rect[2] * EMU)), 'cy': str(round(rect[3] * EMU))}))
    # Native tables use their column/row extents, not just graphicFrame ext.
    # Moving/resizing a frame alone leaves the old table protruding from it.
    tbl = shape.find('.//a:tbl', NS)
    if tbl is not None:
        cols = tbl.findall('a:tblGrid/a:gridCol', NS)
        rows = tbl.findall('a:tr', NS)
        for elements, attr, length in [(cols,'w',rect[2]),(rows,'h',rect[3])]:
            total = sum(int(e.get(attr,0)) for e in elements)
            if total > 0:
                for e in elements:
                    e.set(attr, str(round(int(e.get(attr))*length*EMU/total)))


def text_body(shape, paragraphs, font_size=None, insets_pt=None):
    body = shape.find('p:txBody', NS)
    if body is None:
        raise ValueError('Selected object is not an editable text shape')
    firstp = body.find('a:p', NS)
    ppr = firstp.find('a:pPr', NS) if firstp is not None else None
    rpr = firstp.find('a:r/a:rPr', NS) if firstp is not None else None
    for old in list(body):
        if old.tag == q('a:p'):
            body.remove(old)
    bp = body.find('a:bodyPr', NS)
    if bp is None:
        bp = ET.Element(q('a:bodyPr'))
        body.insert(0, bp)
    if insets_pt is not None:
        if len(insets_pt) != 4 or not all(math.isfinite(float(v)) and float(v) >= 0 for v in insets_pt):
            raise ValueError('insets_pt needs four finite nonnegative values: left, top, right, bottom')
        for key, value in zip(('lIns','tIns','rIns','bIns'), insets_pt):
            bp.set(key, str(round(float(value)*EMU)))
    for child in list(bp):
        if child.tag in {q('a:normAutofit'), q('a:spAutoFit'), q('a:noAutofit')}:
            bp.remove(child)
    sub(bp, 'a:noAutofit')
    if isinstance(paragraphs, str):
        paragraphs = paragraphs.split('\n')
    for line in paragraphs:
        p = sub(body, 'a:p')
        if ppr is not None:
            p.append(copy.deepcopy(ppr))
        runs = line.get('runs', []) if isinstance(line, dict) else [{'text': str(line)}]
        for data in runs:
            r = sub(p, 'a:r')
            rp = copy.deepcopy(rpr) if rpr is not None else ET.Element(q('a:rPr'))
            if font_size is not None:
                rp.set('sz', str(round(font_size * 100)))
            for key, attr in [('bold', 'b'), ('italic', 'i')]:
                if key in data:
                    rp.set(attr, '1' if data[key] else '0')
            if 'baseline' in data:
                rp.set('baseline', str(data['baseline']))
            r.append(rp)
            sub(r, 'a:t').text = str(data['text'])
    if not list(body.findall('a:p', NS)):
        sub(body, 'a:p')


def textbox(root, name, rect, paragraphs, font_size=20, color='tx1'):
    tree = root.find('p:cSld/p:spTree', NS)
    s = sub(tree, 'p:sp')
    nv = sub(s, 'p:nvSpPr')
    sub(nv, 'p:cNvPr', id=new_id(root), name=name)
    sub(nv, 'p:cNvSpPr', txBox=1)
    sub(nv, 'p:nvPr')
    sp = sub(s, 'p:spPr')
    geom = sub(sp, 'a:prstGeom', prst='rect')
    sub(geom, 'a:avLst')
    sub(sp, 'a:noFill')
    setbox(s, rect)
    tb = sub(s, 'p:txBody')
    sub(tb, 'a:bodyPr', wrap='square')
    sub(tb, 'a:lstStyle')
    p = sub(tb, 'a:p')
    r = sub(p, 'a:r')
    rp = sub(r, 'a:rPr', sz=round(font_size * 100))
    sub(sub(rp, 'a:solidFill'), 'a:schemeClr', val=color)
    sub(rp, 'a:latin', typeface='+mn-lt')
    sub(rp, 'a:ea', typeface='+mn-ea')
    sub(r, 'a:t').text = ''
    text_body(s, paragraphs, font_size)
    return s


def image_size(data):
    if data.startswith(b'\x89PNG\r\n\x1a\n'):
        return struct.unpack('>II', data[16:24]), 'png', 'image/png'
    if data.startswith(b'\xff\xd8'):
        i = 2
        while i < len(data):
            if data[i] != 255:
                i += 1
                continue
            marker = data[i+1]
            i += 2
            if marker in (216, 217):
                continue
            n = int.from_bytes(data[i:i+2], 'big')
            if marker in (192, 193, 194, 195, 197, 198, 199, 201, 202, 203, 205, 206, 207):
                h, w = struct.unpack('>HH', data[i+3:i+7])
                return (w, h), 'jpg', 'image/jpeg'
            i += n
    raise ValueError('New images must be actual PNG/JPEG. Render SVG/PDF with available tool and retain its source.')


def contain(rect, ratio):
    x, y, w, h = rect
    nw, nh = (h * ratio, h) if ratio < w / h else (w, w / ratio)
    return [x + (w - nw)/2, y + (h - nh)/2, nw, nh]


def picture(pkg, part, root, op, target):
    data = Path(op['path']).read_bytes()
    (w, h), ext, mime = image_size(data)
    rect = op.get('rect_pt') or inherited_box(pkg, part, target)
    if rect is None:
        raise ValueError('Image requires rect_pt or a positioned placeholder')
    rect = contain(rect, w/h)
    media = pkg.unique('ppt/media', ext)
    pkg.data[media] = data
    pkg.type(media, mime)
    rid = pkg.link(part, 'image', media)
    s = ET.Element(q('p:pic'))
    nv = sub(s, 'p:nvPicPr')
    sub(nv, 'p:cNvPr', id=sid(target) if target is not None else new_id(root), name=op.get('name', 'Source figure'), descr=op.get('alt', ''))
    sub(sub(nv, 'p:cNvPicPr'), 'a:picLocks', noChangeAspect=1)
    np = sub(nv, 'p:nvPr')
    if target is not None and ph(target):
        np.append(copy.deepcopy(target.find('.//p:ph', NS)))
    fill = sub(s, 'p:blipFill')
    b = sub(fill, 'a:blip')
    b.set(q('r:embed'), rid)
    sub(sub(fill, 'a:stretch'), 'a:fillRect')
    sp = sub(s, 'p:spPr')
    sub(sub(sp, 'a:prstGeom', prst='rect'), 'a:avLst')
    setbox(s, rect)
    replace_shape(root, target, s)
    return s


def replace_shape(root, old, new):
    tree = root.find('p:cSld/p:spTree', NS)
    index = list(tree).index(old) if old is not None else len(tree)
    if old is not None:
        tree.remove(old)
    tree.insert(index, new)


def table(pkg, part, root, op, target):
    rows = op['rows']
    if not rows or not rows[0] or any(len(r) != len(rows[0]) for r in rows):
        raise ValueError('Table rows must form a nonempty rectangle')
    rect = op.get('rect_pt') or inherited_box(pkg, part, target)
    if not rect:
        raise ValueError('Table requires position')
    s = ET.Element(q('p:graphicFrame'))
    nv = sub(s, 'p:nvGraphicFramePr')
    sub(nv, 'p:cNvPr', id=sid(target) if target is not None else new_id(root), name=op.get('name', 'Editable data table'))
    sub(nv, 'p:cNvGraphicFramePr')
    np = sub(nv, 'p:nvPr')
    if target is not None and ph(target):
        np.append(copy.deepcopy(target.find('.//p:ph', NS)))
    setbox(s, rect)
    g = sub(sub(s, 'a:graphic'), 'a:graphicData', uri=NS['a'].rsplit('/', 1)[0] + '/table')
    tbl = sub(g, 'a:tbl')
    sub(tbl, 'a:tblPr', firstRow=1, bandRow=1)
    grid = sub(tbl, 'a:tblGrid')
    weights = op.get('column_weights', [1] * len(rows[0]))
    if len(weights) != len(rows[0]) or min(weights) <= 0:
        raise ValueError('Invalid column_weights')
    for weight in weights:
        sub(grid, 'a:gridCol', w=round(rect[2]*EMU*weight/sum(weights)))
    for n, row in enumerate(rows):
        tr = sub(tbl, 'a:tr', h=round(rect[3]*EMU/len(rows)))
        for value in row:
            tc = sub(tr, 'a:tc')
            tb = sub(tc, 'a:txBody')
            sub(tb, 'a:bodyPr', wrap='square')
            sub(tb, 'a:lstStyle')
            p = sub(tb, 'a:p')
            sub(p, 'a:pPr', algn='l')
            r = sub(p, 'a:r')
            rp = sub(r, 'a:rPr', sz=round(op.get('font_size', 18)*100), b=1 if n == 0 else 0)
            sub(sub(rp, 'a:solidFill'), 'a:schemeClr', val='bg1' if n == 0 else 'tx1')
            sub(rp, 'a:latin', typeface='+mn-lt')
            sub(rp, 'a:ea', typeface='+mn-ea')
            sub(r, 'a:t').text = str(value)
            pr = sub(tc, 'a:tcPr', marL=91440, marR=91440, marT=63500, marB=63500, anchor='ctr')
            sub(sub(pr, 'a:solidFill'), 'a:schemeClr', val='accent1' if n == 0 else 'bg1')
    replace_shape(root, target, s)
    return s


def empty_slide():
    root = ET.Element(q('p:sld'), {'showMasterSp': '1'})
    tree = sub(sub(root, 'p:cSld'), 'p:spTree')
    nv = sub(tree, 'p:nvGrpSpPr')
    sub(nv, 'p:cNvPr', id=1, name='')
    sub(nv, 'p:cNvGrpSpPr')
    sub(nv, 'p:nvPr')
    sub(tree, 'p:grpSpPr')
    sub(sub(root, 'p:clrMapOvr'), 'a:masterClrMapping')
    return root


def from_layout(pkg, layout):
    root = empty_slide()
    tree = root.find('p:cSld/p:spTree', NS)
    for s in shapes(pkg.get(layout)):
        if ph(s) is None:
            continue  # non-placeholder decorations are inherited from layout/master
        clone = copy.deepcopy(s)
        # Keep placeholder semantics; let its position/style come from the real layout.
        for old in list(clone):
            if old.tag == q('p:spPr'):
                clone.remove(old)
        clone.insert(1, ET.Element(q('p:spPr')))
        tb = clone.find('p:txBody', NS)
        if tb is not None and ph(s)['type'] not in ('dt', 'ftr', 'sldNum'):
            tb.clear()
            sub(tb, 'a:bodyPr')
            sub(tb, 'a:lstStyle')
            sub(tb, 'a:p')
        clone.find('.//p:cNvPr', NS).set('id', str(new_id(root)))
        tree.append(clone)
    return root


def notes(pkg, part, root, text, append=True):
    note = pkg.target(part, 'notesSlide')
    old = txt(pkg.get(note)) if note else ''
    if note:
        nr = pkg.get(note)
        candidates = [s for s in shapes(nr) if ph(s) and ph(s)['type'] == 'body']
        if candidates:
            s = candidates[0]
            existing = txt(s)
            text_body(s, (existing + '\n\n' if append and existing else '') + text)
            pkg.put(note, nr)
            return
    note = pkg.unique('ppt/notesSlides', 'xml')
    nr = empty_slide()
    nr.tag = q('p:notes')
    nr.attrib.clear()
    s = textbox(nr, 'Notes body', [36, 300, 648, 300], (old + '\n\n' if append and old else '') + text, 14)
    sub(s.find('p:nvSpPr/p:nvPr', NS), 'p:ph', type='body', idx=1)
    pkg.put(note, nr)
    pkg.type(note, NOTE_CT)
    pkg.link(note, 'slide', part)
    master = pkg.target(pkg.main, 'notesMaster')
    if master:
        pkg.link(note, 'notesMaster', master)
    pkg.link(part, 'notesSlide', note)


def adapt_native_style(pkg, part, root, config):
    """Explicit, logged visual adjustments; never alter scientific data or images."""
    mapping = config.get('scheme_color_map', {})
    scale = config.get('content_font_scale')
    if not mapping and scale is None:
        return
    if not config.get('adaptation_reason'):
        raise ValueError('Color/font adaptation requires adaptation_reason')
    allowed = {'dk1','dk2','lt1','lt2','bg1','bg2','tx1','tx2','hlink','folHlink'} | {'accent'+str(i) for i in range(1,7)}
    if any(k not in allowed or v not in allowed for k,v in mapping.items()):
        raise ValueError('scheme_color_map must use actual theme tokens')
    if scale is not None:
        scale = float(scale)
        if not .5 <= scale <= 2 or not config.get('min_content_font_pt'):
            raise ValueError('Explicit font scale needs 0.5..2 and min_content_font_pt')
    floor = float(config.get('min_content_font_pt',14))
    if not math.isfinite(floor) or not 10 <= floor <= 72:
        raise ValueError('min_content_font_pt must be finite and within 10..72; actual readability still requires review')
    def change(element):
        for e in element.iter():
            if e.tag == q('a:schemeClr') and e.get('val') in mapping:
                e.set('val',mapping[e.get('val')])
            if scale is not None and e.tag in (q('a:rPr'),q('a:defRPr'),q('a:endParaRPr')) and e.get('sz'):
                old = int(e.get('sz'))/100
                e.set('sz',str(round(max(min(old,floor),old*scale)*100)))
    for shape in shapes(root):
        if not sid(shape) or ph(shape):
            continue  # target title/body placeholders retain template typography
        change(shape)
        for chart_ref in shape.findall('.//{http://schemas.openxmlformats.org/drawingml/2006/chart}chart'):
            rid=chart_ref.get(q('r:id'))
            rr=next((r for r in pkg.rels(part) if r['Id']==rid),None)
            if rr is None: continue
            old=resolve(part,rr['Target'])
            # Copy chart XML before restyling so other slides remain unchanged.
            new=pkg.unique('ppt/charts','xml'); chart=pkg.get(old);change(chart)
            pkg.put(new,chart);pkg.type(new,pkg.content_type(old))
            rows=[]
            for r in pkg.rels(old):
                row=dict(r)
                if row.get('TargetMode')!='External':
                    row['Target']=pp.relpath(resolve(old,row['Target']),pp.dirname(new))
                rows.append(row)
            pkg.setrels(new,rows)
            chart_ref.set(q('r:id'),pkg.link(part,'chart',new))
            if not any(e.get(q('r:id'))==rid for e in root.iter()):
                pkg.setrels(part,[r for r in pkg.rels(part) if r['Id']!=rid])


def migrate(pkg, src, source_part, dest, layout, config, changes):
    root = src.get(source_part)
    # Repeatedly cloning the same reference page must not share a notes part.
    # Media/workbooks may be shared; speaker notes belong to each output slide.
    for key in list(pkg.imported):
        if key[0] == src.path and ('/notesSlides/' in key[1] or key[1] == source_part):
            del pkg.imported[key]
    pkg.imported[(src.path, source_part)] = dest
    rows = []
    for row in src.rels(source_part):
        if row['Type'].endswith('/slideLayout'):
            continue
        r = dict(row)
        if r.get('TargetMode') != 'External':
            p = pkg.import_part(src, resolve(source_part, r['Target']))
            r['Target'] = pp.relpath(p, pp.dirname(dest))
        rows.append(r)
    pkg.setrels(dest, rows)
    pkg.link(dest, 'slideLayout', layout)
    target_ph = {ph(s)['idx']: s for s in shapes(pkg.get(layout)) if ph(s)}
    mapping = {str(k): str(v) for k, v in config.get('placeholder_map', {}).items()}
    if src.path != pkg.path or pkg.target(source_part, 'slideLayout') != layout:
        if config.get('preserve_source_background', False) is False:
            cs = root.find('p:cSld', NS)
            bg = cs.find('p:bg', NS)
            if bg is not None:
                cs.remove(bg)
        cm = root.find('p:clrMapOvr', NS)
        if cm is not None:
            cm.clear()
            sub(cm, 'a:masterClrMapping')
        root.set('showMasterSp', '1')
        sx = min(pkg.size[0] / src.size[0], pkg.size[1] / src.size[1])
        dx, dy = (pkg.size[0]-src.size[0]*sx)/2, (pkg.size[1]-src.size[1]*sx)/2
        content_transform = None
        if config.get('content_rect_pt'):
            if not config.get('adaptation_reason'):
                raise ValueError('Content reflow requires adaptation_reason')
            rect = config['content_rect_pt']
            if len(rect) != 4 or not all(math.isfinite(float(v)) for v in rect) or min(rect[2:]) <= 0:
                raise ValueError('Invalid content_rect_pt')
            if rect[0] < 0 or rect[1] < 0 or rect[0]+rect[2] > pkg.size[0] or rect[1]+rect[3] > pkg.size[1]:
                raise ValueError('content_rect_pt must stay inside the target canvas')
            boxes=[inherited_box(src,source_part,s) for s in shapes(root) if sid(s) and ph(s) is None]
            boxes=[b for b in boxes if b and b[2]>0 and b[3]>0]
            if boxes:
                x0=min(b[0] for b in boxes);y0=min(b[1] for b in boxes)
                x1=max(b[0]+b[2] for b in boxes);y1=max(b[1]+b[3] for b in boxes)
                x,y,w,h=config['content_rect_pt']
                if w<=0 or h<=0:raise ValueError('Invalid content_rect_pt')
                factor=min(w/(x1-x0),h/(y1-y0))
                content_transform=(factor,x+(w-(x1-x0)*factor)/2-x0*factor,y+(h-(y1-y0)*factor)/2-y0*factor)
        for s in shapes(root):
            p = ph(s)
            b = inherited_box(src, source_part, s)
            factor,ox,oy=content_transform if content_transform and p is None else (sx,dx,dy)
            if b:
                setbox(s, [ox+b[0]*factor, oy+b[1]*factor, b[2]*factor, b[3]*factor])
            nv=s.find('.//p:cNvPr',NS)
            desc=nv.get('descr','') if nv is not None else ''
            if desc.startswith('Scientific fixed route: '):
                meta=json.loads(desc.split(': ',1)[1])
                meta['route_pt']=[[ox+x*factor,oy+y*factor] for x,y in meta['route_pt']]
                nv.set('descr','Scientific fixed route: '+json.dumps(meta))
            if p:
                target_idx = mapping.get(p['idx'])
                if target_idx is None:
                    hits = [i for i, v in target_ph.items() if ph(v)['type'] == p['type']]
                    if len(hits) == 1:
                        target_idx = hits[0]
                if target_idx is None or target_idx not in target_ph:
                    raise ValueError(f'Unmapped source placeholder {p}; supply placeholder_map or adapt content explicitly')
                target = target_ph[target_idx]
                sp = s.find('.//p:ph', NS)
                sp.attrib.clear()
                sp.attrib.update(target.find('.//p:ph', NS).attrib)
                if s.tag == q('p:sp'):
                    props = s.find('p:spPr', NS)
                    if props is not None:
                        props.clear()
                    if config.get('reset_placeholder_style', True):
                        for prop in s.findall('.//a:rPr', NS) + s.findall('.//a:defRPr', NS) + s.findall('.//a:endParaRPr', NS):
                            prop.attrib.pop('sz', None)
                            for e in list(prop):
                                if e.tag in {q('a:latin'), q('a:ea'), q('a:cs'), q('a:solidFill')}:
                                    prop.remove(e)
                elif b:
                    tb = inherited_box(pkg, layout, target)
                    if tb:
                        setbox(s, contain(tb, b[2]/b[3]))
                changes.append({'source_shape': sid(s), 'source_placeholder': p, 'target_placeholder': ph(s), 'action': 'map_to_target_layout'})
        adapt_native_style(pkg,dest,root,config)
        if content_transform or config.get('scheme_color_map') or config.get('content_font_scale'):
            changes.append({'action':'explicit_content_adaptation','reason':config.get('adaptation_reason'),
                            'content_transform':content_transform,'font_scale':config.get('content_font_scale'),
                            'font_floor_pt':config.get('min_content_font_pt'),'scheme_color_map':config.get('scheme_color_map',{})})
    return root


def build(template, plan_path, out):
    plan = read_json(plan_path)
    pkg = Package(template)
    original = Package(template)
    source_map = {s['id']: s for s in plan.get('sources', [])}
    if len(source_map) != len(plan.get('sources', [])):
        raise ValueError('Duplicate source id')
    for s in source_map.values():
        if not Path(s['file']).is_file():
            raise FileNotFoundError('Missing evidence file: ' + s['file'])
        s['sha256'] = sha(Path(s['file']).read_bytes())
        if not any(s.get(k) for k in ('page', 'section', 'figure', 'table', 'lines', 'slide', 'locator')):
            raise ValueError('Evidence locator required: ' + s['id'])
    if not plan.get('slides'):
        raise ValueError('A nonempty slide plan is required')
    if plan.get('slide_count') is not None and len(plan['slides']) != plan['slide_count']:
        raise ValueError('Plan violates fixed slide count')
    evidence, log, parts = [], [], []
    for number, spec in enumerate(plan['slides'], 1):
        for claim in spec.get('claims', []):
            if not claim.get('source_ids') or any(s not in source_map for s in claim['source_ids']):
                raise ValueError(f'Slide {number}: unresolved claim source')
        if spec.get('kind', 'content') != 'navigation' and not spec.get('claims'):
            raise ValueError(f'Slide {number}: factual slide requires claims and sources')
        layout = pick_layout(pkg, spec['layout'])
        part = pkg.unique('ppt/slides', 'xml')
        pkg.data[part] = b''  # reserve before recursive imports
        changes = []
        if 'from_slide' in spec:
            src = original if not spec.get('from_deck') else Package(spec['from_deck'])
            idx = int(spec['from_slide'])
            if not 1 <= idx <= len(src.slides()):
                raise ValueError('from_slide is a 1-based presentation-order number')
            root = migrate(pkg, src, src.slides()[idx-1], part, layout, spec, changes)
        else:
            root = from_layout(pkg, layout)
            pkg.link(part, 'slideLayout', layout)
        pkg.put(part, root)
        for op in spec.get('operations', []):
            kind = op['op']
            if kind in ('chart','diagram') and (not op.get('source_ids') or any(i not in source_map for i in op['source_ids'])):
                raise ValueError('Native scientific objects require actual source_ids')
            target = find_shape(root, op['target']) if 'target' in op else None
            if kind == 'text':
                text_body(target, op['paragraphs'], op.get('font_size'), op.get('insets_pt'))
            elif kind == 'textbox':
                if not op.get('reason'):
                    raise ValueError('A fallback textbox requires a recorded reason')
                textbox(root, op.get('name', 'Explicit fallback'), op['rect_pt'], op['paragraphs'], op.get('font_size', 20), op.get('color', 'tx1'))
            elif kind == 'image':
                picture(pkg, part, root, op, target)
            elif kind == 'table':
                table(pkg, part, root, op, target)
            elif kind == 'chart':
                from scientific_objects import chart
                chart(pkg, part, root, op, target)
            elif kind == 'diagram':
                from scientific_objects import diagram
                diagram(root, op)
            elif kind == 'move':
                rect = op['rect_pt']
                old = inherited_box(pkg, part, target)
                if target.tag in {q('p:pic'), q('p:grpSp')} and old:
                    rect = contain(rect, old[2]/old[3])
                setbox(target, rect)
            elif kind == 'delete':
                if not op.get('reason'):
                    raise ValueError('Delete requires reason')
                root.find('p:cSld/p:spTree', NS).remove(target)
            else:
                raise ValueError('Unknown operation: ' + kind)
            changes.append(op)
        for s in shapes(root):
            if ph(s) and ph(s)['type'] == 'sldNum':
                for t in s.findall('.//a:t', NS):
                    t.text = str(number)
        pkg.put(part, root)
        pkg.type(part, SLIDE_CT)
        ids = list(dict.fromkeys([s for c in spec.get('claims', []) for s in c['source_ids']] + [s for op in spec.get('operations', []) for s in op.get('source_ids',[])]))
        source_text = '\n'.join(f"[{i}] {source_map[i]['file']} | " + json.dumps({k:v for k,v in source_map[i].items() if k not in ('file','id','sha256')}, ensure_ascii=False) for i in ids)
        note = 'Notes\n' + spec.get('notes', '') + '\n\nSources\n' + source_text
        notes(pkg, part, root, note, append=spec.get('append_notes', True))
        parts.append(part)
        evidence.append({'slide': number, 'part': part, 'purpose': spec.get('purpose'), 'claim': spec.get('claims', []),
                         'layout': layout, 'master': pkg.target(layout, 'slideMaster'), 'source_ids': ids,
                         'uncertainty': spec.get('uncertainty', []), 'notes': spec.get('notes', ''),
                         'source_slide': {'file': spec.get('from_deck', str(template)), 'slide': spec.get('from_slide')} if 'from_slide' in spec else None})
        log.append({'slide': number, 'changes': changes})
    rels = [r for r in pkg.rels(pkg.main) if not r['Type'].endswith('/slide')]
    pkg.setrels(pkg.main, rels)
    sl = pkg.root.find('p:sldIdLst', NS)
    if sl is None:
        sl = ET.Element(q('p:sldIdLst'))
        size = pkg.root.find('p:sldSz', NS)
        pkg.root.insert(list(pkg.root).index(size), sl)
    sl.clear()
    for i, part in enumerate(parts, 256):
        rid = pkg.link(pkg.main, 'slide', part)
        e = sub(sl, 'p:sldId', id=i)
        e.set(q('r:id'), rid)
    # Custom shows and section IDs from example decks no longer describe this sequence.
    for e in list(pkg.root):
        if e.tag in {q('p:custShowLst'), q('p:extLst')}:
            pkg.root.remove(e)
    pkg.save(out)
    folder = Path(out).parent
    write_json(folder/'evidence.json', {'case_id': plan.get('case_id'), 'sources': list(source_map.values()), 'slides': evidence})
    write_json(folder/'changes.json', {'template': str(Path(template).resolve()), 'template_sha256': sha(Path(template).read_bytes()), 'plan_sha256': sha(Path(plan_path).read_bytes()), 'deck_sha256': sha(Path(out).read_bytes()), 'slides': log})
    write_json(folder/'review.pending.json', {'status': 'pending', 'slides': [{'slide': n, 'scientific': 'pending', 'visual': 'pending', 'issues': [], 'preview': None} for n in range(1,len(parts)+1)]})
    print(json.dumps({'status': 'built_not_reviewed', 'pptx': str(out), 'slides': len(parts)}, ensure_ascii=False))


def audit(deck, template=None, plan_path=None):
    pkg = Package(deck)
    info = inventory(pkg)
    issues = []
    def issue(severity, code, **detail):
        issues.append({'severity': severity, 'code': code, **detail})
    for part in pkg.data:
        if not part.endswith('.rels'):
            continue
        parent = '' if part == '_rels/.rels' else pp.join(pp.dirname(pp.dirname(part)), pp.basename(part)[:-5])
        for r in pkg.rels(parent):
            if r.get('TargetMode') == 'External':
                if not r['Type'].endswith('/hyperlink'):
                    issue('warning', 'external_dependency', part=parent, target=r['Target'])
            elif resolve(parent, r['Target']) not in pkg.data:
                issue('error', 'broken_relationship', part=parent, target=r['Target'])
    proof = []
    reference = Package(template) if template else None
    for slide in info['slides']:
        n, part = slide['number'], slide['part']
        layout = slide['layout']
        master = pkg.target(layout, 'slideMaster') if layout else None
        theme = pkg.target(master, 'theme') if master else None
        row = {'slide': n, 'layout': layout, 'master': master, 'theme': theme}
        for label, p in [('layout', layout), ('master', master), ('theme', theme)]:
            if not p or p not in pkg.data:
                issue('error', 'missing_' + label, slide=n)
            elif reference:
                row[label + '_same_bytes_as_template'] = p in reference.data and pkg.data[p] == reference.data[p]
                if not row[label + '_same_bytes_as_template']:
                    issue('error', 'template_part_changed', slide=n, part=p)
        proof.append(row)
        seen = set()
        for s in pkg.get(part).findall('.//p:cNvPr', NS):
            if s.get('id') in seen:
                issue('error', 'duplicate_shape_id', slide=n, shape=s.get('id'))
            seen.add(s.get('id'))
        layout_ph = {ph(s)['idx'] for s in shapes(pkg.get(layout)) if ph(s)} if layout else set()
        for s in slide['shapes']:
            p, b, text = s['placeholder'], s['rect_pt'], s['text']
            if p and p['idx'] not in layout_ph:
                issue('error', 'unmatched_placeholder', slide=n, shape=s['id'], placeholder=p)
            if b:
                x,y,w,h = b
                if w <= 0 or h <= 0 or x < -1 or y < -1 or x+w > pkg.size[0]+1 or y+h > pkg.size[1]+1:
                    issue('error', 'outside_slide', slide=n, shape=s['id'], rect_pt=b)
                fs = s['style']['size_pt']
                if text and fs and s['type'] == 'sp' and not (p and p['type'] in ('sldNum', 'ftr', 'dt')):
                    # Conservative triage, not a renderer or an exact glyph metric.
                    chars = lambda t: sum(1.0 if unicodedata.east_asian_width(c) in ('W','F') else .52 for c in t)
                    lines = sum(max(1, math.ceil(chars(t)*fs/max(1,w-14))) for t in text.split('\n'))
                    if lines*fs*1.2 > h-7:
                        issue('warning', 'estimated_text_overflow', slide=n, shape=s['id'], lines=lines, size_pt=fs)
            if 'Click to' in text or '单击此处' in text or 'Lorem ipsum' in text:
                issue('error', 'template_prompt_remaining', slide=n, shape=s['id'])
        if not pkg.target(part, 'notesSlide'):
            issue('warning', 'missing_notes', slide=n)
        for s in shapes(pkg.get(part)):
            tbl = s.find('.//a:tbl', NS)
            if tbl is not None:
                b = inherited_box(pkg, part, s)
                if b:
                    widths = sum(int(e.get('w')) for e in tbl.findall('a:tblGrid/a:gridCol',NS))/EMU
                    heights = sum(int(e.get('h')) for e in tbl.findall('a:tr',NS))/EMU
                    if abs(widths-b[2])>1 or abs(heights-b[3])>1:
                        issue('error','table_grid_extent_mismatch',slide=n,shape=sid(s),grid_pt=[widths,heights],frame_pt=b[2:])
            if s.tag != q('p:pic'):
                continue
            blip = s.find('.//a:blip', NS)
            if blip is None:
                continue
            rid = blip.get(q('r:embed'))
            rr = next((r for r in pkg.rels(part) if r['Id'] == rid), None)
            if not rr:
                issue('error','missing_image_relation',slide=n,shape=sid(s))
                continue
            try:
                (w,h),_,_ = image_size(pkg.data[resolve(part, rr['Target'])])
                b = inherited_box(pkg, part, s)
                crop = s.find('p:blipFill/a:srcRect', NS)
                vals = {k:float(crop.get(k,0))/100000 for k in ('l','r','t','b')} if crop is not None else dict.fromkeys(('l','r','t','b'),0)
                ratio = w*(1-vals['l']-vals['r'])/(h*(1-vals['t']-vals['b']))
                if b and abs((b[2]/b[3])/ratio-1) > .015:
                    issue('error','image_distortion',slide=n,shape=sid(s))
                if any(vals.values()):
                    issue('warning','image_crop_requires_review',slide=n,shape=sid(s),crop=vals)
            except (ValueError, ZeroDivisionError):
                issue('warning','image_ratio_unchecked',slide=n,shape=sid(s))
    if plan_path:
        plan = read_json(plan_path)
        if len(plan['slides']) != len(info['slides']):
            issue('error', 'wrong_slide_count')
        for spec, slide in zip(plan['slides'], info['slides']):
            for op in spec.get('operations', []):
                if op['op'] == 'text':
                    s = find_shape(pkg.get(slide['part']), op['target'])
                    ps = op['paragraphs']
                    if isinstance(ps, str):
                        expected = ps
                    else:
                        expected = '\n'.join(''.join(r['text'] for r in p['runs']) if isinstance(p,dict) else str(p) for p in ps)
                    if txt(s) != expected:
                        issue('error','text_roundtrip_mismatch',slide=slide['number'],shape=sid(s))
    from scientific_objects import audit_objects
    native = audit_objects(pkg)
    for e in native['errors']:
        detail=dict(e);code=detail.pop('error');issue('error',code,**detail)
    for r in native['records']:
        if 'workbook_matches_cache' in r and r['workbook_matches_cache'] is None:
            issue('warning','chart_data_unchecked',slide=r['slide'],part=r['chart'],limitation=r.get('limitation'))
    return {'status': 'structure_pass' if not any(x['severity']=='error' for x in issues) else 'failed',
            'scientific_quality': 'requires_source_review', 'visual_quality': 'requires_render_review',
            'slides': len(info['slides']), 'inheritance': proof, 'issues': issues, 'inventory': info, 'native_objects':native}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    s = p.add_subparsers(dest='command', required=True)
    i = s.add_parser('inspect'); i.add_argument('deck'); i.add_argument('--out', required=True); i.add_argument('--summary', action='store_true')
    b = s.add_parser('build'); b.add_argument('--template', required=True); b.add_argument('--plan', required=True); b.add_argument('--out', required=True)
    a = s.add_parser('audit'); a.add_argument('deck'); a.add_argument('--template'); a.add_argument('--plan'); a.add_argument('--out', required=True)
    args = p.parse_args()
    try:
        if args.command == 'inspect':
            write_json(args.out, (template_summary if args.summary else inventory)(Package(args.deck)))
        elif args.command == 'build':
            build(args.template, args.plan, args.out)
        elif args.command == 'audit':
            result = audit(args.deck, args.template, args.plan)
            write_json(args.out, result)
            print(json.dumps({k:v for k,v in result.items() if k not in ('inventory','inheritance')},ensure_ascii=False))
            return 2 if result['status']=='failed' else 0
    except Exception as e:
        print(json.dumps({'status':'failed','error_type':type(e).__name__,'message':str(e)},ensure_ascii=False),file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())

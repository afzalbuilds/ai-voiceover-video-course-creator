"""Writes a PowerPoint file with one picture per slide and the spoken text as speaker notes. A .pptx is a zip of XML files."""
from __future__ import annotations

import re
import zipfile
from html import escape

A = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'
TYPE = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/'
HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
EMPTY = '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
MAP = '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>'
COLOURS = {'dk1': '000000', 'lt1': 'FFFFFF', 'dk2': '1F2937', 'lt2': 'F3F4F6', 'accent1': '1D54C8', 'accent2': 'F2B632', 'accent3': '1B7748', 'accent4': 'B3261E', 'accent5': '525D78', 'accent6': '7A5CC0', 'hlink': '1D54C8', 'folHlink': '525D78'}
FILL = '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
THEME = (HEAD + '<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="Lesson"><a:themeElements><a:clrScheme name="Lesson">' + ''.join(f'<a:{k}><a:srgbClr val="{v}"/></a:{k}>' for k, v in COLOURS.items())
         + '</a:clrScheme><a:fontScheme name="Lesson"><a:majorFont><a:latin typeface="Arial"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont><a:minorFont><a:latin typeface="Arial"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont></a:fontScheme>'
         + f'<a:fmtScheme name="Lesson"><a:fillStyleLst>{FILL * 3}</a:fillStyleLst><a:lnStyleLst>' + f'<a:ln w="9525">{FILL}</a:ln>' * 3 + '</a:lnStyleLst><a:effectStyleLst>' + '<a:effectStyle><a:effectLst/></a:effectStyle>' * 3 + f'</a:effectStyleLst><a:bgFillStyleLst>{FILL * 3}</a:bgFillStyleLst></a:fmtScheme></a:themeElements></a:theme>')


def links(*rows): return HEAD + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + ''.join(f'<Relationship Id="rId{i}" Type="{t if "://" in t else TYPE + t}" Target="{to}"/>' for i, (t, to) in enumerate(rows, 1)) + '</Relationships>'


def write(path, title: str, slides: list, size=(1920, 1080)):
    """slides: [(png or jpg bytes, title, [paragraphs of the notes], short description)]"""
    n = len(slides); w, h = size[0] * 6350, size[1] * 6350; kind = lambda b: 'png' if b[:4] == b'\x89PNG' else 'jpeg'
    parts = {
        '_rels/.rels': links(('officeDocument', 'ppt/presentation.xml'), ('http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties', 'docProps/core.xml'), ('extended-properties', 'docProps/app.xml')),
        'docProps/core.xml': HEAD + f'<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>{escape(title)}</dc:title></cp:coreProperties>',
        'docProps/app.xml': HEAD + f'<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"><Slides>{n}</Slides><Notes>{n}</Notes></Properties>',
        'ppt/presentation.xml': HEAD + f'<p:presentation {A}><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst><p:notesMasterIdLst><p:notesMasterId r:id="rId2"/></p:notesMasterIdLst><p:sldIdLst>' + ''.join(f'<p:sldId id="{256 + i}" r:id="rId{i + 4}"/>' for i in range(n)) + f'</p:sldIdLst><p:sldSz cx="{w}" cy="{h}"/><p:notesSz cx="6858000" cy="9144000"/></p:presentation>',
        'ppt/_rels/presentation.xml.rels': links(('slideMaster', 'slideMasters/slideMaster1.xml'), ('notesMaster', 'notesMasters/notesMaster1.xml'), ('theme', 'theme/theme1.xml'), *[('slide', f'slides/slide{i + 1}.xml') for i in range(n)]),
        'ppt/theme/theme1.xml': THEME, 'ppt/theme/theme2.xml': THEME,
        'ppt/slideMasters/slideMaster1.xml': HEAD + f'<p:sldMaster {A}><p:cSld><p:bg><p:bgRef idx="1001"><a:schemeClr val="bg1"/></p:bgRef></p:bg><p:spTree>{EMPTY}</p:spTree></p:cSld>{MAP}<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst></p:sldMaster>',
        'ppt/slideMasters/_rels/slideMaster1.xml.rels': links(('slideLayout', '../slideLayouts/slideLayout1.xml'), ('theme', '../theme/theme1.xml')),
        'ppt/slideLayouts/slideLayout1.xml': HEAD + f'<p:sldLayout {A} type="blank" preserve="1"><p:cSld name="Blank"><p:spTree>{EMPTY}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>',
        'ppt/slideLayouts/_rels/slideLayout1.xml.rels': links(('slideMaster', '../slideMasters/slideMaster1.xml')),
        'ppt/notesMasters/notesMaster1.xml': HEAD + f'<p:notesMaster {A}><p:cSld><p:bg><p:bgRef idx="1001"><a:schemeClr val="bg1"/></p:bgRef></p:bg><p:spTree>{EMPTY}{shape("sldImg", 2, "Slide", 685800, 1143000, 5486400, 3086100, idx=2)}{shape("body", 3, "Notes", 685800, 4400550, 5486400, 3600450, [""], idx=3)}</p:spTree></p:cSld>{MAP}</p:notesMaster>',
        'ppt/notesMasters/_rels/notesMaster1.xml.rels': links(('theme', '../theme/theme2.xml')),
    }
    kinds = set()
    for i, (picture, name, notes, about) in enumerate(slides, 1):
        k = kind(picture); kinds.add(k); parts[f'ppt/media/image{i}.{k}'] = picture
        parts[f'ppt/slides/slide{i}.xml'] = HEAD + f'<p:sld {A}><p:cSld name="{escape(name)}"><p:spTree>{EMPTY}<p:pic><p:nvPicPr><p:cNvPr id="2" name="Slide {i}" descr="{escape(about)}"/><p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr><p:blipFill><a:blip r:embed="rId2"/><a:stretch><a:fillRect/></a:stretch></p:blipFill><p:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{w}" cy="{h}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic></p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>'
        parts[f'ppt/slides/_rels/slide{i}.xml.rels'] = links(('slideLayout', '../slideLayouts/slideLayout1.xml'), ('image', f'../media/image{i}.{k}'), ('notesSlide', f'../notesSlides/notesSlide{i}.xml'))
        parts[f'ppt/notesSlides/notesSlide{i}.xml'] = HEAD + f'<p:notes {A}><p:cSld><p:spTree>{EMPTY}{shape("sldImg", 2, "Slide", idx=2)}{shape("body", 3, "Notes", text=notes or [""], idx=3)}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:notes>'
        parts[f'ppt/notesSlides/_rels/notesSlide{i}.xml.rels'] = links(('notesMaster', '../notesMasters/notesMaster1.xml'), ('slide', f'../slides/slide{i}.xml'))
    main = 'application/vnd.openxmlformats-officedocument.presentationml.'; over = {'/ppt/presentation.xml': main + 'presentation.main+xml', '/docProps/core.xml': 'application/vnd.openxmlformats-package.core-properties+xml', '/docProps/app.xml': 'application/vnd.openxmlformats-officedocument.extended-properties+xml', '/ppt/slideMasters/slideMaster1.xml': main + 'slideMaster+xml', '/ppt/slideLayouts/slideLayout1.xml': main + 'slideLayout+xml', '/ppt/notesMasters/notesMaster1.xml': main + 'notesMaster+xml', '/ppt/theme/theme1.xml': 'application/vnd.openxmlformats-officedocument.theme+xml', '/ppt/theme/theme2.xml': 'application/vnd.openxmlformats-officedocument.theme+xml'}
    for i in range(1, n + 1): over[f'/ppt/slides/slide{i}.xml'] = main + 'slide+xml'; over[f'/ppt/notesSlides/notesSlide{i}.xml'] = main + 'notesSlide+xml'
    types = HEAD + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>' + ''.join(f'<Default Extension="{k}" ContentType="image/{k}"/>' for k in sorted(kinds)) + ''.join(f'<Override PartName="{k}" ContentType="{v}"/>' for k, v in over.items()) + '</Types>'
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', types)
        for name, data in parts.items(): z.writestr(name, data, zipfile.ZIP_STORED if name.startswith('ppt/media') else zipfile.ZIP_DEFLATED)


RIGHT_TO_LEFT = re.compile(r'[^A-Za-z]*[\u0590-\u08ff\ufb1d-\ufdff\ufe70-\ufeff]')


def shape(kind, number, name, x=None, y=None, w=None, h=None, text=None, idx=1):
    place = f'<a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom>' if x is not None else ''
    lock = '<a:spLocks noGrp="1" noRot="1" noChangeAspect="1"/>' if kind == 'sldImg' else '<a:spLocks noGrp="1"/>'
    words = '' if text is None else '<p:txBody><a:bodyPr/><a:lstStyle/>' + ''.join(('<a:p><a:pPr algn="r" rtl="1"/>' if RIGHT_TO_LEFT.match(t) else '<a:p>') + (f'<a:r><a:rPr lang="en-US"/><a:t>{escape(t, False)}</a:t></a:r>' if t else '') + '</a:p>' for t in text) + '</p:txBody>'
    return f'<p:sp><p:nvSpPr><p:cNvPr id="{number}" name="{name}"/><p:cNvSpPr>{lock}</p:cNvSpPr><p:nvPr><p:ph type="{kind}" idx="{idx}"/></p:nvPr></p:nvSpPr><p:spPr>{place}</p:spPr>{words}</p:sp>'

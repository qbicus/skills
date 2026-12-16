"""Editable Word output with native paragraphs, headings, lists, tables and fields."""
from docx import Document
from docx.shared import Mm, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.section import WD_SECTION_START
from input_model import image_path
from render_pdf import page_geometry, labels


def shade(cell,color):
    tcPr=cell._tc.get_or_add_tcPr()
    el=OxmlElement("w:shd");el.set(qn("w:fill"),color.lstrip("#"));tcPr.append(el)


def field(p,instruction):
    el=OxmlElement("w:fldSimple");el.set(qn("w:instr"),instruction)
    run=OxmlElement("w:r");text=OxmlElement("w:t");text.text="1";run.append(text);el.append(run);p._p.append(el)


def render_docx(doc,style,source_root,style_root,path,fonts):
    from PIL import Image
    d=Document();d.core_properties.title=doc["title"];d.core_properties.author=""
    c,t=style["colors"],style["typography"]
    cover=doc.get("cover",style["cover"]["enabled"]);cv=style["cover"]
    def section_setup(sec,margins):
        w,h=page_geometry(style)
        sec.page_width=Pt(w);sec.page_height=Pt(h)
        for key in ("top","bottom","left","right"):
            setattr(sec,key+"_margin",Mm(margins[key]))
        sec.header_distance=Mm(style["header"]["offsetMm"])
        sec.footer_distance=Mm(style["footer"]["offsetMm"])
    sec=d.sections[0];section_setup(sec, style["page"]["coverMarginsMm" if cover else "marginsMm"])
    def font(target,role,size,color,bold=False):
        target.name=fonts[role][0];target.size=Pt(size);target.bold=bold;target.color.rgb=RGBColor.from_string(color.lstrip("#"))
        # Word theme fonts otherwise override explicit family assignments on built-in Heading styles.
        rPr=target._element.get_or_add_rPr()
        rf=rPr.rFonts
        if rf is not None:
            for key in ("asciiTheme","hAnsiTheme","eastAsiaTheme","cstheme","csTheme"):
                rf.attrib.pop(qn("w:"+key),None)
            rf.set(qn("w:eastAsia"),fonts[role][0]);rf.set(qn("w:cs"),fonts[role][0])
    for name in ("Normal","List Bullet","List Number","Caption"):
        st=d.styles[name];font(st.font,"body",t["captionPt"] if name=="Caption" else t["bodyPt"],c["text"])
        st.paragraph_format.line_spacing=t["lineHeight"];st.paragraph_format.space_after=Pt(t["paragraphAfterPt"])
    for i in range(1,4):
        st=d.styles[f"Heading {i}"];font(st.font,"heading",t[f"heading{i}Pt"],c["primary"])
        st.paragraph_format.keep_with_next=True;st.paragraph_format.space_before=Pt(t["headingBeforePt"]);st.paragraph_format.space_after=Pt(t["headingAfterPt"])
    font(d.styles["Title"].font,"heading",t["titlePt"],c["primary"])
    font(d.styles["Subtitle"].font,"heading",t["subtitlePt"],c["accent"])
    def text(p,value,role="body",size=None,color=None,bold=False):
        run=p.add_run(value);font(run.font,role,size or t["bodyPt"],color or c["text"],bold);return p
    def picture(p,file,maxw,maxh,alt=""):
        with Image.open(file) as im: iw,ih=im.size
        scale=min(maxw/iw,maxh/ih);shape=p.add_run().add_picture(str(file),width=Pt(iw*scale),height=Pt(ih*scale))
        if alt: shape._inline.docPr.set("descr",alt)
    if cover:
        table=d.add_table(rows=1,cols=1);cell=table.cell(0,0);shade(cell,cv["background"])
        mar=OxmlElement("w:tcMar")
        for side in ("left","right","top","bottom"):
            node=OxmlElement("w:"+side);node.set(qn("w:w"),"360");node.set(qn("w:type"),"dxa");mar.append(node)
        cell._tc.get_or_add_tcPr().append(mar)
        if style["logo"]["enabled"]:
            picture(cell.paragraphs[0],image_path(style_root,style["logo"]["asset"]),cv["logoMaxWidthMm"]*72/25.4,80)
            title=cell.add_paragraph()
        else:title=cell.paragraphs[0]
        title.paragraph_format.space_before=Pt(42)
        text(title,doc["title"],"heading",t["titlePt"],cv["titleColor"])
        if doc.get("subtitle"):text(cell.add_paragraph(),doc["subtitle"],"heading",t["subtitlePt"],cv["subtitleColor"])
        for key,value in doc.get("metadata",{}).items():
            text(cell.add_paragraph(),key,"body",t["labelPt"],cv["metadataLabelColor"],True)
            text(cell.add_paragraph(),value,"body",t["bodyPt"],cv["metadataValueColor"])
        if doc.get("coverCards"):
            cards=doc["coverCards"]
            for start in range(0,len(cards),cv["summaryCards"]["maximumPerRow"]):
                group=cards[start:start+cv["summaryCards"]["maximumPerRow"]]
                ct=cell.add_table(rows=1,cols=len(group))
                for card,card_cell in zip(group,ct.rows[0].cells):
                    shade(card_cell,c["accentDark"])
                    text(card_cell.paragraphs[0],card["title"],size=t["labelPt"],color=cv["titleColor"],bold=True)
                    text(card_cell.add_paragraph(),card["text"],size=t["tablePt"],color=cv["titleColor"])
        cell.add_paragraph().paragraph_format.space_after=Pt(42)
        sec=d.add_section(WD_SECTION_START.NEW_PAGE);section_setup(sec,style["page"]["marginsMm"])
        sec.header.is_linked_to_previous=False;sec.footer.is_linked_to_previous=False
    else:
        if style["logo"]["enabled"]:picture(d.add_paragraph(),image_path(style_root,style["logo"]["asset"]),45,68)
        d.add_paragraph(doc["title"],style="Title")
        if doc.get("subtitle"):d.add_paragraph(doc["subtitle"],style="Subtitle")
        for key,value in doc.get("metadata",{}).items():d.add_paragraph(key+": "+value)
        for card in doc.get("coverCards",[]):d.add_paragraph(card["title"]);d.add_paragraph(card["text"])
    if style["header"]["enabled"]:
        p=sec.header.paragraphs[0]
        text(p,labels(style["header"]["left"]+style["header"]["right"],doc,style),"body",t["runningTextPt"],c["mutedText"])
    if style["footer"]["enabled"]:
        p=sec.footer.paragraphs[0]
        text(p,labels(style["footer"]["left"],doc,style),"body",t["runningTextPt"],c["mutedText"])
        if style["footer"]["pageNumbers"]:
            p.add_run("    ");field(p,"PAGE")
            if style["footer"]["pageNumberFormat"]=="{page} / {pages}":p.add_run(" / ");field(p,"NUMPAGES")
    def table(headers,rows):
        obj=d.add_table(rows=1,cols=len(headers));obj.autofit=False
        content_width=sec.page_width-sec.left_margin-sec.right_margin
        for col in obj.columns:col.width=int(content_width/len(headers))
        for i,row in enumerate([headers,*rows]):
            cells=obj.rows[0].cells if i==0 else obj.add_row().cells
            for cell,value in zip(cells,row):
                cell.width=int(content_width/len(headers));cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.TOP
                p=cell.paragraphs[0];p.paragraph_format.space_after=Pt(4);p.paragraph_format.space_before=Pt(4)
                text(p,value,"body",t["tablePt"],style["tables"]["headerText"] if i==0 else c["text"],i==0)
                shade(cell,style["tables"]["headerBackground"] if i==0 else c["alternateRow"] if i%2==0 else "#FFFFFF")
        trPr=obj.rows[0]._tr.get_or_add_trPr();trPr.append(OxmlElement("w:tblHeader"))
        d.add_paragraph().paragraph_format.space_after=Pt(0)
    for b in doc["blocks"]:
        k=b["type"]
        if k=="heading":d.add_heading(b["text"],level=b["level"])
        elif k=="paragraph":d.add_paragraph(b["text"])
        elif k=="list":
            # Use explicit numbering to restart each ordered list independent of Word numbering state.
            for i,item in enumerate(b["items"],1):
                d.add_paragraph(f"{i}. {item}" if b["ordered"] else item,style="Normal" if b["ordered"] else "List Bullet")
        elif k=="table":table(b["headers"],b["rows"])
        elif k=="callout":
            v=style["callouts"]["variants"][b["variant"]]
            cell=d.add_table(rows=1,cols=1).cell(0,0);shade(cell,v["background"])
            text(cell.paragraphs[0],b["title"],color=v["text"],bold=True)
            text(cell.add_paragraph(),b["text"],color=v["text"])
            d.add_paragraph().paragraph_format.space_after=Pt(0)
        elif k=="image":
            p=d.add_paragraph();picture(p,image_path(source_root,b["path"]),(sec.page_width-sec.left_margin-sec.right_margin)/12700,300,b["alt"])
            d.add_paragraph(b["caption"],style="Caption")
        elif k=="chart":
            # Native editable table preserves labels, values, units and can be edited in Word.
            d.add_heading(b["title"],level=2)
            table(["Series",b["unit"] or "Value"],[[x["label"],format(x["value"],"g")] for x in b["items"]])
        elif k=="pageBreak":d.add_page_break()
    d.save(str(path))

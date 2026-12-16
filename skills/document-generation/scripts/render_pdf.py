"""Paginating PDF renderer. All user strings are escaped before ReportLab markup parsing."""
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, letter, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import (BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer, Table,
    TableStyle, LongTable, Image, PageBreak, NextPageTemplate)
from reportlab.lib.utils import ImageReader
from input_model import image_path


def page_geometry(style):
    page = style["page"]
    size = A4 if page["size"]=="A4" else letter
    return landscape(size) if page["orientation"]=="landscape" else size


def labels(keys, doc, style):
    return " / ".join(str(doc.get(k,style.get(k,""))) for k in keys if doc.get(k,style.get(k,"")))


def render_pdf(doc, style, source_root, style_root, path, fonts):
    c,t=style["colors"],style["typography"]
    w,h=page_geometry(style)
    margins=style["page"]["marginsMm"]
    l,r,top,bottom=[margins[k]*mm for k in ("left","right","top","bottom")]
    width=w-l-r
    cover=doc.get("cover",style["cover"]["enabled"])
    cv=style["cover"]
    def p(text, role="body", size=None, bold=False, color=None, after=None, before=0, keep=False):
        size=size or t["bodyPt"]
        st=ParagraphStyle("dg",fontName=fonts[role][2 if bold else 1],fontSize=size,leading=size*t["lineHeight"],
                          textColor=colors.HexColor(color or c["text"]),spaceAfter=t["paragraphAfterPt"] if after is None else after,
                          spaceBefore=before,keepWithNext=keep,splitLongWords=True)
        return Paragraph(escape(text).replace("\n","<br/>"),st)
    def image(file,maxw,maxh):
        iw,ih=ImageReader(str(file)).getSize()
        scale=min(maxw/iw,maxh/ih); return Image(str(file),width=iw*scale,height=ih*scale)
    def line_text(canvas, text, x, y, max_width, align="left"):
        font=fonts["body"][1]; size=t["runningTextPt"]
        if canvas.stringWidth(text,font,size)>max_width:
            raise ValueError("Running header/footer text too long; shorten the supplied label")
        canvas.setFont(font,size); canvas.setFillColor(colors.HexColor(c["mutedText"]))
        (canvas.drawString if align=="left" else canvas.drawRightString)(x,y,text)
    def on_body(canvas, _):
        canvas.saveState()
        header=style["header"]
        if header["enabled"]:
            y=h-header["offsetMm"]*mm
            line_text(canvas,labels(header["left"],doc,style),l,y,width*.58)
            line_text(canvas,labels(header["right"],doc,style),w-r,y,width*.38,"right")
            canvas.setStrokeColor(colors.HexColor(c["rule"])); canvas.line(l,y-5,w-r,y-5)
        footer=style["footer"]
        if footer["enabled"]:
            y=footer["offsetMm"]*mm
            if footer["rule"]:
                canvas.setStrokeColor(colors.HexColor(c["rule"])); canvas.line(l,y+11,w-r,y+11)
            line_text(canvas,labels(footer["left"],doc,style),l,y,width*.75)
        canvas.restoreState()
    def on_cover(canvas,_):
        canvas.setFillColor(colors.HexColor(cv["background"]));canvas.rect(0,0,w,h,fill=1,stroke=0)
    class NumberedCanvas(Canvas):
        # Replay saved page states after layout determines the true page count.
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs);self.states=[]
        def showPage(self):
            self.states.append(dict(self.__dict__));self._startPage()
        def save(self):
            num=len(self.states)
            for state in self.states:
                self.__dict__.update(state)
                ft=style["footer"]
                if ft["enabled"] and ft["pageNumbers"] and (not cover or self._pageNumber>1):
                    line_text(self,ft["pageNumberFormat"].format(page=self._pageNumber,pages=num),w-r,ft["offsetMm"]*mm,width*.22,"right")
                Canvas.showPage(self)
            Canvas.save(self)
    docpdf=BaseDocTemplate(str(path),pagesize=(w,h),title=doc["title"],author="",allowSplitting=1)
    body=Frame(l,bottom,width,h-top-bottom,leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0)
    cm=style["page"]["coverMarginsMm"]; cl,cr,ct,cb=[cm[k]*mm for k in ("left","right","top","bottom")]
    cf=Frame(cl,cb,w-cl-cr,h-ct-cb,leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0)
    docpdf.addPageTemplates(([PageTemplate(id="cover",frames=cf,onPage=on_cover)] if cover else [])+[PageTemplate(id="body",frames=body,onPage=on_body)])
    story=[]
    if cover:
        if style["logo"]["enabled"]:
            logo=image(image_path(style_root,style["logo"]["asset"]),cv["logoMaxWidthMm"]*mm,30*mm);logo.hAlign="LEFT"
            story += [logo,Spacer(1,16*mm)]
        story += [Spacer(1,15*mm),p(doc["title"],"heading",t["titlePt"],color=cv["titleColor"])]
        if doc.get("subtitle"):story.append(p(doc["subtitle"],"heading",t["subtitlePt"],color=cv["subtitleColor"]))
        story.append(Spacer(1,10*mm))
        for key,value in doc.get("metadata",{}).items():
            story += [p(key,size=t["labelPt"],bold=True,color=cv["metadataLabelColor"],after=2),p(value,color=cv["metadataValueColor"])]
        if doc.get("coverCards"):
            cards=doc["coverCards"]
            story.append(Spacer(1,12*mm))
            # Each card is one flowable cell; wrapping height follows the actual text.
            for start in range(0,len(cards),cv["summaryCards"]["maximumPerRow"]):
                group=cards[start:start+cv["summaryCards"]["maximumPerRow"]]
                card_table=Table([[[p(x["title"],bold=True,size=t["labelPt"],color=cv["titleColor"],after=5),
                                    p(x["text"],size=t["tablePt"],color=cv["titleColor"],after=0)] for x in group]],
                                 colWidths=[(w-cl-cr)/len(group)]*len(group))
                card_table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),colors.HexColor(c["accentDark"])),
                    ("GRID",(0,0),(-1,-1),cv["summaryCards"]["gapMm"]*mm,colors.HexColor(cv["background"])),
                    ("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),10),
                    ("RIGHTPADDING",(0,0),(-1,-1),10),("TOPPADDING",(0,0),(-1,-1),12),
                    ("BOTTOMPADDING",(0,0),(-1,-1),12)]))
                story.append(card_table)
        story += [NextPageTemplate("body"),PageBreak()]
    else:
        if style["logo"]["enabled"]:
            story.append(image(image_path(style_root,style["logo"]["asset"]),16*mm,24*mm))
        story.append(p(doc["title"],"heading",t["titlePt"],color=c["primary"]))
        if doc.get("subtitle"):story.append(p(doc["subtitle"],"heading",t["subtitlePt"],color=c["accent"]))
        for key,value in doc.get("metadata",{}).items():story.append(p(key+": "+value))
        for card in doc.get("coverCards",[]):story.extend([p(card["title"],bold=True),p(card["text"])])
    def table(headers,rows):
        cells=[[p(x,size=t["tablePt"],bold=True,color=style["tables"]["headerText"],after=0) for x in headers]]
        cells.extend([[p(x,size=t["tablePt"],after=0) for x in row] for row in rows])
        pad=style["tables"]["cellPaddingMm"]*mm
        obj=LongTable(cells,colWidths=[width/len(headers)]*len(headers),repeatRows=1,splitByRow=1,splitInRow=1)
        obj.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor(style["tables"]["headerBackground"])),
            ("LINEBELOW",(0,0),(-1,0),1,colors.HexColor(style["tables"]["headerRuleColor"])),
            ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor(c["alternateRow"])]),
            ("LINEBELOW",(0,1),(-1,-1),.3,colors.HexColor(style["tables"]["borderColor"])),
            ("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),pad),("RIGHTPADDING",(0,0),(-1,-1),pad),
            ("TOPPADDING",(0,0),(-1,-1),pad),("BOTTOMPADDING",(0,0),(-1,-1),pad)]))
        return obj
    for block in doc["blocks"]:
        k=block["type"]
        if k=="heading":story.append(p(block["text"],"heading",t[f"heading{block['level']}Pt"],color=c["primary"],before=t["headingBeforePt"],after=t["headingAfterPt"],keep=True))
        elif k=="paragraph":story.append(p(block["text"]))
        elif k=="list":
            for i,text in enumerate(block["items"],1):story.append(p((f"{i}. " if block["ordered"] else "• ")+text))
        elif k=="table":story.extend([table(block["headers"],block["rows"]),Spacer(1,8)])
        elif k=="callout":
            v=style["callouts"]["variants"][block["variant"]]
            block_table=Table([[p(block["title"],bold=True,color=v["text"],after=2)],[p(block["text"],color=v["text"],after=0)]],colWidths=[width],splitByRow=1,splitInRow=1)
            block_table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),colors.HexColor(v["background"])),
                 ("LINEBEFORE",(0,0),(0,-1),2,colors.HexColor(v["border"])),("TOPPADDING",(0,0),(-1,-1),8),
                 ("BOTTOMPADDING",(0,0),(-1,-1),8),("LEFTPADDING",(0,0),(-1,-1),10)]))
            story.extend([block_table,Spacer(1,8)])
        elif k=="image":
            img=image(image_path(source_root,block["path"]),width,(h-top-bottom)*.55)
            story.extend([img,p(block["caption"],size=t["captionPt"])])
        elif k=="chart":
            # Data stays explicit and extractable; bars supplement the labels, never replace them.
            from reportlab.graphics.shapes import Drawing,Rect
            story.append(p(block["title"],"heading",t["heading2Pt"],keep=True))
            maxv=max(x["value"] for x in block["items"]) or 1
            if block["unit"]=="%" and maxv<=100:maxv=100
            for i,item in enumerate(block["items"]):
                story.append(p(f"{item['label']}: {item['value']:g} {block['unit']}",after=2,keep=True))
                d=Drawing(width,10);d.add(Rect(0,0,width,8,fillColor=colors.HexColor(c["alternateRow"]),strokeColor=None))
                d.add(Rect(0,0,width*item["value"]/maxv,8,fillColor=colors.HexColor(style["charts"]["series"][i%len(style["charts"]["series"])]),strokeColor=None));story.extend([d,Spacer(1,6)])
        elif k=="pageBreak":story.append(PageBreak())
    docpdf.build(story,canvasmaker=NumberedCanvas)

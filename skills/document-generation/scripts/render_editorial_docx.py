"""Private editorial Word adaptation with editable content, not a PDF replica.

Uses native paragraphs and tables for every semantic block. The DOCX references
approved font families; it does not install or embed fonts on the reader's PC.
"""
from io import BytesIO
from docx import Document
from docx.shared import Mm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_ORIENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from document_generation import require, safe_path
from editorial_style import validate_font, validate_text_coverage
from input_model import image_path, EDITORIAL_BLOCKS
from render_docx import shade, field
from render_pdf import page_geometry


def font_families(e, root):
    from fontTools.ttLib import TTFont
    families={}
    for role, entry in e["fonts"].items():
        with TTFont(safe_path(root,entry["path"])) as face:
            # Word runs support regular/bold/italic, not arbitrary weights.
            # Nonstandard weights use the face's full name, so a light or
            # medium face is not collapsed into its regular family.
            family=face["name"].getDebugName(4 if entry["weight"] not in (400,700) else 1)
            require(bool(family),"Editorial Word font has no family name")
            families[role]=family
    return families


def sanitized_image(path, fit="contain", focal=(.5,.5)):
    """Rasterize only the visible crop, so Word cannot restore the hidden original."""
    from PIL import Image, ImageOps, ImageDraw, ImageChops
    with Image.open(path) as source:
        im=ImageOps.exif_transpose(source).convert("RGBA")
        if fit in ("circle","crop"):
            target=(720,720) if fit=="circle" else (900,560)
            im=ImageOps.fit(im,target,method=Image.Resampling.LANCZOS,centering=focal)
            if fit=="circle":
                mask=Image.new("L",target,0)
                ImageDraw.Draw(mask).ellipse((0,0,target[0]-1,target[1]-1),fill=255)
                im.putalpha(ImageChops.multiply(im.getchannel("A"),mask))
        else:
            im.thumbnail((1800,1800))
        alpha=im.getchannel("A")
        rgb=Image.composite(im.convert("RGB"),Image.new("RGB",im.size),alpha.point(lambda x:255 if x else 0))
        clean=rgb.convert("RGBA");clean.putalpha(alpha)
        output=BytesIO();clean.save(output,format="PNG");output.seek(0)
        return output,clean.size


class WordLayout:
    def __init__(self,doc,style,source,root):
        self.model=doc;self.style=style;self.source=source;self.root=root
        self.e=style["editorial"];self.palette=self.e["palette"];self.c=self.e["content"];self.frame=self.e["frame"]
        self.families=font_families(self.e,root)
        self.coverage={r:validate_font(safe_path(root,v["path"]),v) for r,v in self.e["fonts"].items()}
        if doc.get("brandName"):require(doc["brandName"]==self.frame["brandName"],"Document brand conflicts with private template")
        self.d=Document();self.d.core_properties.title=doc["title"];self.d.core_properties.author="";self.d.core_properties.last_modified_by="";self.d.core_properties.comments=""
        sec=self.d.sections[0];w,h=page_geometry(style);self.scale=w/self.e["canvas"]["width"]
        sec.orientation=WD_ORIENT.LANDSCAPE if w>h else WD_ORIENT.PORTRAIT
        sec.page_width=Pt(w);sec.page_height=Pt(h)
        # Native margins reserve running furniture, independent of fixed PDF page coordinates.
        for key in ("top","bottom","left","right"):
            setattr(sec,key+"_margin",Mm(max(style["page"]["marginsMm"][key],25 if key in ("top","bottom") else 17)))
        sec.header_distance=Mm(7);sec.footer_distance=Mm(7)
        self.width=(sec.page_width-sec.left_margin-sec.right_margin)/12700
        self.height=(sec.page_height-sec.top_margin-sec.bottom_margin)/12700
        self.body=max(10,self.c["bodySize"]*self.scale);self.ts=max(9,self.c["tableSize"]*self.scale)
        self.caption=max(8,self.c["captionSize"]*self.scale)
        self.title=self.c["titleSize"]*self.scale;self.heading=self.c["headingSize"]*self.scale
        self.pending=False;self.has_body=False
        for name,role,size in (("Normal","bodyLight",self.body),("List Bullet","bodyLight",self.body),
                               ("Caption","bodyItalic",self.caption),("Title","display",self.title),
                               ("Heading 1","display",self.title),("Heading 2","display",self.heading),
                               ("Heading 3","bodyMedium",self.body),("Header","bodyRegular",9),("Footer","bodyRegular",8)):
            st=self.d.styles[name];self.font(st.font,role,size,self.palette["ink"])
            st.paragraph_format.space_after=Pt(5);st.paragraph_format.line_spacing=1.12
            if name.startswith("Heading") or name=="Title":st.paragraph_format.keep_with_next=True
            # Remove the default Word blue title rule; it is not brand artwork.
            if name=="Title":
                for border in st.element.xpath("./w:pPr/w:pBdr"):border.getparent().remove(border)
        self.furniture(sec)

    def font(self,font,role,size,color):
        font.name=self.families[role];font.size=Pt(size)
        weight=self.e["fonts"][role]["weight"]
        font.bold=weight==700
        font.italic=self.e["fonts"][role]["italic"] and weight in (400,700);font.color.rgb=RGBColor.from_string(color.lstrip("#"))
        rf=font._element.get_or_add_rPr().rFonts
        for key in ("asciiTheme","hAnsiTheme","eastAsiaTheme","cstheme","csTheme"):rf.attrib.pop(qn("w:"+key),None)
        for key in ("eastAsia","cs"):rf.set(qn("w:"+key),self.families[role])

    def run(self,p,value,role="bodyLight",size=None,color=None):
        value=str(value)
        validate_text_coverage(self.coverage,{role:[value]})
        self.font(p.add_run(value).font,role,size or self.body,color or self.palette["ink"])
        return p

    def para(self,value="",role="bodyLight",size=None,color=None,style=None,parent=None,center=False,keep=False):
        if parent is None:
            p=self.d.add_paragraph(style=style)
            if self.pending:p.paragraph_format.page_break_before=True;self.pending=False
            self.has_body=True
        else:p=parent.add_paragraph(style=style)
        if center:p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        if keep:p.paragraph_format.keep_with_next=True
        if value:self.run(p,value,role,size,color)
        return p

    def new_page(self):
        if self.has_body:self.pending=True

    def art_path(self,role):
        return safe_path(self.root,self.e["artwork"][role]["path"])

    def picture(self,p,path,width,height,alt="",fit="contain",focal=(.5,.5)):
        stream,(iw,ih)=sanitized_image(path,fit,focal)
        scale=min(width/iw,height/ih)
        shape=p.add_run().add_picture(stream,width=Pt(iw*scale),height=Pt(ih*scale))
        if alt:shape._inline.docPr.set("descr",alt)

    def artwork(self,art,width,height,fit="contain"):
        p=self.para(center=True,keep=True)
        self.picture(p,image_path(self.source,art["path"]),width,height,art["alt"],fit,(art.get("focalX",.5),art.get("focalY",.5)))

    def furniture(self,sec):
        p=sec.header.paragraphs[0]
        self.picture(p,self.art_path("outline"),17,20,self.frame["brandName"]+" logo")
        self.run(p,"  "+self.frame["brandName"],"bodyMedium",9)
        label=" / ".join(x for x in (self.model.get("documentLabel"),self.model.get("classification")) if x)
        if label:self.run(p,"  "+label,"bodyRegular",9)
        footer=sec.footer.paragraphs[0]
        footer.paragraph_format.space_after=Pt(1)
        self.run(footer,"  ".join(self.frame["social"]),"bodyRegular",8,self.palette["muted"])
        copyright=self.frame["copyright"]
        if self.model.get("classification","").casefold()=="confidential" and self.frame["confidentialLabel"] not in copyright:
            copyright=self.frame["confidentialLabel"]+" "+copyright
        p=sec.footer.add_paragraph(style="Footer");p.paragraph_format.space_after=Pt(0)
        self.run(p,copyright,"bodyRegular",8,self.palette["muted"])
        if self.frame["pageNumbers"]:
            self.run(p,"    ","bodyRegular",8);field(p,"PAGE")
        if self.model.get("footerText"):
            p=sec.footer.add_paragraph(style="Footer");self.run(p,self.model["footerText"],"bodyRegular",8,self.palette["muted"])

    def table(self,headers,rows,tones=None,highlights=None,widths=None):
        if self.pending:self.para()
        count=len(headers);t=self.d.add_table(rows=1,cols=count);t.autofit=False
        widths=widths or [1/count]*count
        for col,fraction in zip(t.columns,widths):col.width=Pt(self.width*fraction)
        for i,row in enumerate([headers,*rows]):
            cells=t.rows[0].cells if i==0 else t.add_row().cells
            for j,(cell,value) in enumerate(zip(cells,row)):
                cell.width=Pt(self.width*widths[j]);p=cell.paragraphs[0];p.paragraph_format.space_before=Pt(4);p.paragraph_format.space_after=Pt(4)
                fill=self.palette["interface"] if i==0 else self.palette["card"] if i%2==0 else self.palette["paper"]
                ink=self.palette["paper"] if i==0 else self.palette["ink"]
                if i and highlights and highlights[i-1]:fill=self.palette["partial"]
                if i and tones and j==tones[0]:
                    tone=tones[1][i-1]
                    fill,ink={"positive":(self.palette["interface"],self.palette["paper"]),"partial":(self.palette["partial"],self.palette["partialInk"]),"negative":(self.palette["card"],self.palette["ink"])}[tone]
                shade(cell,fill);self.run(p,str(value),"bodyMedium" if i==0 else "bodyRegular",self.ts,ink)
            if i==0:
                t.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
                for c in cells:c.paragraphs[0].paragraph_format.keep_with_next=True
        self.has_body=True
        return t

    def card(self,label,value,body="",pull=None,dark=False):
        if self.pending:self.para()
        t=self.d.add_table(rows=1,cols=1);cell=t.cell(0,0);cell.width=Pt(self.width)
        fill=self.e.get("creativePalette",{}).get("darkCard",self.palette["interface"]) if dark else self.palette["card"]
        ink=self.palette["statementInk"] if dark else self.palette["ink"]
        shade(cell,fill)
        self.run(cell.paragraphs[0],label,"bodyMedium",self.body,ink if dark else self.palette["accent"])
        self.para(value,"display",self.heading,ink,parent=cell)
        if pull:self.para(pull,"displayItalic",self.body,ink,parent=cell)
        if body:self.para(body,"bodyLight",self.body,ink,parent=cell)
        self.para().paragraph_format.space_after=Pt(0)

    def heading_page(self,b):
        if self.e["layout"]=="deck":self.new_page()
        if b.get("category"):self.para(b["category"],"bodyMedium",self.caption,self.palette["muted"],keep=True)
        self.para(b["kicker"],"bodyMedium",self.caption,self.palette["accent"],keep=True).paragraph_format.space_before=Pt(12)
        self.para(b["title"],"display",self.title,style="Heading 1")

    def cover(self):
        doc=self.model
        if doc.get("cover",self.style["cover"]["enabled"]):
            art=doc.get("coverArtwork")
            # Use generous top spacing on the cover but retain native flow
            # for long titles; no fixed-position text or clipped text boxes.
            first=self.para(center=True)
            first.paragraph_format.space_after=Pt(28 if self.e["layout"]=="deck" else 70)
            if art:self.artwork(art,110,110,"circle" if art["kind"]=="headshot" else "contain")
            else:self.picture(self.para(center=True,keep=True),self.art_path("outline"),65,75,self.frame["brandName"]+" outline")
            if doc.get("documentLabel"):self.para(doc["documentLabel"],"bodyMedium",self.caption,self.palette["accent"],center=True,keep=True)
            self.para(doc["title"],"display",min(38,self.e["cover"]["titleSize"]*self.scale),self.palette["accent"],"Title",center=True)
            if doc.get("subtitle"):self.para(doc["subtitle"],"bodyLight",self.body,center=True)
            self.picture(self.para(center=True),self.art_path("creative"),80,75,self.frame["brandName"]+" creative logo")
            self.picture(self.para(center=True),self.art_path("wordmark"),135,32,self.frame["brandName"])
            self.new_page()
        else:
            self.para(doc["title"],"display",self.title,style="Title")
            if doc.get("subtitle"):self.para(doc["subtitle"],"displayItalic",self.heading)
        for k,v in doc.get("metadata",{}).items():self.para(k+": "+v)
        for c in doc.get("coverCards",[]):self.card(c["title"],c["text"])

    def dedicated(self,b):
        k=b["type"]
        if k in ("statement","closing","introducing"):
            self.new_page()
            self.para(b["title"],"display",self.title,self.palette["accent"],"Heading 1",center=True)
            if k=="statement":self.para(b["standfirst"],"displayItalic",self.heading,center=True)
            else:
                self.para(b["label"],"bodyMedium",self.body,center=True)
                if b.get("text"):self.para(b["text"],center=True)
                if b.get("url"):self.para(b["url"],"bodyRegular",self.body,center=True)
                if k=="closing":self.picture(self.para(center=True),self.art_path("wordmark"),145,32,self.frame["brandName"])
            return
        self.heading_page(b)
        if k in ("cardGrid","darkCards"):
            for c in b["cards"]:self.card(c["label"],c["value"],c["text"],c.get("pull"),k=="darkCards")
        elif k in ("statusTable","comparison"):
            headers=[*b["headers"],"Tone" if k=="statusTable" else "Highlight"]
            rows=[[*r["cells"],r["tone"] if k=="statusTable" else "Yes" if r.get("highlight") else "No"] for r in b["rows"]]
            self.table(headers,rows,tones=(b["statusColumn"],[r["tone"] for r in b["rows"]]) if k=="statusTable" else None,
                       highlights=[r.get("highlight",False) for r in b["rows"]] if k=="comparison" else None)
        elif k=="summaryPage":
            for i,item in enumerate(b["items"],1):
                self.para(f"{i}. {item['label']}","bodyMedium",self.body,keep=True);self.para(item["text"])
        elif k=="sliders":
            for row in b["rows"]:
                self.para(row["left"]+" / "+row["right"],"bodyMedium",keep=True)
                self.table(["Marker","Value (0–100)","Highlight"],[[m["label"],str(m["value"]),"Yes" if m.get("highlight") else "No"] for m in row["markers"]])
        elif k=="dial":
            self.para(b["left"]+" / "+b["right"],"bodyMedium");self.para(str(b["value"])+" / 100","display",self.heading)
            self.table(["Band","Label"],[[str(i+1),s] for i,s in enumerate(b["segments"])])
        elif k=="venn":
            self.table(["Region","Membership"],[[b[key]["label"],"\n".join(b[key]["items"])] for key in ("left","shared","right")])
        elif k=="positioningMap":
            self.table(["Point",b["xLabel"],b["yLabel"],"Highlight"],[[v["label"],str(v["x"]),str(v["y"]),"Yes" if v.get("highlight") else "No"] for v in b["points"]])
        elif k=="concept":
            self.artwork(b["artwork"],self.width,min(240,self.height*.5))
            self.para(b["caption"],"bodyItalic",self.caption,center=True)
        elif k=="moodboard":
            # Row-major pairs preserve reading order. Crop pixels are stored
            # rather than Word crop attributes that retain hidden originals.
            tiles=b["tiles"]
            for start in range(0,len(tiles),2):
                t=self.d.add_table(rows=1,cols=2);t.autofit=False
                for c in t.columns:c.width=Pt(self.width/2)
                for cell,art in zip(t.rows[0].cells,tiles[start:start+2]):
                    p=cell.paragraphs[0];p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.keep_with_next=True
                    self.picture(p,image_path(self.source,art["path"]),self.width/2-20,115,art["alt"],"crop",(art.get("focalX",.5),art.get("focalY",.5)))
                    self.para(art["caption"],"bodyItalic",self.caption,parent=cell,center=True)
        elif k=="quotePage":
            for q in b["quotes"]:
                self.para(q["quote"],"displayItalic",self.heading,keep=True);self.para(q["attribution"],"bodyMedium",self.caption)
        elif k=="keywordPage":self.para(", ".join(b["keywords"]),"displayItalic",self.heading)
        elif k in ("processFlow","timeline"):
            if k=="processFlow":self.table(["Step","Activity","Detail"],[[str(i+1),v["label"],v.get("detail","")] for i,v in enumerate(b["steps"])],widths=[.12,.33,.55])
            else:self.table(["Date","Milestone","Detail"],[[v["date"],v["label"],v.get("detail","")] for v in b["milestones"]],widths=[.23,.32,.45])
        elif k=="seriesChart":
            self.para({"line":"Line chart","groupedBar":"Grouped bar chart","stackedBar":"Stacked bar chart"}[b["mode"]]+" / "+b["unit"],"bodyMedium",keep=True)
            self.table(["Category",*b["series"]],[[r["label"],*[str(v) for v in r["values"]]] for r in b["rows"]])
        elif k=="reportTable":self.table(b["headers"],b["rows"])
        else:require(False,"Unsupported editorial DOCX block: "+k)
        if b.get("note"):self.para(b["note"],"bodyItalic",self.caption,self.palette["muted"])

    def render(self,path):
        self.cover()
        for b in self.model["blocks"]:
            k=b["type"]
            if k in EDITORIAL_BLOCKS:self.dedicated(b)
            elif k=="heading":self.para(b["text"],"display" if b["level"]<3 else "bodyMedium",self.heading,style=f"Heading {b['level']}")
            elif k=="paragraph":self.para(b["text"])
            elif k=="list":
                for i,item in enumerate(b["items"],1):self.para(f"{i}. {item}" if b["ordered"] else item,style="Normal" if b["ordered"] else "List Bullet")
            elif k=="table":self.table(b["headers"],b["rows"])
            elif k=="callout":
                if b["variant"] in ("warning","critical"):
                    self.para(b["variant"].capitalize(),"bodyMedium",self.caption,self.palette["accent"],keep=True)
                self.card(b["title"],b["text"],dark=b["variant"]=="dark")
            elif k=="image":
                p=self.para(keep=True,center=True);self.picture(p,image_path(self.source,b["path"]),self.width,min(300,self.height*.55),b["alt"])
                self.para(b["caption"],"bodyItalic",self.caption,center=True)
            elif k=="chart":
                self.para(b["title"],"display",self.heading,style="Heading 2")
                self.table(["Category",b["unit"] or "Value"],[[v["label"],format(v["value"],"g")] for v in b["items"]])
            elif k=="pageBreak":self.new_page()
            else:require(False,"Unsupported DOCX block: "+k)
        self.d.save(path)


def render_editorial_docx(doc,style,source_root,style_root,path):
    WordLayout(doc,style,source_root,style_root).render(path)

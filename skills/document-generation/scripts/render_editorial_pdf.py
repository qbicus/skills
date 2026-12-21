"""Paginated private PDF flow; all source blocks preserve literal content."""
from pathlib import Path
from document_generation import require, safe_path
from input_model import image_path, EDITORIAL_BLOCKS
from editorial_pdf_primitives import PDF

class Layout:
    def __init__(self,doc,style,source_root,style_root):
        self.doc=doc; self.style=style; self.e=style["editorial"];self.palette=self.e["palette"]
        self.pdf=PDF(self.e,style_root); self.w,self.h=self.pdf.w,self.pdf.h
        self.source=source_root;self.assets={k:safe_path(style_root,v["path"]) for k,v in self.e["artwork"].items()}
        self.c=self.e["content"];f=self.c["field"]
        self.x,self.top,self.width,self.bottom=f["x"],f["y"],f["width"],f["y"]+f["height"]
        self.y=self.top;self.deck=self.e["layout"]=="deck";self.has_body=False
        self.gap=self.c["gap"];self.body=self.c["bodySize"];self.leading=self.c["bodyLineHeight"]
        self.frame=self.e["frame"]
        if doc.get("brandName"):require(doc["brandName"]==self.frame["brandName"],"Document brand conflicts with private template")

    def wrap(self,text,role,size,width,tracking=0):
        lines=[]
        for paragraph in text.replace("\r\n","\n").replace("\r","\n").split("\n"):
            line=""
            for word in paragraph.split():
                trial=f"{line} {word}" if line else word
                if self.pdf.width(trial,role,size,tracking)<=width:line=trial;continue
                if line:lines.append(line);line=""
                if self.pdf.width(word,role,size,tracking)<=width:line=word;continue
                # A URL or identifier can be broken across lines without losing characters.
                chunk=""
                for ch in word:
                    if chunk and self.pdf.width(chunk+ch,role,size,tracking)>width:
                        lines.append(chunk);chunk=""
                    require(self.pdf.width(ch,role,size,tracking)<=width,"Glyph cannot fit editorial field")
                    chunk+=ch
                line=chunk
            lines.append(line)
        return lines

    def draw(self,text,role,size,x,y,w,fill=None,align="left",tracking=0,gradient=False):
        self.pdf.text(text,role,size,x,y,w,fill or self.palette["ink"],align,tracking,gradient)

    def surface(self,kind):
        p=self.palette;i=self.e["panel"]["inset"]
        self.pdf.new(p["statement"] if kind=="dark" else p["paper"] if kind=="cover" else p["panel"])
        if kind!="dark":self.pdf.rect(i,i,self.w-2*i,self.h-2*i,p["panel"] if kind=="cover" else p["paper"],self.e["panel"]["radius"])

    def art(self,role,x,y,size):
        self.pdf.image(self.assets[role],x,y,size["width"],size["height"])

    def centered_art(self,role,y,size):
        self.art(role,(self.w-size["width"])/2,y,size)

    def page(self,kind="light"):
        self.surface(kind)
        ink=self.palette["statementInk"] if kind=="dark" else self.palette["ink"]
        f=self.frame;i=f["inset"];s=f["headerSize"];fs=f["footerSize"]
        logo=f["outlineSize"];available=self.w-2*i-logo["width"]-20
        self.draw(f["brandName"],"bodyMedium",s,i,i+s,available,ink)
        header=" / ".join(x for x in (self.doc.get("documentLabel"),self.doc.get("classification")) if x)
        if header:self.draw(header,"bodyLight",s,i,i+s*2.2,available,ink)
        self.art("outline",self.w-i-logo["width"],i,logo)
        social="   ".join(f["social"]); copyright=f["copyright"]
        if self.doc.get("classification","").casefold()=="confidential" and f["confidentialLabel"] not in copyright:
            copyright=f["confidentialLabel"]+" "+copyright
        # The approved portrait has a two-line footer, the deck one line.
        if self.deck:
            left=self.pdf.width(social,"bodyLight",fs)
            self.draw(social,"bodyLight",fs,i,self.h-i-fs/2,left+1,ink)
            self.draw(copyright,"bodyLight",fs,i+left+20,self.h-i-fs/2,self.w-2*i-left-20,ink,align="right")
        else:
            self.draw(social,"bodyLight",fs,i,self.h-i-34,self.w-2*i,ink)
            self.draw(copyright,"bodyLight",fs,i,self.h-i-4,self.w-2*i-80,ink)
            if f["pageNumbers"]:self.draw(str(len(self.pdf.pages)),"bodyMedium",fs,self.w-i-70,self.h-i-4,70,ink,align="right")
        # A supplied footer label is retained if distinct; use the remaining
        # band above the standard footer and explicitly fail if it cannot fit.
        foot=self.doc.get("footerText")
        if foot and foot not in (f["brandName"],copyright,social):
            y=(self.h-i-fs*2.5) if self.deck else (self.h-i-64)
            require(y>self.bottom+fs/2,"Footer text would overlap body")
            self.draw(foot,"bodyLight",fs,i,y,self.w-2*i,ink)
        self.pdf.mark_furniture()
        self.y=self.top;self.has_body=False;self.has_section=False

    def ensure(self,height):
        require(height<=self.bottom-self.top+.01,"Editorial block too tall for one page; split the block")
        if self.y+height>self.bottom+.01:self.page()
        self.has_body=True

    def lines(self,lines,role,size,leading,x,width,fill=None,align="left"):
        for line in lines:
            self.ensure(leading)
            self.draw(line,role,size,x,self.y+size*.87,width,fill,align)
            self.y+=leading

    def para(self,text,role="bodyLight",size=None,leading=None,x=None,width=None,fill=None,after=None):
        size=size or self.body;leading=leading or self.leading;x=self.x if x is None else x;width=self.width if width is None else width
        self.lines(self.wrap(text,role,size,width),role,size,leading,x,width,fill)
        self.y+=self.gap if after is None else after

    def heading(self,text,level=1):
        size=self.c["headingSize"] if level<3 else self.body
        leading=size*1.25;role="display" if level<3 else "bodyMedium"
        lines=self.wrap(text,role,size,self.width)
        # Keep the heading with the first line of following content where possible.
        self.ensure(leading*len(lines)+self.leading)
        self.lines(lines,role,size,leading,self.x,self.width)
        self.y+=self.gap*.6

    def confidential_mark(self):
        if self.doc.get("peopleDocument"):
            f=self.frame
            self.draw(f["confidentialLabel"],"bodyMedium",f["headerSize"],f["inset"],f["inset"]+f["headerSize"],self.width,self.palette["muted"])

    def user_art(self,art,x,y,w,h,fit="contain"):
        path=image_path(self.source,art["path"])
        self.pdf.image(path,x,y,w,h,fit,(art.get("focalX",.5),art.get("focalY",.5)))

    def cover(self):
        e=self.e["cover"];self.surface("cover")
        art=self.doc.get("coverArtwork")
        if art:
            size=260 if art["kind"]=="headshot" else 317
            top=min(self.h*e["outlineTopFraction"],self.h*e["eyebrowBaselineFraction"]-size-2*e["eyebrowSize"])
            require(top>self.frame["inset"],"Cover artwork overlaps header")
            self.user_art(art,(self.w-size)/2,top,size,size,"circle" if art["kind"]=="headshot" else "contain")
        else:self.centered_art("outline",self.h*e["outlineTopFraction"],e["outlineSize"])
        self.confidential_mark()
        self.centered_art("creative",self.h-e["creativeBottomOffset"],e["creativeSize"])
        self.centered_art("wordmark",self.h-e["wordmarkBottomOffset"],e["wordmarkSize"])
        self.pdf.mark_furniture()
        label=self.doc.get("documentLabel")
        if label:self.draw(label,"bodyMedium",e["eyebrowSize"],self.x,self.h*e["eyebrowBaselineFraction"],self.width,align="center")
        title=self.doc["title"];size=e["titleSize"]
        lines=self.wrap(title,"display",size,self.width,e["titleTracking"])
        y=self.h*e["titleBaselineFraction"];limit=self.h*e["subtitleBaselineFraction"]-e["subtitleSize"]
        require(y+(len(lines)-1)*e["titleLineHeight"]<=limit,"Editorial cover title too long; shorten or use a coverless document")
        for text in lines:
            self.draw(text,"display",size,self.x,y,self.width,align="center",tracking=e["titleTracking"],gradient=True);y+=e["titleLineHeight"]
        if self.doc.get("subtitle"):
            lines=self.wrap(self.doc["subtitle"],"bodyLight",e["subtitleSize"],self.width)
            y=self.h*e["subtitleBaselineFraction"];leading=e["subtitleSize"]*1.3
            require(y+(len(lines)-1)*leading<self.h-e["creativeBottomOffset"]-20,"Editorial cover subtitle too long")
            for text in lines:self.draw(text,"bodyLight",e["subtitleSize"],self.x,y,self.width,align="center");y+=leading

    def title(self):
        size=self.c["titleSize"];lines=self.wrap(self.doc["title"],"display",size,self.width);leading=size*1.15
        # Fixed kicker and title geometry for short titles; long titles flow.
        label=self.doc.get("documentLabel")
        if label:self.draw(label,"bodyMedium",self.c["kickerSize"],self.x,self.c["kickerY"],self.width,self.palette["accent"])
        y=self.c["titleY"]
        for line in lines:
            require(y<self.bottom,"Editorial title too long")
            self.draw(line,"display",size,self.x,y,self.width);y+=leading
        self.has_body=True;self.y=max(self.top,y-size*.25)
        if self.doc.get("subtitle"):self.para(self.doc["subtitle"],"displayItalic",self.c["headingSize"],self.c["headingSize"]*1.3)

    def card(self,title,text,variant="info"):
        p=self.palette;pad=self.c["cardPadding"];width=self.width-2*pad
        role="bodyMedium";ts=self.body
        titles=self.wrap(title,role,ts,width);body=self.wrap(text,"bodyLight",self.body,width)
        height=2*pad+len(titles)*self.leading+len(body)*self.leading
        # Large callouts still flow: split them into bounded text panels.
        if height>self.bottom-self.top:
            self.heading(title,3);self.para(text);return
        self.ensure(height)
        dark=variant=="dark";fill=p["statement"] if dark else p["partial"] if variant in ("warning","critical") else p["card"]
        self.pdf.rect(self.x,self.y,self.width,height,fill,self.c["cardRadius"])
        y=self.y+pad
        for line in titles:
            self.draw(line,role,ts,self.x+pad,y+ts*.87,width,p["statementInk"] if dark else p["accent"]);y+=self.leading
        for line in body:
            self.draw(line,"bodyLight",self.body,self.x+pad,y+self.body*.87,width,p["statementInk"] if dark else p["ink"]);y+=self.leading
        self.y+=height+self.gap

    def table(self,headers,rows):
        # Repeat headers after each page break. Keep individual rows intact so
        # extraction preserves row/cell order instead of interleaving fragments.
        col=self.width/len(headers);pad=min(15,col*.09);ts=self.c["tableSize"];hs=self.c["tableHeaderSize"]
        def prepare(cells,role,size):
            lines=[self.wrap(cell,role,size,col-2*pad) for cell in cells]
            lead=size*1.3;return lines,lead,max(map(len,lines))*lead+2*pad
        head,hl,hh=prepare(headers,"bodyMedium",hs)
        def paint(lines,lead,height,role,size,fill):
            self.ensure(height)
            for i,cell in enumerate(lines):
                for j,line in enumerate(cell):self.draw(line,role,size,self.x+i*col+pad,self.y+pad+size*.87+j*lead,col-2*pad,fill)
            self.y+=height;self.pdf.line(self.x,self.y,self.x+self.width,self.y,self.palette["rule"])
        first=True
        for row in rows:
            lines,lead,rh=prepare(row,"bodyLight",ts)
            require(hh+rh<=self.bottom-self.top,"Editorial table row exceeds a page; split the row")
            if first or self.y+rh>self.bottom:
                if self.y+hh+rh>self.bottom:self.page()
                paint(head,hl,hh,"bodyMedium",hs,self.palette["accent"]);first=False
            paint(lines,lead,rh,"bodyLight",ts,self.palette["ink"])
        self.y+=self.gap

    def image(self,b):
        path=image_path(self.source,b["path"])
        from PIL import Image
        with Image.open(path) as im:iw,ih=im.size
        height=min(self.width*ih/iw,(self.bottom-self.top)*.52)
        self.ensure(height+self.leading)
        self.pdf.image(path,self.x,self.y,self.width,height)
        self.y+=height+self.gap*.4
        self.para(b["caption"],size=self.c["captionSize"],leading=self.c["captionSize"]*1.4)

    def chart(self,b):
        self.heading(b["title"],2)
        maximum=max(item["value"] for item in b["items"]) or 1
        if b["unit"]=="%" and maximum<=100:maximum=100
        for item in b["items"]:
            text=f"{item['label']}: {item['value']:g} {b['unit']}"
            lines=self.wrap(text,"bodyLight",self.body,self.width)
            self.ensure(len(lines)*self.leading+24)
            self.lines(lines,"bodyLight",self.body,self.leading,self.x,self.width)
            self.pdf.rect(self.x,self.y,self.width,12,self.palette["card"],6)
            value=item["value"]/maximum*self.width
            if value:self.pdf.rect(self.x,self.y,value,12,self.palette["accent"],6)
            self.y+=24
        self.y+=self.gap

    def drop_empty_page(self):
        # The flow engine creates a continuation eagerly; replace it rather
        # than leaving a blank sheet before or after a dedicated page.
        if not self.has_body and len(self.pdf.pages)>1:
            self.pdf.pages.pop();del self.pdf.writer.pages[-1]

    def fixed_lines(self,lines,role,size,leading,x,y,width,fill=None,align="left",tracking=0,gradient=False):
        for line in lines:
            self.draw(line,role,size,x,y,width,fill,align,tracking,gradient)
            y+=leading

    def dedicated(self,block):
        from render_editorial_pages import render_page
        self.drop_empty_page()
        render_page(self,block)
        self.has_body=True
        self.page()

    def run(self,path):
        if self.doc.get("cover",self.style["cover"]["enabled"]): self.cover();self.page()
        else:self.page();self.title()
        for key,value in self.doc.get("metadata",{}).items():self.para(f"{key}: {value}",after=self.gap*.35)
        for card in self.doc.get("coverCards",[]):self.card(card["title"],card["text"])
        for block in self.doc["blocks"]:
            k=block["type"]
            if k=="heading":
                if self.deck and block["level"]==1 and self.has_section:self.page()
                self.heading(block["text"],block["level"])
                if block["level"]==1:self.has_section=True
            elif k=="paragraph":self.para(block["text"])
            elif k=="list":
                for i,text in enumerate(block["items"],1):
                    self.para((f"{i}. " if block["ordered"] else "• ")+text,after=self.gap*.35)
                self.y+=self.gap*.65
            elif k=="table":self.table(block["headers"],block["rows"])
            elif k=="callout":self.card(block["title"],block["text"],block["variant"])
            elif k=="image":self.image(block)
            elif k=="chart":self.chart(block)
            elif k in EDITORIAL_BLOCKS:self.dedicated(block)
            elif k=="pageBreak":
                if self.has_body:self.page()
            else:require(False,f"Unsupported editorial block: {k}")
        # Ignore a final explicit page break instead of producing an empty page.
        self.drop_empty_page()
        self.pdf.write(path,self.doc["title"])

def render_editorial_pdf(doc,style,source_root,style_root,path):
    Layout(doc,style,source_root,style_root).run(path)

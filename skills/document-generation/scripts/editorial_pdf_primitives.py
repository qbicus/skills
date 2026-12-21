"""Small PDF drawing layer using pypdf, Pillow and fontTools.

Reference coordinates have a top-left origin. PDF text uses explicitly mapped
CID TrueType subsets; a separate CID per Unicode character preserves extraction
even when characters share a glyph. No system font or alternate rendering engine.
"""
from io import BytesIO
from pathlib import Path
import hashlib
import struct

from fontTools import subset
from fontTools.ttLib import TTFont
from PIL import Image
from pypdf import PdfWriter
from pypdf.generic import (ArrayObject, BooleanObject, DecodedStreamObject,
                           DictionaryObject, FloatObject, NameObject, NumberObject)
from document_generation import require, safe_path
from editorial_style import validate_text_coverage


def n(value):
    return f"{value:.5f}".rstrip("0").rstrip(".") or "0"


def rgb(value):
    return [int(value[i:i+2],16)/255 for i in (1,3,5)]


def color(value):
    return " ".join(n(x) for x in rgb(value))


def obj(**values):
    return DictionaryObject({NameObject("/"+k): v for k,v in values.items()})


def name(value):
    return NameObject("/"+value)


def arr(values):
    return ArrayObject([FloatObject(x) if isinstance(x,float) else NumberObject(x) for x in values])


def stream(writer,data,**attrs):
    result=DecodedStreamObject()
    result.set_data(data)
    result.update(obj(**attrs))
    return writer._add_object(result.flate_encode())


class Face:
    def __init__(self,path,role,resource):
        self.path,self.role,self.resource=path,role,resource
        self.font=TTFont(path)
        self.cmap=self.font.getBestCmap()
        self.coverage=frozenset(c for c,g in self.cmap.items() if g!=".notdef")
        self.units=self.font["head"].unitsPerEm
        self.cid={}
        self.metrics=self.font["hmtx"].metrics

    def close(self):
        self.font.close()

    def widths(self,text):
        validate_text_coverage({self.role:self.coverage},{self.role:[text]})
        return [round(1000*self.metrics[self.cmap[ord(c)]][0]/self.units) for c in text]

    def width(self,text,size,tracking=0):
        return sum(self.widths(text))*size/1000+max(0,len(text)-1)*tracking

    def encode(self,text):
        self.widths(text)
        for c in text:
            self.cid.setdefault(ord(c),len(self.cid)+1)
        require(len(self.cid)<65536,"Too many distinct characters for one editorial face")
        return "".join(f"{self.cid[ord(c)]:04X}" for c in text)

    def embed(self,writer):
        # Only embed glyphs actually used. Retain original glyph IDs, and map
        # CIDs explicitly to subset GIDs (not Unicode codepoints).
        codes=sorted(self.cid,key=self.cid.get)
        if not codes:return None
        options=subset.Options()
        options.retain_gids=True
        options.glyph_names=True
        sub=subset.Subsetter(options=options)
        sub.populate(unicodes=codes)
        with TTFont(self.path) as font:
            sub.subset(font)
            mapping=bytearray(b"\0\0")
            for c in codes:mapping.extend(struct.pack(">H",font.getGlyphID(self.cmap[c])))
            data=BytesIO();font.save(data)
        fontdata=data.getvalue()
        tag="".join(chr(65+x%26) for x in hashlib.sha256(fontdata).digest()[:6])
        ps=self.font["name"].getDebugName(6)
        fontname=name(tag+"+"+ps)
        head=self.font["head"]; hhea=self.font["hhea"]; os2=self.font["OS/2"]
        em=lambda v:round(v*1000/self.units)
        descriptor=obj(Type=name("FontDescriptor"),FontName=fontname,Flags=NumberObject(4+(64 if self.font["post"].italicAngle else 0)),
                       FontBBox=arr([em(head.xMin),em(head.yMin),em(head.xMax),em(head.yMax)]),
                       ItalicAngle=FloatObject(self.font["post"].italicAngle),Ascent=NumberObject(em(hhea.ascent)),
                       Descent=NumberObject(em(hhea.descent)),CapHeight=NumberObject(em(getattr(os2,"sCapHeight",hhea.ascent))),
                       StemV=NumberObject(80),FontFile2=stream(writer,fontdata,Length1=NumberObject(len(fontdata))))
        from pypdf.generic import TextStringObject
        cidfont=obj(Type=name("Font"),Subtype=name("CIDFontType2"),BaseFont=fontname,
                    CIDSystemInfo=obj(Registry=TextStringObject("Adobe"),Ordering=TextStringObject("Identity"),Supplement=NumberObject(0)),
                    FontDescriptor=writer._add_object(descriptor),CIDToGIDMap=stream(writer,bytes(mapping)),
                    DW=NumberObject(1000),W=ArrayObject([NumberObject(1),arr(self.widths("".join(chr(c) for c in codes)))]))
        lines=["/CIDInit /ProcSet findresource begin","12 dict begin","begincmap",
               "/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def",
               "/CMapName /EditorialUnicode def","/CMapType 2 def",
               "1 begincodespacerange","<0000> <FFFF>","endcodespacerange"]
        for start in range(0,len(codes),100):
            group=codes[start:start+100];lines.append(f"{len(group)} beginbfchar")
            lines.extend(f"<{self.cid[c]:04X}> <{chr(c).encode('utf-16-be').hex().upper()}>" for c in group)
            lines.append("endbfchar")
        lines+=["endcmap","CMapName currentdict /CMap defineresource pop","end","end"]
        return writer._add_object(obj(Type=name("Font"),Subtype=name("Type0"),BaseFont=fontname,
            Encoding=name("Identity-H"),DescendantFonts=ArrayObject([writer._add_object(cidfont)]),
            ToUnicode=stream(writer,"\n".join(lines).encode("ascii"))))


class PDF:
    def __init__(self,editorial,root):
        self.e=editorial
        self.w,self.h=editorial["canvas"]["width"],editorial["canvas"]["height"]
        mm=72/25.4
        self.pw,self.ph=(297*mm,210*mm) if self.w>self.h else (210*mm,297*mm)
        self.s=min(self.pw/self.w,self.ph/self.h)
        self.dx=(self.pw-self.w*self.s)/2;self.dy=(self.ph-self.h*self.s)/2
        self.writer=PdfWriter()
        self.faces={role:Face(safe_path(root,entry["path"]),role,f"F{i}") for i,(role,entry) in enumerate(editorial["fonts"].items(),1)}
        self.images={}
        self.shadings={}
        self.pages=[]
        self.page=None

    def mark_furniture(self):
        self.pages[-1][2]=len(self.commands)

    def point(self,x,y):
        return n(self.dx+x*self.s)+" "+n(self.ph-self.dy-y*self.s)

    def new(self,background):
        self.page=self.writer.add_blank_page(self.pw,self.ph)
        self.commands=[f"{color(background)} rg 0 0 {n(self.pw)} {n(self.ph)} re f"]
        self.pages.append([self.page,self.commands,0])

    def rect(self,x,y,w,h,fill,radius=0):
        require(x>=-.01 and y>=-.01 and x+w<=self.w+.01 and y+h<=self.h+.01 and min(w,h)>=0,"Editorial rectangle outside canvas")
        r=min(radius,w/2,h/2)
        if not r:
            self.commands.append(f"{color(fill)} rg {self.point(x,y+h)} {n(w*self.s)} {n(h*self.s)} re f")
            return
        a=.5522847498*r
        p=self.point
        self.commands.append(f"{color(fill)} rg {p(x+r,y)} m {p(x+w-r,y)} l "
          f"{p(x+w-r+a,y)} {p(x+w,y+r-a)} {p(x+w,y+r)} c {p(x+w,y+h-r)} l "
          f"{p(x+w,y+h-r+a)} {p(x+w-r+a,y+h)} {p(x+w-r,y+h)} c {p(x+r,y+h)} l "
          f"{p(x+r-a,y+h)} {p(x,y+h-r+a)} {p(x,y+h-r)} c {p(x,y+r)} l "
          f"{p(x,y+r-a)} {p(x+r-a,y)} {p(x+r,y)} c h f")

    def line(self,x,y,x2,y2,stroke,width=1):
        self.commands.append(f"{color(stroke)} RG {n(width*self.s)} w {self.point(x,y)} m {self.point(x2,y2)} l S")

    def polygon(self,points,fill=None,stroke=None,width=1):
        """Draw a closed vector path; bounded point coordinates prevent spill."""
        require(len(points)>=3 and all(0<=x<=self.w and 0<=y<=self.h for x,y in points),"Editorial polygon outside canvas")
        require(fill or stroke,"Polygon requires fill or stroke")
        commands=[]
        if fill:commands.append(f"{color(fill)} rg")
        if stroke:commands.append(f"{color(stroke)} RG {n(width*self.s)} w")
        commands.append(self.point(*points[0])+" m")
        commands.extend(self.point(*point)+" l" for point in points[1:])
        commands.append("h "+("B" if fill and stroke else "f" if fill else "S"))
        self.commands.append(" ".join(commands))

    def image(self,path,x,y,w,h,fit="contain",focal=(.5,.5)):
        """Embed only rendered pixels for cropped art, never a hidden full original."""
        from PIL import ImageOps,ImageDraw,ImageChops
        path=Path(path)
        key=(path,fit,tuple(focal),round(w,3),round(h,3)) if fit!="contain" else path
        if key not in self.images:
            with Image.open(path) as source:
                im=ImageOps.exif_transpose(source).convert("RGBA") if fit!="contain" else source.convert("RGBA")
                if fit!="contain":
                    require(fit in ("crop","circle"),"Invalid image fit")
                    # Bound raster size, retain adequate print resolution, and strip
                    # source metadata and off-crop pixels from the PDF image object.
                    factor=min(2,1800/max(w,h));target=(max(1,round(w*factor)),max(1,round(h*factor)))
                    im=ImageOps.fit(im,target,method=Image.Resampling.LANCZOS,centering=focal)
                    if fit=="circle":
                        mask=Image.new("L",target,0);ImageDraw.Draw(mask).ellipse((0,0,target[0]-1,target[1]-1),fill=255)
                        im.putalpha(ImageChops.multiply(im.getchannel("A"),mask))
                    # Discard RGB values under fully transparent pixels as well.
                    alpha_channel=im.getchannel("A")
                    rgb_image=Image.composite(im.convert("RGB"),Image.new("RGB",im.size),alpha_channel.point(lambda a:255 if a else 0))
                    im=rgb_image.convert("RGBA");im.putalpha(alpha_channel)
                iw,ih=im.size
                alpha=stream(self.writer,im.getchannel("A").tobytes(),Type=name("XObject"),Subtype=name("Image"),
                             Width=NumberObject(iw),Height=NumberObject(ih),ColorSpace=name("DeviceGray"),BitsPerComponent=NumberObject(8))
                resource=f"I{len(self.images)+1}"
                ref=stream(self.writer,im.convert("RGB").tobytes(),Type=name("XObject"),Subtype=name("Image"),
                           Width=NumberObject(iw),Height=NumberObject(ih),ColorSpace=name("DeviceRGB"),BitsPerComponent=NumberObject(8),SMask=alpha)
            self.images[key]=(resource,ref,iw,ih)
        resource,_,iw,ih=self.images[key]
        k=min(w/iw,h/ih);aw,ah=iw*k,ih*k
        x+=(w-aw)/2;y+=(h-ah)/2
        require(x>=0 and y>=0 and x+aw<=self.w+.01 and y+ah<=self.h+.01,"Editorial image outside canvas")
        self.commands.append(f"q {n(aw*self.s)} 0 0 {n(ah*self.s)} {self.point(x,y+ah)} cm /{resource} Do Q")

    def width(self,text,role,size,tracking=0):
        return self.faces[role].width(text,size,tracking)

    def gradient(self,x,w):
        stops=self.e["gradient"];funcs=[]
        for a,b in zip(stops,stops[1:]):
            funcs.append(obj(FunctionType=NumberObject(2),Domain=arr([0,1]),C0=arr(rgb(a["color"])),C1=arr(rgb(b["color"])),N=NumberObject(1)))
        function=obj(FunctionType=NumberObject(3),Domain=arr([0,1]),Functions=ArrayObject(funcs),
                     Bounds=arr([float(t["at"]) for t in stops[1:-1]]),Encode=arr([0,1]*(len(stops)-1)))
        key=f"G{len(self.shadings)+1}"
        self.shadings[key]=self.writer._add_object(obj(ShadingType=NumberObject(2),ColorSpace=name("DeviceRGB"),
            Coords=arr([self.dx+x*self.s,0,self.dx+(x+w)*self.s,0]),Function=function,
            Extend=ArrayObject([BooleanObject(True),BooleanObject(True)])))
        return key

    def text(self,text,role,size,x,y,w,fill,align="left",tracking=0,gradient=False):
        if not text:return
        face=self.faces[role]
        tw=face.width(text,size,tracking)
        require(tw<=w+.01,"Editorial text exceeds its field")
        if align=="center": x+=(w-tw)/2
        elif align=="right": x+=w-tw
        require(x>=0 and x+tw<=self.w+.01 and 0<y<self.h,"Editorial text outside canvas")
        encoded=face.encode(text)
        render="7 Tr" if gradient else "0 Tr"
        command=f"q {color(fill)} rg BT /{face.resource} {n(size*self.s)} Tf {n(tracking*self.s)} Tc {render} 1 0 0 1 {self.point(x,y)} Tm <{encoded}> Tj ET"
        if gradient:command+=f" /{self.gradient(x,max(tw,1))} sh"
        self.commands.append(command+" Q")

    def write(self,path,title):
        fonts=DictionaryObject()
        try:
            for face in self.faces.values():
                ref=face.embed(self.writer)
                if ref:fonts[name(face.resource)]=ref
            resources=obj(Font=fonts,XObject=DictionaryObject({name(k):ref for k,ref,_,_ in self.images.values()}),
                          Shading=DictionaryObject({name(k):ref for k,ref in self.shadings.items()}))
            rr=self.writer._add_object(resources)
            for page,commands,cut in self.pages:
                page[name("Resources")]=rr
                page[name("Contents")]=ArrayObject([stream(self.writer,"\n".join(commands[:cut]).encode("ascii")),stream(self.writer,"\n".join(commands[cut:]).encode("ascii"))])
            self.writer.add_metadata({"/Title":title})
            with open(path,"wb") as file:self.writer.write(file)
        finally:
            for face in self.faces.values():face.close()

"""Derive visual measurements only; hash-keyed cache never stores reference text or fonts."""
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import pdfplumber
from document_generation import require, strict_json
from input_model import validate_style

CACHE_VERSION=2
EXTRACTOR_VERSION="1.1"


def sha(path):
    digest=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):digest.update(chunk)
    return digest.hexdigest()


def color(value):
    if isinstance(value,(tuple,list)) and len(value)==3 and all(isinstance(v,(float,int)) and 0<=v<=1 for v in value):
        return "#"+"".join(f"{round(v*255):02X}" for v in value)
    if isinstance(value,(float,int)) and 0<=value<=1:return "#"+f"{round(value*255):02X}"*3
    return None


def extract(source,standard):
    style=deepcopy(standard);style.update(id="reference",name="Derived visual reference")
    with pdfplumber.open(source) as pdf:
        require(bool(pdf.pages),"Empty PDF")
        page=pdf.pages[1] if len(pdf.pages)>1 else pdf.pages[0]
        # Limit measurements to representative content pages, never return text.
        w,h=page.width,page.height
        style["page"]["size"]="A4" if abs(min(w,h)-595)<=abs(min(w,h)-612) else "Letter"
        style["page"]["orientation"]="landscape" if w>h else "portrait"
        chars=[ch for p in pdf.pages[:5] for ch in p.chars if ch.get("size",0)>=7 and ch.get("size",0)<=60]
        if chars:
            freq=Counter(round(ch["size"],1) for ch in chars)
            body=freq.most_common(1)[0][0]
            sizes=sorted(v for v,n in freq.items() if v>body*1.15 and n>=10)
            t=style["typography"];t["bodyPt"]=max(8,min(16,body))
            if sizes:t["heading1Pt"]=max(12,min(32,sizes[-1]));t["heading2Pt"]=max(10,min(t["heading1Pt"],sizes[0]))
            font=Counter(ch["fontname"].split("+")[-1] for ch in chars if abs(ch["size"]-body)<1).most_common()
            if font:
                name=font[0][0]
                # PDF PostScript font name may not map to installed family; fallback disclosed by resolver.
                t["bodyFonts"]=[name]+[x for x in t["bodyFonts"] if x!=name]
            dark=Counter(color(ch.get("non_stroking_color")) for ch in chars)
            for value,_ in dark.most_common():
                if value and sum(int(value[i:i+2],16) for i in (1,3,5))<450:
                    style["colors"]["text"]=value;break
            content=[ch for ch in page.chars if 30<ch["top"]<h-30]
            if content:
                left=min(ch["x0"] for ch in content)*25.4/72
                right=(w-max(ch["x1"] for ch in content))*25.4/72
                for key,val in (("left",left),("right",right)):
                    style["page"]["marginsMm"][key]=round(max(10,min(35,val)),1)
        # Coloured rules/rectangles supply candidate accents. Never reuse images automatically.
        accents=Counter(color(rect.get("non_stroking_color")) for rect in page.rects)
        for value,_ in accents.most_common():
            if value:
                rgb=[int(value[i:i+2],16) for i in (1,3,5)]
                if max(rgb)-min(rgb)>45 and 50<sum(rgb)/3<195:
                    style["colors"]["accent"]=value;style["tables"]["headerRuleColor"]=value;break
    style["logo"]["enabled"]=False
    style["notes"]="Approximate visual extraction; no source text or logo copied. Review against original."
    return style


def inspect_reference(source,cache_root,standard,legacy_cache=None):
    source=source.resolve(strict=True)
    require(source.is_file(),"Reference PDF missing")
    digest=sha(source)
    style_digest=lambda value: hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    baseline_digest=style_digest(standard)
    key=hashlib.sha256(str(source).encode()).hexdigest()[:24]
    cache_root.mkdir(parents=True,exist_ok=True)
    path=cache_root/(key+".json")
    if path.is_file():
        try:
            cached=strict_json(path)
            if (cached.get("schemaVersion")==CACHE_VERSION and cached.get("extractorVersion")==EXTRACTOR_VERSION
                and cached.get("sourceSha256")==digest and cached.get("sourcePdf")==str(source)
                and cached.get("pdfplumberVersion")==pdfplumber.__version__
                and cached.get("baselineStyleSha256")==baseline_digest
                and cached.get("styleSha256")==style_digest(cached.get("style"))):
                style=validate_style(cached["style"],cache_root,standard)
                require(not style["logo"]["enabled"],"Derived cache cannot automatically reuse logos")
                return {"style":style,"cachePath":str(path),"cacheHit":True,"sourcePdf":str(source)}
        except (ValueError,OSError,KeyError):pass
    style=None
    if legacy_cache and legacy_cache.is_file():
        try:
            old=strict_json(legacy_cache)
            if old.get("schemaVersion")==1 and old.get("sourceSha256")==digest and Path(old["sourcePdf"]).resolve()==source:
                candidate=validate_style(old["style"],legacy_cache.parent,standard)
                # Legacy asset caches lack verified hashes; re-derive instead of trusting their artwork.
                if not candidate["logo"]["enabled"]:style=candidate
        except (ValueError,OSError,KeyError,TypeError):pass
    if style is None:style=validate_style(extract(source,standard),cache_root,standard)
    require(sha(source)==digest,"Reference changed during extraction")
    record={"schemaVersion":CACHE_VERSION,"extractorVersion":EXTRACTOR_VERSION,"pdfplumberVersion":pdfplumber.__version__,
            "sourcePdf":str(source),"sourceSha256":digest,"baselineStyleSha256":baseline_digest,
            "styleSha256":style_digest(style),"style":style}
    with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",dir=cache_root,delete=False) as f:
        temp=Path(f.name);json.dump(record,f,indent=2)
    try:temp.replace(path)
    finally:temp.unlink(missing_ok=True)
    return {"style":style,"cachePath":str(path),"cacheHit":False,"sourcePdf":str(source)}

"""Orchestration and verification of requested output formats."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import tempfile
import zipfile
from document_generation import require, load_template, resolve_template, strict_json

DEPENDENCIES=("reportlab","docx","pypdf","pdfplumber","jsonschema","PIL","fontTools")


def doctor():
    return {"dependencies":{m:importlib.util.find_spec(m) is not None for m in DEPENDENCIES},
            "visualTools":{m:shutil.which(m) is not None for m in ("pdftoppm","soffice","fc-match")},
            "installHint":"Install scripts/requirements.txt into a dedicated Python environment, not the global environment."}


def preflight():
    missing=[m for m,found in doctor()["dependencies"].items() if not found]
    require(not missing,"Missing rendering dependencies: "+", ".join(missing)+"; see doctor/requirements.txt")


def resolve_style(args,root):
    from input_model import validate_style
    from reference_pdf import inspect_reference
    standard=load_template(root,"standard")["style"]
    if args.style:
        path=args.style.resolve(strict=True)
        return validate_style(strict_json(path),path.parent,standard),path.parent,"explicit-style",[],{"stylePath":str(path)}
    reference=args.reference
    legacy_cache=None
    reference_scope=None
    project=args.project_root.resolve() if args.project_root else None
    home=args.framework_root.resolve() if args.framework_root else root.parents[1]
    if not reference and not args.template:
        # Keep legacy executive-summary paths ahead of shared paths.
        search=[]
        if args.profile=="executive-summary":
            if project:search.append((project/".ai/templates/executive-summary/reference.pdf",project/".ai/cache/executive-summary/style-cache.json","project"))
            search.append((home/"templates/executive-summary/reference.pdf",home/"cache/executive-summary/style-cache.json","global"))
        if project:search.append((project/".ai/templates/document-generation/reference.pdf",None,"project"))
        search.append((home/"templates/document-generation/reference.pdf",None,"global"))
        for candidate,cache,scope in search:
            # Broken configured reference paths must surface instead of choosing another brand.
            if candidate.exists() or candidate.is_symlink():
                reference=candidate;legacy_cache=cache;reference_scope=scope;break
    if reference:
        # Preserve project/global cache scope for discovered references. Explicit references use
        # the caller's project cache when available unless an explicit cache directory is supplied.
        use_project=project is not None and reference_scope!="global"
        cache=args.cache_dir or (project/".ai/cache/document-generation" if use_project else home/"cache/document-generation")
        result=inspect_reference(reference,cache,standard,legacy_cache)
        return result["style"],cache,"reference-cache" if result["cacheHit"] else "reference",["Reference styling is approximate; visually compare to source."],{"referencePath":result["sourcePdf"],"cachePath":result["cachePath"]}
    selected=resolve_template(root,args.profile,args.template)
    path=Path(selected["stylePath"])
    return validate_style(selected["style"],path.parent,standard),path.parent,selected["source"],[],{"stylePath":str(path)}


def verify(path,doc,style):
    from input_model import display_items
    if path.suffix==".pdf":
        from pypdf import PdfReader
        pdf=PdfReader(path);require(len(pdf.pages)>0,"PDF has no pages")
        from render_pdf import labels
        pages=len(pdf.pages)
        parts=[]
        if "editorial" in style:
            from pypdf.generic import NameObject
            from copy import copy
            for page in pdf.pages:
                for ref in page["/Resources"]["/Font"].values():
                    font=ref.get_object()
                    require(font["/Subtype"]=="/Type0" and "/ToUnicode" in font,
                            "Editorial PDF contains a non-CID or unmapped font")
                    descendant=font["/DescendantFonts"][0].get_object()
                    require(descendant["/Subtype"]=="/CIDFontType2" and "/FontFile2" in descendant["/FontDescriptor"],
                            "Editorial PDF missing embedded TrueType data")
                # The renderer emits explicit furniture/body streams. Extract only
                # body, so page headers cannot interrupt a wrapped source item.
                streams=page["/Contents"]
                require(len(streams)==2,"Invalid editorial PDF content structure")
                body=copy(page)
                body[NameObject("/Contents")]=streams[1]
                parts.append(body.extract_text() or "")
            content="\n".join(parts)
        else:
            content=None
        if content is None:
            cover=doc.get("cover",style["cover"]["enabled"])
            for index,page in enumerate(pdf.pages,1):
                lines=(page.extract_text() or "").splitlines()
                if not (cover and index==1):
                    # Page furniture is emitted before body by ReportLab and page number after body.
                    # Remove only exact expected edge lines so a paragraph spanning pages stays contiguous.
                    prefix=[]
                    if style["header"]["enabled"]:
                        prefix += [labels(style["header"][k],doc,style) for k in ("left","right")]
                    if style["footer"]["enabled"]:prefix.append(labels(style["footer"]["left"],doc,style))
                    for label in (x for x in prefix if x):
                        if lines and lines[0].strip()==label:lines.pop(0)
                    if style["footer"]["enabled"] and style["footer"]["pageNumbers"]:
                        number=style["footer"]["pageNumberFormat"].format(page=index,pages=pages)
                        if lines and lines[-1].strip()==number:lines.pop()
                parts.append("\n".join(lines))
            content="\n".join(parts)
    else:
        from docx import Document
        with zipfile.ZipFile(path) as pack:require(pack.testzip() is None,"DOCX invalid ZIP integrity")
        d=Document(path)
        # Preserve XML body order across paragraphs and nested table cells.
        from docx.oxml.ns import qn
        paragraphs=d.element.body.iter(qn("w:p"))
        content="\n".join("".join(n.text or "" for n in p.iter(qn("w:t"))) for p in paragraphs)
        pages=None
    normalize=lambda s:re.sub(r"\s+","",s).replace("\u00ad","")
    text=normalize(content);cursor=0
    for value in display_items(doc):
        token=normalize(value)
        if not token:continue
        pos=text.find(token,cursor)
        require(pos>=0,f"Output content mismatch in {path.suffix} (expected item not found in order)")
        cursor=pos+len(token)
    return {"structural":"passed","pages":pages,"visual":"requires rendered-page inspection"}


def render(args,root):
    preflight()
    from input_model import load_document, image_path, EDITORIAL_BLOCKS
    from fonts import resolve_fonts
    from render_pdf import render_pdf
    from render_docx import render_docx
    source=args.input.resolve(strict=True)
    doc=load_document(source)
    # Executive summaries remain compact even if a selected corporate template has a cover.
    # An explicit JSON cover value still takes priority.
    if args.profile=="executive-summary":
        doc.setdefault("cover",False)
    style,style_root,origin,warnings,branding=resolve_style(args,root)
    editorial="editorial" in style
    require(editorial or not (doc.get("peopleDocument") or doc.get("coverArtwork") or any(b["type"] in EDITORIAL_BLOCKS for b in doc["blocks"])), "Dedicated editorial pages require an editorial template")
    # All documents in a case can compare the same normalized style and approved artwork.
    # This fingerprint excludes factual content and identifies changes even with the same template version.
    def branding_fingerprint():
        fp=hashlib.sha256(json.dumps(style,sort_keys=True,separators=(",",":")).encode("utf-8"))
        if editorial:
            from document_generation import validate_private
            require(validate_private(style_root,style["id"])==style,"Editorial template changed during rendering")
            fp.update((style_root/"manifest.json").read_bytes())
        elif style["logo"]["enabled"]:
            fp.update(image_path(style_root,style["logo"]["asset"]).read_bytes())
        return fp.hexdigest()
    style_fingerprint=branding_fingerprint()
    if editorial:
        from render_editorial_pdf import render_editorial_pdf
        fonts={role:(data["postScriptName"],) for role,data in style["editorial"]["fonts"].items()}
    else:
        fonts,substitutions=resolve_fonts(style)
        warnings.extend(substitutions)
    if editorial and args.format in ("docx","both"):
        from render_editorial_docx import font_families
        word_families=font_families(style["editorial"],style_root)
        warnings.append("Editorial DOCX is editable and reflowable: charts, diagrams, milestones and sliders use native data tables, covers and cards use simplified styling; PDF gradients, fixed geometry and page count are not guaranteed.")
        warnings.append("DOCX references approved font families without embedding them. Install the authorized font faces on the reader's device; Word may substitute unavailable fonts.")
    if doc.get("peopleDocument"):warnings.append("Confidential people document: content minimization and authorized restricted destination require operator review; this label is not encryption.")
    if any(b["type"]=="quotePage" for b in doc["blocks"]):warnings.append("Quotes use explicitly selected Cormorant Regular Italic; Light Italic is unavailable.")
    if args.input.suffix.lower()==".md":warnings.append("Supported Markdown blocks are parsed; inline markup remains literal.")
    if not editorial and args.format in ("docx","both") and doc.get("cover",style["cover"]["enabled"]):warnings.append("DOCX cover uses an editable shaded panel, not full-page PDF bleed.")
    if args.format in ("docx","both") and any(b["type"]=="chart" for b in doc["blocks"]):warnings.append("DOCX chart is an editable data table; PDF includes visual bars.")
    name=args.basename or source.stem
    require(bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,100}",name)) and not name.endswith("."),"Invalid output basename")
    output=args.output_dir.resolve();output.mkdir(parents=True,exist_ok=True)
    formats=["pdf","docx"] if args.format=="both" else [args.format]
    max_pages=getattr(args,"max_pdf_pages",None)
    if max_pages is not None:
        require(type(max_pages) is int and max_pages>0 and "pdf" in formats,
                "Maximum PDF page count must be positive and requires PDF output")
    for f in formats:require(not (output/(name+"."+f)).exists(),"Output file already exists; choose a fresh destination")
    results=[]
    # Stage and verify all requested outputs before publishing any to the output directory.
    with tempfile.TemporaryDirectory(prefix=".render-",dir=output) as temp:
        for f in formats:
            path=Path(temp)/(name+"."+f)
            if editorial:
                if f=="pdf":render_editorial_pdf(doc,style,source.parent,style_root,path)
                else:
                    from render_editorial_docx import render_editorial_docx
                    render_editorial_docx(doc,style,source.parent,style_root,path)
            else:
                (render_pdf if f=="pdf" else render_docx)(doc,style,source.parent,style_root,path,fonts)
            validation=verify(path,doc,style)
            if f=="pdf" and max_pages is not None:
                require(validation["pages"]<=max_pages,
                        f"PDF page limit exceeded: {validation['pages']} > {max_pages}; revise approved content or request a longer report")
            results.append({"path":str(output/path.name),"format":f,"validation":validation})
        require(branding_fingerprint()==style_fingerprint,"Template artwork changed during rendering")
        published=[]
        try:
            for item in results:
                destination=Path(item["path"])
                # Exclusive create avoids silently overwriting an existing file even after preflight.
                with destination.open("xb") as target:
                    published.append(destination)
                    with (Path(temp)/destination.name).open("rb") as staged:shutil.copyfileobj(staged,target)
        except Exception:
            for path in published:path.unlink(missing_ok=True)
            raise
    return {"template":style["id"],"templateVersion":style["templateVersion"],"source":origin,
            "branding":{**branding,"styleSha256":style_fingerprint},"outputs":results,"fonts":{k:v[0] for k,v in fonts.items()},"warnings":warnings,**({"docxFontFamilies":word_families} if editorial and args.format in ("docx","both") else {})}

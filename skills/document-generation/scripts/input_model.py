"""One validated document model for both renderers, including a bounded Markdown adapter."""
from copy import deepcopy
import json
from pathlib import Path
import re
from jsonschema import Draft202012Validator
from document_generation import require, safe_path, strict_json

SCHEMAS = Path(__file__).resolve().parents[1] / "assets/schemas"


def check(schema, value):
    errors = list(Draft202012Validator(json.loads((SCHEMAS / schema).read_text())).iter_errors(value))
    if errors:
        err = errors[0]
        raise ValueError(f"{schema}: {'.'.join(map(str, err.absolute_path))}: {err.message}")


def validate_style(style, root, standard):
    # v1 supplies only the legacy properties; modern defaults fill the missing roles.
    if style.get("schemaVersion") == 1:
        old = style
        style = deepcopy(standard)
        for key in ("page", "colors", "typography", "header", "footer", "logo", "tables", "callouts"):
            if key in old:
                require(isinstance(old[key], dict), f"Invalid legacy {key}")
                style[key].update(old[key])
        style["name"] = old.get("name", style["name"])
        if "preferredFonts" in old.get("typography", {}):
            style["typography"]["headingFonts"] = style["typography"]["bodyFonts"] = old["typography"]["preferredFonts"]
        style["id"] = "legacy"
    check("style-v2.schema.json", style)
    # Reserve room for running furniture so a valid numeric margin cannot overlap text.
    m=style["page"]["marginsMm"]; running_mm=style["typography"]["runningTextPt"]*25.4/72
    if style["header"]["enabled"]:
        require(m["top"]>style["header"]["offsetMm"]+2, "Top margin too small for running header")
    if style["footer"]["enabled"]:
        require(m["bottom"]>style["footer"]["offsetMm"]+running_mm+2, "Bottom margin too small for running footer")
    if style["logo"]["enabled"]:
        image_path(root, style["logo"].get("asset"))
    return style


def image_path(root, name):
    from PIL import Image
    path = safe_path(root, name)
    require(path.is_file() and path.suffix.lower() in (".png", ".jpg", ".jpeg") and path.stat().st_size <= 16*1024*1024, "Missing or unsupported image")
    with Image.open(path) as im:
        require(im.width * im.height <= 30_000_000 and im.format in ("PNG","JPEG"), "Unsupported image pixels or format")
        im.verify()
    return path


def markdown(text):
    """Supported: headings, paragraphs, flat lists, pipe tables, thematic/page breaks.
    Inline Markdown remains literal (including URLs) rather than silently dropping content.
    """
    lines = text.splitlines()
    out = {"schemaVersion":1,"title":"","blocks":[]}
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue
        heading = re.fullmatch(r"(#{1,4})\s+(.+)", line)
        if heading:
            if not out["title"] and not out["blocks"] and len(heading[1]) == 1:
                out["title"] = heading[2]
            else:
                # The leading H1 is the document title; H2 is the first body heading.
                out["blocks"].append({"type":"heading","level":max(1,min(3,len(heading[1])-1)),"text":heading[2]})
            i += 1
            continue
        if line == "---":
            i += 1
            continue
        if line.startswith("|") and i+1 < len(lines) and re.fullmatch(r"[|:\-\s]+",lines[i+1]):
            def cells(x): return [v.strip() or " " for v in x.strip().strip("|").split("|")]
            headers = cells(line); i += 2; rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(cells(lines[i])); i += 1
            out["blocks"].append({"type":"table","headers":headers,"rows":rows})
            continue
        bullet = re.fullmatch(r"([-+*]|\d+\.)\s+(.+)",line)
        if bullet:
            ordered = bullet[1][0].isdigit(); items = []
            while i < len(lines):
                match = re.fullmatch(r"([-+*]|\d+\.)\s+(.+)",lines[i].strip())
                if not match or match[1][0].isdigit() != ordered: break
                require(not lines[i].startswith((" ","\t")), "Nested Markdown lists require JSON input")
                items.append(match[2]); i += 1
            out["blocks"].append({"type":"list","ordered":ordered,"items":items})
            continue
        require(not line.startswith(("```","~~~","<","![",">")), "Unsupported Markdown block; convert explicitly to JSON")
        out["blocks"].append({"type":"paragraph","text":line})
        i += 1
    require(out["title"], "Markdown requires a leading # title")
    return out


def load_document(path):
    if path.suffix.lower() == ".md":
        require(path.stat().st_size <= 16*1024*1024, "Source too large")
        doc = markdown(path.read_text(encoding="utf-8"))
    else:
        doc = strict_json(path)
    check("document-v1.schema.json",doc)
    for block in doc["blocks"]:
        if block["type"] == "table":
            require(all(len(row)==len(block["headers"]) for row in block["rows"]), "Table column count mismatch")
        if block["type"] == "image":
            image_path(path.parent,block["path"])
    return doc


def display_items(doc):
    """Expected visible strings, in body order. Used for structural content validation."""
    yield doc["title"]
    if doc.get("subtitle"): yield doc["subtitle"]
    for k,v in doc.get("metadata",{}).items():
        yield k; yield v
    for card in doc.get("coverCards",[]):
        yield card["title"]; yield card["text"]
    for b in doc["blocks"]:
        kind = b["type"]
        if kind in ("heading","paragraph"): yield b["text"]
        elif kind == "list": yield from b["items"]
        elif kind == "table":
            yield from b["headers"]
            for row in b["rows"]: yield from row
        elif kind == "callout": yield b["title"]; yield b["text"]
        elif kind == "image": yield b["caption"]
        elif kind == "chart":
            yield b["title"]
            for row in b["items"]:
                yield row["label"]; yield format(row["value"],"g")

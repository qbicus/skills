"""One validated document model for both renderers, including a bounded Markdown adapter."""
from copy import deepcopy
import json
from datetime import date
from math import isfinite
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re
from jsonschema import Draft202012Validator
from document_generation import require, safe_path, strict_json, validate_private

ANALYTICAL_BLOCKS = frozenset(("sliders","dial","venn","positioningMap","comparison"))
CREATIVE_BLOCKS = frozenset(("introducing","concept","moodboard","darkCards","quotePage","keywordPage"))
REPORTING_BLOCKS = frozenset(("processFlow","timeline","seriesChart","reportTable"))
EDITORIAL_BLOCKS = frozenset(("statement","closing","cardGrid","statusTable","summaryPage")) | ANALYTICAL_BLOCKS | CREATIVE_BLOCKS | REPORTING_BLOCKS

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
    if "editorial" in style:
        # Explicit --style and --template must obey the same integrity contract.
        # An unmanifested editorial style may not silently use the old renderer.
        require(validate_private(root, style["id"]) == style, "Editorial style must match its private manifest")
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
        # Parse decimal tokens exactly for the new reporting charts, while
        # retaining existing float semantics for every older document field.
        try:
            doc = strict_json(path, parse_float=Decimal)
        except InvalidOperation as exc:
            raise ValueError("Invalid numeric token in document") from exc
        def legacy_numbers(value):
            if isinstance(value, Decimal):return float(value)
            if isinstance(value, list):return [legacy_numbers(v) for v in value]
            if isinstance(value, dict):return {k:legacy_numbers(v) for k,v in value.items()}
            return value
        blocks=doc.get("blocks")
        if isinstance(blocks,list):
            doc={k:legacy_numbers(v) if k!="blocks" else [
                b if isinstance(b,dict) and b.get("type")=="seriesChart" else legacy_numbers(b)
                for b in blocks] for k,v in doc.items()}
        else:doc=legacy_numbers(doc)
    check("document-v1.schema.json",doc)
    if doc.get("peopleDocument"):
        require(doc.get("classification","Confidential").casefold()=="confidential","People documents must be Confidential")
        doc["classification"]="Confidential"
    if doc.get("coverArtwork"):
        require(doc.get("cover",True),"Cover artwork requires a cover")
        doc["cover"]=True
        art=doc["coverArtwork"]
        require(art["kind"]!="headshot" or doc.get("peopleDocument"),"Headshots require confidential people-document mode")
        image_path(path.parent,art["path"])
    for index,block in enumerate(doc["blocks"]):
        if block["type"]=="quotePage":
            require(block["typeface"]=="regularItalic","Cormorant Light Italic is unavailable; explicitly select regularItalic or provide an approved face")
        if block["type"]=="concept":
            image_path(path.parent,block["artwork"]["path"])
        if block["type"]=="moodboard":
            for tile in block["tiles"]:image_path(path.parent,tile["path"])

        if block["type"] == "timeline":
            dates=[date.fromisoformat(m["date"]) for m in block["milestones"]]
            require(dates==sorted(dates),"Timeline dates must be in chronological source order")
        if block["type"] == "seriesChart":
            series=block["series"];rows=block["rows"]
            require(len(set(series))==len(series) and len({r["label"] for r in rows})==len(rows),"Chart labels must be distinct")
            require(all(len(r["values"])==len(series) for r in rows),"Chart series and row lengths must match")
            require(all(isfinite(v) for r in rows for v in r["values"]),"Chart values must be finite")
            # Bounded decimal precision gives exact sums within Decimal's
            # default 28-digit context, and rejects underflow instead of
            # silently converting extremely small reported values to zero.
            require(all(not isinstance(v,Decimal) or v.as_tuple().exponent>=-12 for r in rows for v in r["values"]),
                    "Chart values may use at most 12 decimal places")
            if block["mode"]!="line":
                require(all(v>=0 for r in rows for v in r["values"]),"Bar chart values must be nonnegative")
        if block["type"] == "reportTable":
            require(all(len(r)==len(block["headers"]) for r in block["rows"]),"Report table column count mismatch")

        if block["type"] == "closing":
            require(index==len(doc["blocks"])-1,"Editorial closing page must be the final block")
        if block["type"] == "statusTable":
            require(block["statusColumn"]<len(block["headers"]) and all(len(r["cells"])==len(block["headers"]) for r in block["rows"]), "Status table column count mismatch")
        if block["type"] == "comparison":
            require(all(len(row["cells"])==len(block["headers"]) for row in block["rows"]), "Comparison column count mismatch")
        if block["type"] in ("sliders","positioningMap"):
            groups=[row["markers"] for row in block["rows"]] if block["type"]=="sliders" else [block["points"]]
            for group in groups:
                require(len({x["label"] for x in group})==len(group),"Diagram labels must be distinct within a series")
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

        elif kind == "statement": yield b["title"]; yield b["standfirst"]
        elif kind == "closing":
            yield b["title"]; yield b["label"]
            if b.get("text"): yield b["text"]
        elif kind in ("cardGrid","statusTable","summaryPage"):
            yield b["kicker"]; yield b["title"]
            if kind=="cardGrid":
                for card in b["cards"]:
                    yield card["label"]; yield card["value"]
                    if card.get("pull"): yield card["pull"]
                    yield card["text"]
            elif kind=="statusTable":
                yield from b["headers"]
                for row in b["rows"]: yield from row["cells"]
            else:
                for item in b["items"]: yield item["label"]; yield item["text"]
            if b.get("note"): yield b["note"]

        elif kind in ANALYTICAL_BLOCKS:
            yield b["kicker"]; yield b["title"]
            if kind=="sliders":
                for row in b["rows"]:
                    yield row["left"]; yield row["right"]
                    for marker in row["markers"]:
                        yield marker["label"]; yield str(marker["value"])
            elif kind=="dial":
                yield b["left"]; yield b["right"]; yield str(b["value"])
                yield from b["segments"]
            elif kind=="venn":
                for key in ("left","shared","right"):
                    yield b[key]["label"];yield from b[key]["items"]
            elif kind=="positioningMap":
                yield b["xLabel"];yield b["yLabel"]
                for point in b["points"]:
                    yield point["label"];yield str(point["x"]);yield str(point["y"])
            else:
                yield from b["headers"]
                for row in b["rows"]:yield from row["cells"]
            if b.get("note"): yield b["note"]

        elif kind in CREATIVE_BLOCKS:
            if kind=="introducing":
                yield b["title"];yield b["label"];yield b["text"]
                if b.get("url"):yield b["url"]
            else:
                if b.get("category"):yield b["category"]
                yield b["kicker"];yield b["title"]
                if kind=="concept":yield b["caption"]
                elif kind=="moodboard":
                    for tile in b["tiles"]:yield tile["caption"]
                elif kind=="darkCards":
                    for card in b["cards"]:
                        yield card["label"];yield card["value"]
                        if card.get("pull"):yield card["pull"]
                        yield card["text"]
                elif kind=="quotePage":
                    for quote in b["quotes"]:yield quote["quote"];yield quote["attribution"]
                else:yield from b["keywords"]
                if b.get("note"):yield b["note"]


        elif kind in REPORTING_BLOCKS:
            yield b["kicker"];yield b["title"]
            if kind in ("processFlow","timeline"):
                for item in b["steps" if kind=="processFlow" else "milestones"]:
                    if kind=="timeline":yield item["date"]
                    yield item["label"]
                    if item.get("detail"):yield item["detail"]
            elif kind=="seriesChart":
                yield b["unit"];yield from b["series"]
                for row in b["rows"]:
                    yield row["label"]
                    for value in row["values"]:yield str(value)
            else:
                yield from b["headers"]
                for row in b["rows"]:yield from row
            if b.get("note"):yield b["note"]

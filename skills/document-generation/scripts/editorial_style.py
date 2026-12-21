"""Strict, brand-neutral contract for private editorial assets.

The manifest is an integrity check, not an authenticity or licensing assertion.
Use only owner-approved packs; never fetch or substitute bundled assets.
"""
from document_generation import require, safe_path, TemplateError

FONT_ROLES = ("bodyLight", "bodyRegular", "bodyMedium", "bodyItalic", "display", "displayItalic")
ARTWORK_ROLES = ("outline", "creative", "wordmark")
BASELINE_TEXT = "".join(chr(c) for c in range(32, 127)) + "©·•–—"


def manifest_references(editorial, files):
    """Dependency-free checks before parsing untrusted binary assets."""
    require(isinstance(editorial, dict), "Invalid editorial configuration")
    for group, roles, extension in (("fonts", FONT_ROLES, ".ttf"), ("artwork", ARTWORK_ROLES, ".png")):
        values = editorial.get(group)
        require(isinstance(values, dict) and set(values) == set(roles), f"Invalid editorial {group} roles")
        paths = []
        for role in roles:
            value = values[role]
            require(isinstance(value, dict), f"Invalid editorial {group} entry: {role}")
            path = value.get("path")
            require(isinstance(path, str) and path in files and path.endswith(extension),
                    f"Editorial {group} asset not declared in manifest: {role}")
            require(path.startswith("assets/fonts/" if group == "fonts" else "assets/"),
                    f"Editorial {group} asset has invalid location: {role}")
            paths.append(path)
        require(len(set(paths)) == len(paths), f"Editorial {group} roles must use distinct files")


def validate_font(path, expected):
    """Inspect actual static TrueType faces, not just filenames or file hashes."""
    try:
        from fontTools.ttLib import TTFont
    except ImportError as error:
        raise TemplateError("Editorial font validation requires fontTools; see doctor/requirements.txt") from error
    try:
        with TTFont(path, lazy=False, checkChecksums=2) as font:
            require(font.sfntVersion == "\x00\x01\x00\x00" and
                    {"glyf", "loca", "head", "hmtx", "OS/2", "name", "cmap", "post"} <= set(font.keys()) and
                    not any(tag in font for tag in ("CFF ", "CFF2", "fvar")),
                    "Editorial font must be a static TrueType outline")
            require(font["name"].getDebugName(6) == expected["postScriptName"], "Editorial font PostScript identity mismatch")
            require(font["OS/2"].usWeightClass == expected["weight"], "Editorial font weight mismatch")
            # Some legitimate static faces have inconsistent style-selection flags.
            # The actual italic angle and exact PostScript name identify these faces.
            require(bool(font["post"].italicAngle) == expected["italic"], "Editorial font italic style mismatch")
            # Editable/installable embedding only, no bitmap-only/no-subsetting bits.
            # Metadata does not replace the pack owner's separate licence approval.
            embedding = font["OS/2"].fsType
            require(embedding in (0, 8), "Editorial font embedding flags do not permit this workflow")
            cmap = font.getBestCmap()
            require(bool(cmap), "Editorial font has no Unicode mapping")
            glyph_names = set(font.getGlyphOrder())
            require(all(glyph in glyph_names for glyph in cmap.values()), "Editorial font has invalid Unicode glyph references")
            # Force outline/metrics parsing so malformed fonts fail before rendering.
            glyph_table = font["glyf"]
            for glyph in font.getGlyphOrder():
                glyph_table[glyph].getCoordinates(glyph_table)
            require(set(font.getGlyphOrder()) == set(font["hmtx"].metrics), "Editorial font metrics incomplete")
            coverage = frozenset(code for code, glyph in cmap.items() if glyph != ".notdef")
    except TemplateError:
        raise
    except Exception as error:
        raise TemplateError(f"Invalid editorial TrueType asset: {path.name}") from error
    require(all(ord(char) in coverage for char in BASELINE_TEXT), "Editorial font lacks required baseline text coverage")
    return coverage


def validate_text_coverage(coverage, role_texts):
    """Check actual role-specific text before rendering; no silent glyph fallback.

    The caller must pass the final displayed strings (including any case
    transformation). Newlines and tabs are layout controls, not glyphs.
    """
    for role, texts in role_texts.items():
        require(role in coverage, f"Unknown editorial font role: {role}")
        missing = {ord(c) for text in texts for c in text if c not in "\r\n\t" and ord(c) not in coverage[role]}
        require(not missing, f"Editorial font {role} lacks glyphs: " + ", ".join(f"U+{c:04X}" for c in sorted(missing)))


def validate_artwork(path, expected):
    from PIL import Image
    try:
        with Image.open(path) as image:
            require(image.format == "PNG" and image.size == (expected["width"], expected["height"]) and
                    image.width * image.height <= 30_000_000 and getattr(image, "n_frames", 1) == 1,
                    "Editorial artwork format or dimensions mismatch")
            require("A" in image.getbands() or "transparency" in image.info,
                    "Editorial artwork must have a transparent background")
            image.verify()
        # Verify the PNG container before decoding its alpha channel.
        with Image.open(path) as image:
            lo, hi = image.convert("RGBA").getchannel("A").getextrema()
            require(lo == 0 and hi > 0, "Editorial artwork missing transparency or visible pixels")
    except TemplateError:
        raise
    except Exception as error:
        raise TemplateError(f"Invalid editorial PNG artwork: {path.name}") from error


def validate_editorial(style, root, files):
    """Validate all private style roles and assets, return actual font coverage."""
    from input_model import check
    editorial = style["editorial"]
    manifest_references(editorial, files)
    check("style-v2.schema.json", style)
    check("editorial-v1.schema.json", editorial)
    refs = editorial["canvas"]
    w, h = refs["width"], refs["height"]
    orientation = style["page"]["orientation"]
    require(style["page"]["size"] == "A4" and
            ((editorial["layout"] == "flow" and orientation == "portrait" and h > w) or
             (editorial["layout"] == "deck" and orientation == "landscape" and w > h)),
            "Editorial layout, canvas and orientation mismatch")
    require(abs(max(w,h) / min(w,h) - 297/210) < .01, "Editorial canvas is not A4 proportion")
    stops = [stop["at"] for stop in editorial["gradient"]]
    require(stops[0] == 0 and stops[-1] == 1 and all(a < b for a,b in zip(stops, stops[1:])),
            "Editorial gradient stops must increase from 0 to 1")
    panel, frame, content = (editorial[key] for key in ("panel", "frame", "content"))
    field = content["field"]
    require(panel["inset"] < frame["inset"] < min(w,h)/2 and
            panel["radius"] < min(w,h)/2 - panel["inset"], "Invalid editorial panel/frame geometry")
    require(frame["inset"] <= field["x"] and
            field["x"] + field["width"] <= w-frame["inset"] and
            frame["inset"] < content["kickerY"] < content["titleY"] < field["y"] and
            field["y"] + field["height"] <= h-frame["inset"] and
            content["bodyLineHeight"] >= content["bodySize"],
            "Invalid editorial content field or line height")
    cover = editorial["cover"]
    require(cover["outlineTopFraction"] < cover["eyebrowBaselineFraction"] <
            cover["titleBaselineFraction"] < cover["subtitleBaselineFraction"] and
            cover["creativeBottomOffset"] > cover["wordmarkBottomOffset"],
            "Invalid editorial cover geometry")
    require(style["logo"]["enabled"] and style["logo"]["asset"] == editorial["artwork"]["outline"]["path"],
            "Editorial outline must match the style logo")
    coverage = {role: validate_font(safe_path(root, value["path"]), value) for role,value in editorial["fonts"].items()}
    for value in editorial["artwork"].values():
        validate_artwork(safe_path(root, value["path"]), value)
    validate_text_coverage(coverage, {"bodyLight": [*frame["social"],frame["copyright"],frame["confidentialLabel"]],
                                      "bodyMedium": [frame["brandName"]]})
    return coverage

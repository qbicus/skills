"""Private editorial assets: synthetic fixtures only, no company artwork or fonts."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/document-generation/scripts"))
from document_generation import (TemplateError, DEFAULT_ROOT, install_template, load_template)
from editorial_style import BASELINE_TEXT, FONT_ROLES, validate_text_coverage
from render_engine import doctor

READY = all(doctor()["dependencies"].values())


@unittest.skipUnless(READY, "Editorial dependencies unavailable; run doctor")
class EditorialStyles(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.templates = self.root / "templates"
        shutil.copytree(DEFAULT_ROOT, self.templates)
        self.pack = self.root / "example"
        (self.pack / "assets/fonts").mkdir(parents=True)
        self.style = load_template(self.templates, "corporate")["style"]
        self.style["id"] = "example"
        self.style["logo"].update(enabled=True, asset="assets/outline.png")
        def size(w,h): return {"width":w,"height":h}
        palette = dict.fromkeys(("paper","panel","ink","statement","statementInk","accent","interface","card","rule","partial","partialInk","muted"),"#010203")
        fonts={}
        for i,role in enumerate(FONT_ROLES):
            path=f"assets/fonts/Face-{i}.ttf"
            entry={"path":path,"postScriptName":f"ExampleFace-{i}","weight":300+i*100,"italic":i in (3,5)}
            self.make_font(self.pack/path,entry)
            fonts[role]=entry
        from PIL import Image
        artwork={}
        for role in ("outline","creative","wordmark"):
            path=f"assets/{role}.png"
            image=Image.new("RGBA",(10,12),(0,0,0,0))
            image.putpixel((5,5),(100,80,40,255))
            image.save(self.pack/path)
            artwork[role]={"path":path,**size(10,12)}
        self.style["editorial"]={
            "schemaVersion":1,"layout":"flow","canvas":size(1361,1920),"palette":palette,
            "gradient":[{"at":0,"color":"#010203"},{"at":1,"color":"#AABBCC"}],
            "fonts":fonts,"artwork":artwork,"panel":{"inset":30,"radius":20},
            "frame":{"inset":51,"brandName":"Example Brand","social":["@example"],"copyright":"© Example",
                     "confidentialLabel":"Confidential.","pageNumbers":True,"headerSize":22,"footerSize":20,
                     "outlineSize":size(69,79)},
            "content":{"field":{"x":115,"y":320,"width":1131,"height":1470},"kickerY":194,"titleY":283,
                       "kickerSize":29,"titleSize":64,"bodySize":31,"bodyLineHeight":43,"headingSize":43,
                       "tableSize":29,"tableHeaderSize":23,"captionSize":26,"cardRadius":18,"gap":20,"cardPadding":30},
            "cover":{"outlineSize":size(150,173),"creativeSize":size(99,110),"wordmarkSize":size(264,40),
                     "outlineTopFraction":.16,"eyebrowBaselineFraction":.47,"titleBaselineFraction":.55,
                     "subtitleBaselineFraction":.69,"creativeBottomOffset":250,"wordmarkBottomOffset":110,
                     "eyebrowSize":30,"titleSize":96,"titleLineHeight":105,"subtitleSize":30,"titleTracking":3},
            "statement":{"titleSize":105,"titleTracking":5.25,"titleLineHeight":105,"standfirstSize":37,
                         "standfirstLineHeight":45,"ruleWidth":216,"ruleGap":60,"opticalCenterYOffset":-28},
            "closing":{"outlineSize":size(81,94),"outlineTop":71,"titleSize":83,"titleTracking":1.66,
                       "titleLineHeight":91,"labelSize":25,"bodySize":25}
        }

    def make_font(self,path,entry,coverage=BASELINE_TEXT,fs_type=0):
        from fontTools.fontBuilder import FontBuilder
        from fontTools.pens.ttGlyphPen import TTGlyphPen
        # A tiny deterministic static face is sufficient for structure and identity tests.
        fb=FontBuilder(1000,isTTF=True)
        fb.setupGlyphOrder([".notdef","visible"])
        pen=TTGlyphPen(None)
        pen.moveTo((50,0));pen.lineTo((400,0));pen.lineTo((400,500));pen.lineTo((50,500));pen.closePath()
        fb.setupGlyf({".notdef":TTGlyphPen(None).glyph(),"visible":pen.glyph()})
        fb.setupCharacterMap({ord(c):"visible" for c in coverage})
        fb.setupHorizontalMetrics({".notdef":(500,0),"visible":(500,50)})
        fb.setupHorizontalHeader(ascent=800,descent=-200)
        fb.setupNameTable({"familyName":"Example","styleName":"Italic" if entry["italic"] else "Regular",
                           "uniqueFontIdentifier":entry["postScriptName"],"fullName":entry["postScriptName"],
                           "psName":entry["postScriptName"]})
        fb.setupOS2(usWeightClass=entry["weight"],fsType=fs_type,sTypoAscender=800,sTypoDescender=-200,usWinAscent=800,usWinDescent=200)
        fb.setupPost(italicAngle=-10 if entry["italic"] else 0)
        fb.save(path)

    def write_manifest(self):
        (self.pack/"style.json").write_text(json.dumps(self.style),encoding="utf-8")
        files={p.relative_to(self.pack).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
               for p in self.pack.rglob("*") if p.is_file() and p.name!="manifest.json"}
        manifest={"schemaVersion":1,"id":"example","templateVersion":self.style["templateVersion"],"visibility":"private","files":files}
        (self.pack/"manifest.json").write_text(json.dumps(manifest),encoding="utf-8")

    def archive(self):
        archive=self.root/"example.zip"
        with zipfile.ZipFile(archive,"w") as z:
            for path in self.pack.rglob("*"):
                if path.is_file(): z.write(path,"example/"+path.relative_to(self.pack).as_posix())
        return archive

    def reject(self,pattern):
        self.write_manifest()
        with self.assertRaisesRegex(ValueError,pattern):
            install_template(self.templates,self.archive())
        self.assertFalse((self.templates/"private/example").exists())

    def test_valid_pack_and_integrity_change(self):
        self.write_manifest()
        installed=install_template(self.templates,self.archive())
        self.assertEqual(installed["style"]["editorial"],self.style["editorial"])
        path=self.templates/"private/example/assets/fonts/Face-0.ttf"
        path.write_bytes(b"changed")
        with self.assertRaisesRegex(TemplateError,"Checksum mismatch"):
            load_template(self.templates,"private/example")

    def test_missing_role_asset(self):
        (self.pack/"assets/fonts/Face-0.ttf").unlink()
        self.reject("not declared")

    def test_rehashed_wrong_font_identity(self):
        shutil.copyfile(self.pack/"assets/fonts/Face-1.ttf",self.pack/"assets/fonts/Face-0.ttf")
        self.reject("identity mismatch")

    def test_rehashed_malformed_font(self):
        (self.pack/"assets/fonts/Face-0.ttf").write_bytes(b"not a font")
        self.reject("Invalid editorial TrueType asset")

    def test_wrong_actual_weight(self):
        entry=copy.deepcopy(self.style["editorial"]["fonts"]["bodyLight"])
        entry["weight"]=900
        self.make_font(self.pack/entry["path"],entry)
        self.reject("weight mismatch")

    def test_wrong_italic_style(self):
        entry=copy.deepcopy(self.style["editorial"]["fonts"]["bodyItalic"])
        entry["italic"]=False
        self.make_font(self.pack/entry["path"],entry)
        self.reject("italic style mismatch")

    def test_duplicate_font_role(self):
        self.style["editorial"]["fonts"]["bodyMedium"]=self.style["editorial"]["fonts"]["bodyLight"]
        self.reject("roles must use distinct files")

    def test_restricted_embedding_flags(self):
        entry=self.style["editorial"]["fonts"]["bodyLight"]
        self.make_font(self.pack/entry["path"],entry,fs_type=2)
        self.reject("embedding flags")

    def test_insufficient_character_map(self):
        entry=self.style["editorial"]["fonts"]["bodyLight"]
        self.make_font(self.pack/entry["path"],entry,coverage="ABC")
        self.reject("baseline text coverage")

    def test_role_specific_text_coverage(self):
        coverage={"bodyLight":frozenset(map(ord,"Example"))}
        validate_text_coverage(coverage,{"bodyLight":["Example\n"]})
        with self.assertRaisesRegex(TemplateError,"U\\+1F600"):
            validate_text_coverage(coverage,{"bodyLight":["Example😀"]})

    def test_wrong_image_dimensions(self):
        self.style["editorial"]["artwork"]["outline"]["width"]=11
        self.reject("dimensions mismatch")

    def test_opaque_logo_rejected(self):
        from PIL import Image
        Image.new("RGB",(10,12),"white").save(self.pack/"assets/creative.png")
        self.reject("transparent background")

    def test_invalid_gradient_and_geometry(self):
        e=self.style["editorial"]
        e["gradient"][1]["at"]=.5
        self.reject("gradient stops")
        e["gradient"][1]["at"]=1
        e["content"]["field"]["height"]=2000
        self.reject("content field")

    def test_invalid_orientation(self):
        self.style["page"]["orientation"]="landscape"
        self.reject("orientation mismatch")

    def test_explicit_style_cannot_bypass_manifest(self):
        from input_model import validate_style
        self.write_manifest()
        standard=load_template(self.templates,"standard")["style"]
        self.assertEqual(validate_style(self.style,self.pack,standard),self.style)
        (self.pack/"manifest.json").unlink()
        with self.assertRaisesRegex(TemplateError,"Missing or oversized JSON"):
            validate_style(self.style,self.pack,standard)

    def render(self, model, format="pdf", extra=()):
        import subprocess
        self.write_manifest()
        install_template(self.templates,self.archive())
        src=self.root/"sample.json"
        src.write_text(json.dumps(model),encoding="utf-8")
        output=self.root/"out"
        result=subprocess.run([sys.executable,str(ROOT/"skills/document-generation/scripts/document_generation.py"),
                               "--templates-root",str(self.templates),"render","--input",str(src),"--format",format,
                               "--output-dir",str(output),"--template","private/example",*extra],capture_output=True,text=True)
        return result,output

    def model(self, blocks=None, **options):
        return {"schemaVersion":1,"title":"Example","cover":False,
                "blocks":blocks or [{"type":"paragraph","text":"Example body"}],**options}

    def test_editorial_docx_only(self):
        from docx import Document
        result,output=self.render(self.model([{"type":"paragraph","text":"Example body"},{"type":"callout","title":"Action","text":"Check","variant":"critical"}]), "docx")
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertFalse(list(output.glob("*.pdf")))
        document=Document(next(output.glob("*.docx")))
        self.assertIn("Example body",[p.text for p in document.paragraphs])
        self.assertIn("Critical",[p.text for p in document.paragraphs])
        family=json.loads(result.stdout)["docxFontFamilies"]
        self.assertNotEqual(family["bodyLight"],family["bodyRegular"])
        self.assertIn("DOCX references approved font families",result.stdout)

    def test_editorial_docx_all_components_and_both(self):
        from docx import Document
        blocks=self.creative_blocks()[:-1]+self.analytical_blocks()+self.reporting_blocks()+self.creative_media_blocks()
        result,output=self.render(self.model(blocks,cover=True),"both")
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(len(list(output.glob("*.pdf"))),1)
        word=Document(next(output.glob("*.docx")))
        self.assertGreater(len(word.tables),5)
        self.assertIn("7.25",[c.text for t in word.tables for r in t.rows for c in r.cells])
        self.assertIn("Stacked bar chart / Hours",[p.text for p in word.paragraphs])

    def test_editorial_docx_people_crop_and_classification(self):
        from docx import Document
        from PIL import Image
        from io import BytesIO
        import zipfile
        from PIL import Image
        Image.new("RGB",(317,501),"blue").save(self.root/"headshot.png")
        art={"path":"headshot.png","alt":"Synthetic image","authorized":True}
        result,output=self.render(self.model(self.creative_media_blocks(),cover=True,peopleDocument=True,coverArtwork={"kind":"headshot",**art}),"docx")
        self.assertEqual(result.returncode,0,result.stderr)
        path=next(output.glob("*.docx"));word=Document(path)
        for sec in word.sections:
            self.assertIn("Confidential"," ".join(p.text for p in sec.header.paragraphs))
            self.assertIn("Confidential"," ".join(p.text for p in sec.footer.paragraphs))
        with zipfile.ZipFile(path) as pack:
            imgs=[Image.open(BytesIO(pack.read(n))) for n in pack.namelist() if n.startswith("word/media/")]
            circular=[im for im in imgs if im.size==(720,720)]
            self.assertTrue(circular);self.assertEqual(circular[0].getpixel((0,0)),(0,0,0,0))
            self.assertFalse(any(im.size==(317,501) for im in imgs))
        self.assertTrue(any(shape._inline.docPr.get("descr")=="Synthetic image" for shape in word.inline_shapes))

    def test_editorial_docx_landscape_and_legacy_guard(self):
        from docx import Document
        from docx.enum.section import WD_ORIENT
        self.style["page"]["orientation"]="landscape"
        e=self.style["editorial"];e["layout"]="deck";e["canvas"]={"width":1920,"height":1361}
        e["content"]["field"]={"x":289,"y":360,"width":1340,"height":790}
        e["content"].update(kickerY=227,titleY=307)
        e["frame"].update(headerSize=15,footerSize=15,pageNumbers=False)
        result,output=self.render(self.model(self.reporting_blocks(),cover=True),"docx")
        self.assertEqual(result.returncode,0,result.stderr)
        sec=Document(next(output.glob("*.docx"))).sections[0]
        self.assertEqual(sec.orientation,WD_ORIENT.LANDSCAPE)
        self.assertGreater(sec.page_width,sec.page_height)

    def test_editorial_pdf_embeds_searchable_cid_fonts(self):
        from pypdf import PdfReader
        result,output=self.render(self.model([
            {"type":"heading","level":1,"text":"Evidence"},
            {"type":"paragraph","text":"Distinct searchable characters ABC 123"},
            {"type":"table","headers":["Time","Event"],"rows":[["10:00","Recovered"]]},
            {"type":"pageBreak"}]))
        self.assertEqual(result.returncode,0,result.stderr)
        reader=PdfReader(next(output.glob("*.pdf")))
        self.assertEqual(len(reader.pages),1)
        page=reader.pages[0]
        self.assertAlmostEqual(float(page.mediabox.width),595.28,places=1)
        self.assertIn("Distinct searchable characters ABC 123",page.extract_text())
        self.assertIn("Recovered",page.extract_text())
        for font in page["/Resources"]["/Font"].values():
            font=font.get_object()
            self.assertEqual(font["/Subtype"],"/Type0")
            self.assertIn("/ToUnicode",font)
            descendant=font["/DescendantFonts"][0].get_object()
            self.assertEqual(descendant["/Subtype"],"/CIDFontType2")
            self.assertIn("/FontFile2",descendant["/FontDescriptor"])

    def test_editorial_pdf_paginates_and_repeats_table_headers(self):
        from pypdf import PdfReader
        rows=[[f"Record {i:03d}","Observed event"] for i in range(75)]
        result,output=self.render(self.model([
            {"type":"paragraph","text":"Paragraph content "*150},
            {"type":"table","headers":["Record","Event"],"rows":rows}]))
        self.assertEqual(result.returncode,0,result.stderr)
        pages=PdfReader(next(output.glob("*.pdf"))).pages
        self.assertGreater(len(pages),2)
        texts=[p.extract_text() for p in pages]
        for i in range(75):
            self.assertEqual(sum(f"Record {i:03d}" in t for t in texts),1)
        self.assertGreater(sum("Record" in t and "Event" in t for t in texts),1)

    def test_editorial_pdf_missing_glyph_fails_without_output(self):
        result,output=self.render(self.model([{"type":"paragraph","text":"Missing 😀"}]))
        self.assertEqual(result.returncode,2,result.stderr)
        self.assertIn("U+1F600",result.stderr)
        self.assertFalse(list(output.glob("*.pdf")))

    def test_editorial_pdf_landscape_cover_gradient(self):
        from pypdf import PdfReader
        self.style["page"]["orientation"]="landscape"
        e=self.style["editorial"];e["layout"]="deck";e["canvas"]={"width":1920,"height":1361}
        e["content"]["field"]={"x":289,"y":360,"width":1340,"height":790}
        e["content"].update(kickerY=227,titleY=307)
        e["frame"].update(headerSize=15,footerSize=15,pageNumbers=False)
        result,output=self.render(self.model(cover=True))
        self.assertEqual(result.returncode,0,result.stderr)
        pages=PdfReader(next(output.glob("*.pdf"))).pages
        self.assertEqual(len(pages),2)
        self.assertAlmostEqual(float(pages[0].mediabox.width),841.89,places=1)
        self.assertIn("/Shading",pages[0]["/Resources"])
        self.assertIn("Example",pages[0].extract_text())

    def creative_blocks(self):
        return [
            {"type":"statement","title":"A clear direction","standfirst":"A measured next step"},
            {"type":"statusTable","kicker":"OUTCOMES","title":"Status review","headers":["Goal","Status"],
             "statusColumn":1,"rows":[{"cells":["Alpha","ACHIEVED"],"tone":"positive"},
             {"cells":["Beta","PARTLY"],"tone":"partial"},{"cells":["Gamma","NOT ACHIEVED"],"tone":"negative"}],"note":"Status evidence"},
            {"type":"cardGrid","kicker":"MEASURES","title":"Two measures","cards":[
             {"label":"First","value":"98%","pull":"Status","text":"First body"},
             {"label":"Second","value":"82%","text":"Second body"}],"note":"Card evidence"},
            {"type":"summaryPage","kicker":"ACTIONS","title":"Next steps","items":[
             {"label":"Review","text":"Read evidence"},{"label":"Check","text":"Confirm progress"}]},
            {"type":"closing","title":"Thank you","label":"END","text":"Review complete"}]

    def test_creative_pages_portrait_and_all_font_roles(self):
        from pypdf import PdfReader
        result,output=self.render(self.model(self.creative_blocks(),cover=True))
        self.assertEqual(result.returncode,0,result.stderr)
        pages=PdfReader(next(output.glob("*.pdf"))).pages
        self.assertEqual(len(pages),6)
        for page,word in zip(pages,["Example","A clear direction","PARTLY","Card evidence","Confirm progress","Review complete"]):
            self.assertIn(word,page.extract_text())
        self.assertEqual(len(pages[0]["/Resources"]["/Font"]),6)
        self.assertNotIn("Example Brand",pages[-1].extract_text())
        self.assertIn("Example Brand",pages[1].extract_text())

    def test_creative_pages_landscape_mixed_with_flow(self):
        from pypdf import PdfReader
        self.style["page"]["orientation"]="landscape"
        e=self.style["editorial"];e["layout"]="deck";e["canvas"]={"width":1920,"height":1361}
        e["content"]["field"]={"x":289,"y":360,"width":1340,"height":790}
        e["content"].update(kickerY=227,titleY=307)
        e["frame"].update(headerSize=15,footerSize=15,pageNumbers=False)
        blocks=self.creative_blocks()
        blocks.insert(1,{"type":"paragraph","text":"Flowing evidence"})
        blocks.insert(2,{"type":"pageBreak"})
        result,output=self.render(self.model(blocks,cover=True))
        self.assertEqual(result.returncode,0,result.stderr)
        pages=PdfReader(next(output.glob("*.pdf"))).pages
        self.assertEqual(len(pages),7)
        self.assertIn("Flowing evidence",pages[2].extract_text())
        self.assertIn("NOT ACHIEVED",pages[3].extract_text())

    def test_creative_page_limit_is_atomic(self):
        result,output=self.render(self.model(self.creative_blocks(),cover=True),extra=("--max-pdf-pages","5"))
        self.assertEqual(result.returncode,2,result.stderr)
        self.assertIn("PDF page limit exceeded",result.stderr)
        self.assertFalse(list(output.glob("*.pdf")))

    def test_creative_page_oversized_statement_is_rejected(self):
        result,output=self.render(self.model([{"type":"statement","title":"Long words "*15,"standfirst":"Evidence"}]))
        self.assertEqual(result.returncode,2,result.stderr)
        self.assertIn("Statement requires at most two lines",result.stderr)
        self.assertFalse(list(output.glob("*.pdf")))

    def test_creative_status_table_requires_explicit_valid_tone_and_columns(self):
        from input_model import load_document
        block=self.creative_blocks()[1]
        src=self.root/"invalid.json"
        block["statusColumn"]=5
        src.write_text(json.dumps(self.model([block])))
        with self.assertRaisesRegex(ValueError,"Status table column count mismatch"):
            load_document(src)
        block["statusColumn"]=1;block["rows"][0]["tone"]="unknown"
        src.write_text(json.dumps(self.model([block])))
        with self.assertRaisesRegex(ValueError,"document-v1.schema.json"):
            load_document(src)

    def test_creative_closing_must_be_last(self):
        from input_model import load_document
        src=self.root/"invalid.json"
        src.write_text(json.dumps(self.model([self.creative_blocks()[-1],{"type":"paragraph","text":"Extra"}])))
        with self.assertRaisesRegex(ValueError,"Closing page|closing page"):
            load_document(src)

    def test_creative_blocks_cannot_silently_render_with_legacy_template(self):
        import subprocess
        src=self.root/"sample.json";src.write_text(json.dumps(self.model(self.creative_blocks())))
        output=self.root/"out"
        result=subprocess.run([sys.executable,str(ROOT/"skills/document-generation/scripts/document_generation.py"),
            "--templates-root",str(self.templates),"render","--input",str(src),"--format","pdf",
            "--output-dir",str(output),"--template","standard"],capture_output=True,text=True)
        self.assertEqual(result.returncode,2,result.stderr)
        self.assertIn("Dedicated editorial pages require an editorial template",result.stderr)
        self.assertFalse(output.exists())


    def analytical_blocks(self):
        def page(kind,**values):return {"type":kind,"kicker":"Analysis","title":"Example diagram",**values}
        return [
            page("sliders",rows=[{"left":"Low","right":"High","markers":[{"label":"A","value":33.25},{"label":"B","value":33.25,"highlight":True}]}]),
            page("dial",left="Low",right="High",value=67,segments=["One","Two","Three","Four","Five"]),
            page("venn",left={"label":"Group A","items":["Alpha"]},shared={"label":"Shared","items":["Both"]},right={"label":"Group B","items":["Beta"]}),
            page("positioningMap",xLabel="X Axis",yLabel="Y Axis",points=[{"label":"First","x":0,"y":100},{"label":"Second","x":100,"y":0}]),
            page("comparison",headers=["Option","Result"],rows=[{"cells":["Alpha","Yes"]},{"cells":["Beta","Unknown"],"highlight":True}])]

    def test_analytical_pages_portrait(self):
        from pypdf import PdfReader
        result,output=self.render(self.model(self.analytical_blocks(),cover=True))
        self.assertEqual(result.returncode,0,result.stderr)
        pages=PdfReader(next(output.glob("*.pdf"))).pages
        self.assertEqual(len(pages),6)
        for page,label in zip(pages,["Example","33.25","67 / 100","Both","100, 0","Unknown"]):
            self.assertIn(label,page.extract_text())

    def test_analytical_pages_landscape(self):
        from pypdf import PdfReader
        self.style["page"]["orientation"]="landscape"
        e=self.style["editorial"];e["layout"]="deck";e["canvas"]={"width":1920,"height":1361}
        e["content"]["field"]={"x":289,"y":360,"width":1340,"height":790}
        e["content"].update(kickerY=227,titleY=307)
        e["frame"].update(headerSize=15,footerSize=15,pageNumbers=False)
        result,output=self.render(self.model(self.analytical_blocks(),cover=True))
        self.assertEqual(result.returncode,0,result.stderr)
        pages=PdfReader(next(output.glob("*.pdf"))).pages
        self.assertEqual(len(pages),6)
        self.assertIn("33.25",pages[1].extract_text())
        self.assertIn("100, 0",pages[4].extract_text())

    def test_analytical_input_invalid_values_labels_and_matrix(self):
        from input_model import load_document
        cases=self.analytical_blocks()
        cases[0]["rows"][0]["markers"][0]["value"]=101
        cases[1]["value"]=-1
        cases[2]["shared"]["items"]=["A"]*6
        cases[3]["points"][1]["label"]=cases[3]["points"][0]["label"]
        cases[4]["rows"][0]["cells"]=["A","B","C"]
        for block in cases:
            with self.subTest(kind=block["type"]):
                src=self.root/"invalid.json";src.write_text(json.dumps(self.model([block])))
                with self.assertRaises(ValueError):load_document(src)

    def test_analytical_overlapping_positions_fail_without_pdf(self):
        block=self.analytical_blocks()[3]
        block["points"][1].update(x=0,y=100)
        result,output=self.render(self.model([block]))
        self.assertEqual(result.returncode,2,result.stderr)
        self.assertIn("Positioning markers overlap",result.stderr)
        self.assertFalse(list(output.glob("*.pdf")))

    def test_analytical_excess_coincident_markers_fail_without_pdf(self):
        block=self.analytical_blocks()[0]
        block["rows"][0]["markers"].append({"label":"C","value":33.25})
        result,output=self.render(self.model([block]))
        self.assertEqual(result.returncode,2,result.stderr)
        self.assertIn("Slider markers overlap",result.stderr)
        self.assertFalse(list(output.glob("*.pdf")))


    def creative_media(self):
        from PIL import Image
        Image.new("RGB",(300,500),"red").save(self.root/"image.png")
        return {"path":"image.png","alt":"Synthetic image","authorized":True}

    def creative_media_blocks(self):
        art=self.creative_media()
        def light(kind,**values):return {"type":kind,"kicker":"Creative","title":"Example",**values}
        return [
            {"type":"introducing","title":"Introducing","label":"A label","text":"Fictional example","url":"example.invalid"},
            light("concept",artwork=art,caption="Concept caption"),
            light("moodboard",category="Ideas",tiles=[{**art,"caption":"First tile"},{**art,"caption":"Second tile","focalX":0.0}]),
            light("darkCards",cards=[{"label":"First","value":"1","text":"Body"},{"label":"Second","value":"2","text":"Body two"}]),
            light("quotePage",typeface="regularItalic",category="Quotes",quotes=[{"quote":"A sample quote","attribution":"Fictional person"}]),
            light("keywordPage",keywords=["First phrase","Second phrase"],category="Words"),
            {"type":"closing","title":"Thanks","label":"Final"}]

    def test_creative_people_mode_and_cropped_headshot(self):
        from pypdf import PdfReader
        art=self.creative_media();blocks=self.creative_media_blocks()
        result,output=self.render(self.model(blocks,cover=True,peopleDocument=True,coverArtwork={"kind":"headshot",**art}))
        self.assertEqual(result.returncode,0,result.stderr)
        pages=PdfReader(next(output.glob("*.pdf"))).pages
        self.assertEqual(len(pages),8)
        for page in pages:self.assertIn("Confidential",page.extract_text())
        self.assertIn("Second tile",pages[3].extract_text())
        self.assertIn("Fictional person",pages[5].extract_text())
        # Circle headshot is an actual square image with a transparent corner,
        # not the original portrait masked by a PDF clip.
        images=[x.get_object() for x in pages[0]["/Resources"]["/XObject"].values()]
        circles=[im for im in images if im.get("/Width")==520 and im.get("/Height")==520]
        self.assertTrue(circles)
        alpha=circles[0]["/SMask"].get_data()
        self.assertEqual(alpha[0],0);self.assertEqual(alpha[260*520+260],255)
        self.assertEqual(circles[0].get_data()[:3],b"\0\0\0")

    def test_creative_media_landscape(self):
        from pypdf import PdfReader
        self.style["page"]["orientation"]="landscape"
        e=self.style["editorial"];e["layout"]="deck";e["canvas"]={"width":1920,"height":1361}
        e["content"]["field"]={"x":289,"y":360,"width":1340,"height":790}
        e["content"].update(kickerY=227,titleY=307)
        e["frame"].update(headerSize=15,footerSize=15,pageNumbers=False)
        art=self.creative_media()
        result,output=self.render(self.model(self.creative_media_blocks(),cover=True,coverArtwork={"kind":"clientLogo",**art}))
        self.assertEqual(result.returncode,0,result.stderr)
        pages=PdfReader(next(output.glob("*.pdf"))).pages
        self.assertEqual(len(pages),8)
        self.assertIn("Concept caption",pages[2].extract_text())

    def test_creative_media_invalid_authorization_privacy_and_paths(self):
        from input_model import load_document
        art=self.creative_media();src=self.root/"invalid.json"
        cases=[
            self.model(coverArtwork={"kind":"clientLogo",**art,"authorized":False},cover=True),
            self.model(coverArtwork={"kind":"headshot",**art},cover=True),
            self.model(peopleDocument=True,classification="Public"),
            self.model(coverArtwork={"kind":"clientLogo",**art,"path":"../image.png"},cover=True),
            self.model(coverArtwork={"kind":"clientLogo",**art},cover=False),
            self.model([{"type":"quotePage","title":"Quote","kicker":"Example","quotes":[{"quote":"Text","attribution":"Source"}],"typeface":"lightItalic"}])]
        for doc in cases:
            with self.subTest(doc=doc):
                src.write_text(json.dumps(doc))
                with self.assertRaises(ValueError):load_document(src)

    def reporting_blocks(self):
        def page(kind,**values):return {"type":kind,"kicker":"Reporting","title":"Example report",**values,"note":"Fictional source"}
        flow=page("processFlow",steps=[{"label":"Collect","detail":"Approved inputs"},{"label":"Review"},{"label":"Publish"}])
        timeline=page("timeline",milestones=[{"date":"2026-01-02","label":"Start"},{"date":"2026-01-07","label":"Review","detail":"Approved milestone"}])
        data={"unit":"Hours","series":["Planned","Actual"],"rows":[{"label":"Week one","values":[5,7.25]},{"label":"Week two","values":[2,0]},{"label":"Week three","values":[4,8]}]}
        return [flow,timeline,*[page("seriesChart",mode=m,**data) for m in ("line","groupedBar","stackedBar")],
                page("reportTable",headers=["Item","Result"],rows=[["Alpha","Confirmed"],["Beta","Pending"]])]

    def test_reporting_portrait(self):
        from pypdf import PdfReader
        blocks=self.reporting_blocks()
        from copy import deepcopy
        blocks[2]=deepcopy(blocks[2]);blocks[2]["rows"][0]["values"][0]=-4
        result,output=self.render(self.model(blocks,cover=True))
        self.assertEqual(result.returncode,0,result.stderr)
        pages=PdfReader(next(output.glob("*.pdf"))).pages
        self.assertEqual(len(pages),7)
        for page,label in zip(pages,["Example","Approved inputs","2026-01-07","-4","7.25","7.25","Confirmed"]):
            self.assertIn(label,page.extract_text())

    def test_reporting_landscape(self):
        from pypdf import PdfReader
        self.style["page"]["orientation"]="landscape"
        e=self.style["editorial"];e["layout"]="deck";e["canvas"]={"width":1920,"height":1361}
        e["content"]["field"]={"x":289,"y":360,"width":1340,"height":790}
        e["content"].update(kickerY=227,titleY=307)
        e["frame"].update(headerSize=15,footerSize=15,pageNumbers=False)
        result,output=self.render(self.model(self.reporting_blocks(),cover=True))
        self.assertEqual(result.returncode,0,result.stderr)
        pages=PdfReader(next(output.glob("*.pdf"))).pages
        self.assertEqual(len(pages),7)
        for page in pages[3:6]:
            text=page.extract_text()
            for item in ("Planned","Actual","7.25","Week three"):self.assertIn(item,text)

    def test_reporting_validation_and_scale(self):
        from input_model import load_document
        from render_editorial_reporting import bounds
        from decimal import Decimal
        from copy import deepcopy
        blocks=self.reporting_blocks();src=self.root/"invalid.json"
        cases=[]
        for date_value in ("2026-02-31","2025-01-01"):
            b=deepcopy(blocks[1]);b["milestones"][1]["date"]=date_value;cases.append(b)
        for field,value in (("series",["Same","Same"]),("rows",[{"label":"A","values":[1]},{"label":"B","values":[2]}])):
            b=deepcopy(blocks[2]);b[field]=value;cases.append(b)
        b=deepcopy(blocks[3]);b["rows"][0]["values"][0]=-1;cases.append(b)
        b=deepcopy(blocks[-1]);b["rows"][0]=["A","B","C"];cases.append(b)
        for block in cases:
            with self.subTest(block=block):
                src.write_text(json.dumps(self.model([block])))
                with self.assertRaises(ValueError):load_document(src)
        b=blocks[4];b["rows"]=[{"values":[0.1,0.2]},{"values":[0.0,0.2]}]
        self.assertEqual(bounds(b)[1:],(Decimal("0"),Decimal("0.3")))
        b["rows"]=[{"values":[0,0]},{"values":[0,0]}]
        self.assertEqual(bounds(b)[1:],(Decimal("0"),Decimal("1")))

    def test_reporting_exact_decimal_input(self):
        from input_model import load_document
        from decimal import Decimal
        src=self.root/"numeric.json"
        block=self.reporting_blocks()[2]
        text=json.dumps(self.model([block]))
        for token in ("0.1234567890123456789","1e-400","1000000000000.000000000001"):
            src.write_text(text.replace("7.25",token))
            with self.assertRaises(ValueError):load_document(src)
        src.write_text(text.replace("7.25","0.123456789012"))
        doc=load_document(src)
        self.assertEqual(doc["blocks"][0]["rows"][0]["values"][1],Decimal("0.123456789012"))

    def test_reporting_overflow_fails_without_pdf(self):
        block=self.reporting_blocks()[0]
        block["steps"]=[{"label":"Long step","detail":"Long description\n"*13}]*6
        result,output=self.render(self.model([block]))
        self.assertEqual(result.returncode,2,result.stderr)
        self.assertIn("Sequence item exceeds page",result.stderr)
        self.assertFalse(list(output.glob("*.pdf")))


if __name__ == "__main__":
    unittest.main()

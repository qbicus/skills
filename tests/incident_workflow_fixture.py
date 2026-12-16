"""Reproducible *synthetic* operator-led incident walkthrough, not a production log sanitizer.

Run with an empty private output directory. Generated source and work files are
deliberately separated from the final archive. The curator implements only the
known fixture schema; agents must adapt scoping/redaction to each actual case.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DG = ROOT / "skills/document-generation/scripts/document_generation.py"
ANALYZE = ROOT / "skills/investigate-website-incident/scripts/analyze_w3c.py"
HOSTS = {"example.invalid", "www.example.invalid"}
START = "2026-01-15T09:55:00Z"
END = "2026-01-15T10:10:00Z"
IP = "192.0.2.10"
SECRET = "SYNTHETIC_SECRET_DO_NOT_DELIVER"
OTHER = "unrelated.invalid"
FIELDS = "date time cs-host c-ip cs-method cs-uri-stem cs-uri-query cs-username sc-status time-taken"
FIELDS2 = "date time c-ip cs-host cs-method cs-uri-stem cs-uri-query cs-username sc-status time-taken"
LOG = f"""#Software: Fictional W3C fixture
#Fields: {FIELDS}
2026-01-15 09:15:00 example.invalid {IP} GET /old - - 200 5
2026-01-15 09:55:00 example.invalid 198.51.100.1 GET / - - 200 10
2026-01-15 09:59:00 www.example.invalid 198.51.100.1 GET /home - - 200 20
2026-01-15 10:00:00 example.invalid {IP} GET /health token={SECRET} private-user 503 100
2026-01-15 10:01:00 {OTHER} {IP} GET /unrelated - - 500 5
2026-01-15 10:02:00 example.invalid {IP} GET /health - - 503 130
#Fields: {FIELDS2}
2026-01-15 10:03:00 {IP} example.invalid GET /health - - 502 160
2026-01-15 10:05:00 198.51.100.1 www.example.invalid GET / - - 200 25
2026-01-15 10:09:59 198.51.100.1 example.invalid GET / - - 200 30
2026-01-15 10:10:00 {IP} example.invalid GET /boundary - - 200 5
#Fields: date time c-ip cs-uri-stem sc-status
2026-01-15 10:04:00 {IP} /ambiguous 503
broken fixture row
"""
EDGE_FIELDS = ["utc", "host", "ip", "method", "path", "query", "status", "ray", "action"]
EDGE = [
    ["2026-01-15T10:00:00Z","example.invalid",IP,"GET","/health",SECRET,"503","fictional-ray-1","allow"],
    ["2026-01-15T10:01:00Z",OTHER,IP,"GET","/unrelated","","500","fictional-ray-2","allow"],
    ["2026-01-15T10:02:00Z","example.invalid",IP,"GET","/health","","503","fictional-ray-3","allow"],
    ["2026-01-15T10:03:00Z","example.invalid",IP,"GET","/health","","502","fictional-ray-4","allow"],
    ["2026-01-15T10:05:00Z","www.example.invalid","198.51.100.1","GET","/","","200","fictional-ray-5","allow"],
    ["2026-01-15T10:10:00Z","example.invalid",IP,"GET","/boundary","","200","fictional-ray-6","allow"],
]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cli(script, *args):
    return json.loads(subprocess.run([sys.executable,str(script),*map(str,args)],
                                     check=True,capture_output=True,text=True).stdout)


def curate_w3c(source, target):
    # Fixture-specific scope: trusted host field, known aliases, half-open UTC window.
    # Preserve row order and schema headers for all retained records. Replace query/user values.
    fields = None
    pending = []
    output = []
    counts = dict(retained=0, unrelated=0, outside=0, ambiguous=0, malformed=0, redacted=0)
    for line in source.read_text().splitlines():
        if line.startswith("#Fields:"):
            fields = line.split()[1:]
            pending = [line]
            continue
        if line.startswith("#"):
            output.append(line)
            continue
        values = line.split()
        if fields is None or len(values) != len(fields):
            counts["malformed"] += 1
            continue
        row = dict(zip(fields, values))
        if not START <= row["date"]+"T"+row["time"]+"Z" < END:
            counts["outside"] += 1
            continue
        if "cs-host" not in row:
            counts["ambiguous"] += 1
            continue
        if row["cs-host"] not in HOSTS:
            counts["unrelated"] += 1
            continue
        for key in ("cs-uri-query", "cs-username"):
            if row[key] != "-":
                row[key] = "-"
                counts["redacted"] += 1
        output.extend(pending)
        pending = []
        output.append(" ".join(row[k] for k in fields))
        counts["retained"] += 1
    target.write_text("\n".join(output)+"\n")
    return counts


def write_csv(path, rows, fields):
    with path.open("w",newline="",encoding="utf-8") as f:
        writer=csv.writer(f);writer.writerow(fields);writer.writerows(rows)


def archive(root, dest):
    files=sorted(p for p in root.rglob("*") if p.is_file())
    checks={p.relative_to(root).as_posix():sha(p) for p in files}
    sums="".join(f"{h}  {n}\n" for n,h in checks.items())
    (root/"SHA256SUMS").write_text(sums)
    with zipfile.ZipFile(dest,"w",zipfile.ZIP_DEFLATED) as z:
        for p in files+[root/"SHA256SUMS"]:
            z.write(p,p.relative_to(root).as_posix())
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None
        assert set(z.namelist()) == set(checks)|{"SHA256SUMS"}
        for n,h in checks.items():
            assert hashlib.sha256(z.read(n)).hexdigest()==h
        for n in z.namelist():
            assert SECRET.encode() not in z.read(n)
            assert OTHER.encode() not in z.read(n)
            assert b"private-user" not in z.read(n)
    return list(checks)


def model(name, blocks, cover=False):
    return {"schemaVersion":1,"title":name,"subtitle":"Synthetic training exercise — not operational evidence",
            "classification":"Fictional example","footerText":"Training only","documentLabel":"EXAMPLE-056",
            "cover":cover,"blocks":blocks}


def p(text): return {"type":"paragraph","text":text}
def h(text): return {"type":"heading","level":1,"text":text}
def warning(text): return {"type":"callout","title":"Evidence limitation","text":text,"variant":"warning"}


def exercise(base, template_root=None, fmt="pdf"):
    base.mkdir(parents=True,exist_ok=False)
    raw=base/"originals";raw.mkdir()
    internal=base/"curated";internal.mkdir()
    external=base/"provider";external.mkdir()
    models=base/"models";models.mkdir()
    (raw/"shared-w3c.log").write_text(LOG)
    write_csv(raw/"edge.csv",EDGE,EDGE_FIELDS)
    original={x.name:sha(x) for x in raw.iterdir()}
    counts=curate_w3c(raw/"shared-w3c.log",internal/"website-w3c.log")
    assert counts==dict(retained=7,unrelated=1,outside=2,ambiguous=1,malformed=1,redacted=2),counts
    scoped=[r for r in EDGE if r[1] in HOSTS and START<=r[0]<END]
    safe=[r[:5]+[""]+r[6:] for r in scoped]
    write_csv(internal/"edge-scoped.csv",safe,EDGE_FIELDS)
    analysis=cli(ANALYZE,internal/"website-w3c.log","--start",START,"--end",END)
    assert analysis["matched"]==7 and analysis["status_counts"]=={"200":4,"503":2,"502":1}
    analysis["files"][0]["file"]="website-w3c.log"  # Avoid internal absolute paths in copies.
    (internal/"origin-summary.json").write_text(json.dumps(analysis,indent=2))
    (internal/"monitoring.txt").write_text("Synthetic example.invalid monitoring: 10:00 UTC DOWN; 10:05 UTC UP.\n")
    # Mock dashboard screenshot: scope/UTC visible, no real account or proprietary interface.
    from PIL import Image,ImageDraw
    im=Image.new("RGB",(880,320),"white");d=ImageDraw.Draw(im)
    for i,line in enumerate(["SYNTHETIC EDGE DASHBOARD (training, not Cloudflare UI)",
        "Host: example.invalid and www.example.invalid", "UTC: 2026-01-15 09:55-10:10 (end exclusive)",
        "Export: 4 scoped records; 3 errors; 1 success", "Coverage: selected export only, completeness unverified"]):
        d.text((24,26+i*48),line,fill="#18324a",font=ImageDraw.ImageDraw(im).getfont())
    im.save(internal/"edge-screenshot.png")
    # Provider attachment narrower than internal archive: only vetted /health requests from the source.
    provider=[r[:5]+r[6:] for r in safe if r[2]==IP and r[4]=="/health"]
    write_csv(external/"provider-requests.csv",provider,[x for x in EDGE_FIELDS if x!="query"])
    (external/"readme.txt").write_text("Fictional provider attachment: 3 selected requests; no query strings, credentials, or internal logs. Not for sending.\n")
    provider_members=archive(external,base/"EXAMPLE-056-provider-evidence.zip")
    limitations="Synthetic monitoring and origin errors establish the availability symptom, not cause. Edge export completeness and historical process auditing are unavailable; compromise is not assessable."
    technical=model("Website availability incident",[
      h("Scope and impact"),p("example.invalid and www.example.invalid. 10:00–10:05 UTC monitoring outage (5 minutes); recovery reported by monitoring. Scope window 09:55–10:10 UTC, end exclusive."),
      h("Evidence reconciliation"),{"type":"table","headers":["Evidence","Retained","Excluded"],"rows":[["Origin W3C","7 (3 errors, 4 success)","5"],["Edge export","4 (3 errors, 1 success)","2"]]},
      p("Origin exclusions: 1 unrelated host, 2 outside the window, 1 ambiguous host and 1 malformed row. Two sensitive fields redacted. Edge exclusions: 1 unrelated host and 1 outside the window. Counts are separate populations."),
      warning(limitations),h("Actions"),p("Review origin error telemetry and audit coverage. Proposed provider review requires operator approval and a verified recipient. Do not send the internal evidence archive."),h("Evidence register"),p("website-w3c.log; origin-summary.json; edge-scoped.csv; edge-screenshot.png; monitoring.txt; evidence-manifest.md; SHA256SUMS.")],True)
    executive=model("Executive summary",[
        h("Impact and recovery"),p("Monitoring reported 5 minutes of unavailability (10:00–10:05 UTC); recovery reported at 10:05 UTC. The scoped origin logs contain 7 requests, including 3 HTTP errors."),
        warning(limitations),h("Next steps"),p("Review origin telemetry and audit coverage; confirm provider contact and obtain approval before escalation.")])
    actions=model("Post-incident actions",[
      h("Proposed provider review"),p("Priority: normal. Status: awaiting approval. Owner and due date: to confirm. Destination: support@example.invalid (fictional placeholder, NOT verified; do not send)."),
      h("Email template"),p("To: support@example.invalid (placeholder)"),p("Subject: Synthetic incident EXAMPLE-056 — request for review"),
      p("Message: Hello, please review three fictional HTTP error records for the stated UTC window and advise what additional diagnostics would be needed. Please confirm receipt and provide a case reference. Thank you."),
      p("Attachments: EXAMPLE-056-provider-evidence.zip (three sanitized fictional requests). Do not attach the internal archive."),
      warning("Training only. Before a real submission, verify the official reporting channel, obtain operator approval and confirm attachment privacy. Record acknowledgement and follow-up.")])
    reports=internal/"reports";results=[]
    for name,obj,kind in [("incident-report",technical,fmt),("executive-summary",executive,fmt),("post-incident-actions",actions,"pdf")]:
        path=models/(name+".json");path.write_text(json.dumps(obj))
        args=(["--templates-root",template_root] if template_root else [])+["render","--input",path,"--profile","incident","--format",kind,"--output-dir",reports,"--basename",name]
        if name=="executive-summary":args+=["--max-pdf-pages","1"]
        results.append(cli(DG,*args))
    assert len({r["branding"]["styleSha256"] for r in results})==1
    expected={"incident-report.pdf","executive-summary.pdf","post-incident-actions.pdf"}
    if fmt=="both":expected|={"incident-report.docx","executive-summary.docx"}
    assert {p.name for p in reports.iterdir()}==expected
    (internal/"evidence-manifest.md").write_text(
        f"# EXAMPLE-056 — synthetic evidence manifest\n\nScope: example.invalid and www.example.invalid; UTC [{START}, {END}). No real clients or operational data.\n"
        f"Original W3C SHA-256: {original['shared-w3c.log']}\nOriginal edge CSV SHA-256: {original['edge.csv']}\n"
        "W3C: 12 rows, 7 retained (3 errors and 4 successes), 5 excluded: 1 unrelated website, 2 out of window, 1 ambiguous host, 1 malformed. Two field values redacted. Original order and retained field schemas preserved.\n"
        "Edge: 6 rows, 4 retained, 2 excluded (one other site, one outside window); query fields removed. Synthetic scoped screenshot only. Edge and origin counts not added. No complete process/audit history.\n"
        "Separate provider attachment has only 3 selected source-IP health records and is not included in the internal archive. No actual provider contacted.\n"
        "Files: website-w3c.log, edge-scoped.csv, origin-summary.json, monitoring.txt, edge-screenshot.png, reports/, SHA256SUMS. Original files and models are not delivered.\n")
    members=archive(internal,base/"EXAMPLE-056-evidence.zip")
    assert original=={x.name:sha(x) for x in raw.iterdir()}
    assert len(provider)==3 and len(scoped)==4
    return {"origin":counts,"edge_retained":len(scoped),"edge_excluded":len(EDGE)-len(scoped),
            "provider_records":len(provider),"archive_members":members,"provider_members":provider_members,
            "originals_unchanged":True,"reports":results}


if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("output",type=Path);a.add_argument("--templates-root",type=Path)
    a.add_argument("--format",choices=("pdf","both"),default="pdf")
    args=a.parse_args()
    print(json.dumps(exercise(args.output,args.templates_root,args.format),indent=2))

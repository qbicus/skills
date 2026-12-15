#!/usr/bin/env python3
"""Read Windows W3C logs using changing #Fields headers; output JSON summaries."""
import argparse, collections, datetime as dt, json
from pathlib import Path

def utc(s):
    v=dt.datetime.fromisoformat(s.replace("Z","+00:00"))
    if v.tzinfo is None: raise ValueError("Explicit UTC offset required")
    return v.astimezone(dt.timezone.utc)

def analyze(paths, start=None, end=None, ip=None, client_field="c-ip"):
    counters={k:collections.Counter() for k in ("minute","status","client","path","user_agent")}
    quality=collections.Counter(); bounds=[]; slow=0; matching=0
    first=last=None; max_ms=None; file_summaries=[]
    for p in paths:
        fields=None; q=collections.Counter()
        with Path(p).open(encoding="utf-8-sig",errors="replace") as f:
            for line in f:
                line=line.strip()
                if not line: continue
                if line.startswith("#Fields:"):
                    fields=line.split()[1:]; continue
                if line.startswith("#"): continue
                q["data_rows"]+=1
                parts=line.split()
                if not fields or len(parts)!=len(fields):
                    q["malformed"]+=1; continue
                row=dict(zip(fields,parts))
                try: t=utc(row["date"]+"T"+row["time"]+"Z")
                except (KeyError,ValueError):
                    q["bad_timestamp"]+=1; continue
                if (start and t<start) or (end and t>=end): continue
                q["in_window"]+=1
                client=row.get(client_field)
                if client in (None,"-",""): q["missing_client"]+=1
                if ip and client!=ip: continue
                matching+=1; q["matched"]+=1
                first=t if first is None else min(first,t)
                last=t if last is None else max(last,t)
                counters["minute"][t.strftime("%Y-%m-%dT%H:%MZ")]+=1
                for name,field in [("status","sc-status"),("client",client_field),("path","cs-uri-stem"),("user_agent","cs(User-Agent)")]:
                    counters[name][row.get(field,"(missing)")]+=1
                try:
                    ms=int(row["time-taken"])
                    if ms<0: raise ValueError()
                    slow+=ms>=10000
                    max_ms=ms if max_ms is None else max(max_ms,ms)
                except (ValueError,KeyError): q["missing_or_bad_time_taken"]+=1
        quality.update(q); file_summaries.append({"file":str(p),"quality":dict(q)})
    fmt=lambda t: t.isoformat().replace("+00:00","Z") if t else None
    return {"start_inclusive":fmt(start),"end_exclusive":fmt(end),"client_field":client_field,"ip_filter":ip,"matched":matching,"first_utc":fmt(first),"last_utc":fmt(last),"quality":dict(quality),"files":file_summaries,"minute_counts":dict(sorted(counters["minute"].items())),"status_counts":dict(counters["status"]),"top_clients":counters["client"].most_common(20),"top_paths":counters["path"].most_common(20),"top_user_agents":counters["user_agent"].most_common(20),"requests_ge_10s":slow,"max_time_taken_ms":max_ms,"notes":["No deduplication; overlapping log copies can inflate counts.","Selected client field must be trusted.","URLs and user agents can contain sensitive data; internal use only. No raw query strings exported."]}
def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("logs",nargs="+"); a.add_argument("--start",type=utc); a.add_argument("--end",type=utc)
    a.add_argument("--ip"); a.add_argument("--client-field",default="c-ip")
    args=a.parse_args()
    if args.start and args.end and args.end<=args.start: a.error("end must follow start")
    print(json.dumps(analyze(args.logs,args.start,args.end,args.ip,args.client_field),indent=2))
if __name__=="__main__": main()

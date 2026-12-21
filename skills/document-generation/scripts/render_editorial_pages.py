"""Explicit, bounded one-idea editorial pages.

These blocks never infer wording or status from data. A page is measured before
painting; overflow is rejected rather than shrinking text or dropping evidence.
"""
from document_generation import require


def balanced_title(l,text,size,tracking):
    lines=l.wrap(text,"display",size,l.width,tracking)
    # Choose the most balanced legal two-line split, instead of leaving a
    # single word at the end of an automatically wrapped hero title.
    if len(lines)==2 and "\n" not in text and "\r" not in text:
        words=text.split();candidates=[]
        for i in range(1,len(words)):
            pair=[" ".join(words[:i])," ".join(words[i:])]
            widths=[l.pdf.width(v,"display",size,tracking) for v in pair]
            if max(widths)<=l.width:candidates.append((abs(widths[0]-widths[1]),pair))
        if candidates:lines=min(candidates,key=lambda v:v[0])[1]
    return lines


def statement(l,b):
    l.page("dark")
    e=l.e["statement"];p=l.palette;size=e["titleSize"];lead=e["titleLineHeight"];tracking=e["titleTracking"]
    titles=balanced_title(l,b["title"],size,tracking)
    ss=e["standfirstSize"];sl=e["standfirstLineHeight"]; gap=e["ruleGap"]
    lines=l.wrap(b["standfirst"],"displayItalic",ss,l.width*.84)
    require(len(titles)<=2 and len(lines)<=2,"Statement requires at most two lines each of title and standfirst")
    # Centre the actual stack, biased upward per the approved optical offset.
    height=size*.75+(len(titles)-1)*lead+2*gap+ss*.8+(len(lines)-1)*sl
    y=l.h/2+e["opticalCenterYOffset"]-height/2+size*.75
    rule=y+(len(titles)-1)*lead+gap
    end=rule+gap+ss*.8+(len(lines)-1)*sl
    require(y-size*.75>l.frame["inset"]+l.frame["outlineSize"]["height"] and end<l.bottom,"Statement stack exceeds usable page")
    l.fixed_lines(titles,"display",size,lead,l.x,y,l.width,p["statementInk"],"center",tracking,True)
    rw=e["ruleWidth"];l.pdf.line((l.w-rw)/2,rule,(l.w+rw)/2,rule,p["statementInk"])
    l.fixed_lines(lines,"displayItalic",ss,sl,l.x+l.width*.08,rule+gap+ss*.8,l.width*.84,p["statementInk"],"center")


def closing(l,b):
    l.surface("cover")
    e=l.e["closing"];cover=l.e["cover"];p=l.palette
    l.centered_art("outline",e["outlineTop"],e["outlineSize"])
    l.centered_art("wordmark",l.h-cover["wordmarkBottomOffset"],cover["wordmarkSize"])
    l.confidential_mark()
    l.pdf.mark_furniture()
    ts=e["titleSize"];lead=e["titleLineHeight"];tr=e["titleTracking"]
    title=balanced_title(l,b["title"],ts,tr)
    label=l.wrap(b["label"],"bodyMedium",e["labelSize"],l.width)
    body=l.wrap(b.get("text",""),"bodyLight",e["bodySize"],l.width) if b.get("text") else []
    require(len(title)<=2 and len(label)<=2 and len(body)<=3,"Closing text exceeds dedicated layout")
    # Use the same proportional anchor in both A4 orientations.
    y=l.h*.43-(len(title)-1)*lead/2
    ly=max(l.h*.575,y+(len(title)-1)*lead+e["labelSize"]*2.8)
    by=ly+len(label)*e["labelSize"]*1.35+e["bodySize"]*.5
    require(y-ts>e["outlineTop"]+e["outlineSize"]["height"] and by+len(body)*e["bodySize"]*1.35<l.h-cover["wordmarkBottomOffset"]-20,"Closing content overlaps artwork")
    l.fixed_lines(title,"display",ts,lead,l.x,y,l.width,align="center",tracking=tr,gradient=True)
    l.fixed_lines(label,"bodyMedium",e["labelSize"],e["labelSize"]*1.35,l.x,ly,l.width,align="center")
    l.fixed_lines(body,"bodyLight",e["bodySize"],e["bodySize"]*1.35,l.x,by,l.width,align="center")


def light_header(l,b):
    l.page()
    c=l.c
    if b.get("category"):
        from render_editorial_creative import pill
        pill(l,b["category"])
    # The title slot is deliberately fixed; arbitrary long titles should be
    # shortened by the author rather than colliding with the content field.
    require(len(b["kicker"].splitlines())==1 and l.pdf.width(b["kicker"],"bodyMedium",c["kickerSize"])<=l.width,"Editorial kicker must fit one line")
    require(len(b["title"].splitlines())==1 and l.pdf.width(b["title"],"display",c["titleSize"])<=l.width,"Editorial page title must fit one line")
    l.draw(b["kicker"],"bodyMedium",c["kickerSize"],l.x,c["kickerY"],l.width,l.palette["accent"])
    l.draw(b["title"],"display",c["titleSize"],l.x,c["titleY"],l.width)
    bottom=l.bottom
    note=b.get("note")
    if note:
        size=c["captionSize"];lines=l.wrap(note,"bodyItalic",size,l.width)
        require(len(lines)<=2,"Editorial note must fit two lines")
        bottom-=len(lines)*size*1.35+l.gap
        return bottom,(lines,size)
    return bottom,None


def finish_note(l,note):
    if note:
        lines,size=note
        l.fixed_lines(lines,"bodyItalic",size,size*1.35,l.x,l.bottom-(len(lines)-1)*size*1.35-size*.3,l.width,l.palette["muted"],"center")


def cards(l,b,bottom,dark=False):
    p=l.palette;c=l.c;pad=c["cardPadding"];n=len(b["cards"]);w=(l.width-(n-1)*l.gap)/n
    inner=w-2*pad;h=bottom-l.top
    labelsize=c["tableHeaderSize"];bodysize=c["tableSize"];pullsize=c["captionSize"]*1.25
    figure=84 if l.deck else 72
    plans=[]
    for card in b["cards"]:
        label=l.wrap(card["label"],"bodyMedium",labelsize,inner)
        value=l.wrap(card["value"],"display",figure,inner)
        pull=l.wrap(card["pull"],"displayItalic",pullsize,inner) if card.get("pull") else []
        body=l.wrap(card["text"],"bodyLight",bodysize,inner)
        require(len(value)<=2,"Card figure must fit two lines")
        plans.append((label,value,pull,body))
    # Shared vertical bands align every card independently of text length.
    labelh=max(len(a)*labelsize*1.3 for a,_,_,_ in plans)
    valueh=max(len(a)*figure*1.12 for _,a,_,_ in plans)
    pullh=max(len(a)*pullsize*1.3 for _,_,a,_ in plans)
    bodyh=max(len(a)*bodysize*1.35 for _,_,_,a in plans)
    free=h-2*pad-labelh-valueh-pullh-bodyh
    require(free>=2*l.gap,"Editorial card content exceeds page; shorten or split the grid")
    gap=free/3
    for i,(label,value,pull,body) in enumerate(plans):
        x=l.x+i*(w+l.gap);tx=x+pad;y=l.top+pad
        l.pdf.rect(x,l.top,w,h,l.e.get("creativePalette",{}).get("darkCard",p["interface"]) if dark else p["card"],c["cardRadius"])
        l.fixed_lines(label,"bodyMedium",labelsize,labelsize*1.3,tx,y+labelsize*.85,inner,l.e.get("creativePalette",{}).get("darkLabel",p["partial"]) if dark else p["accent"])
        y+=labelh+gap
        l.fixed_lines(value,"display",figure,figure*1.12,tx,y+figure*.85,inner,p["statementInk"] if dark else None)
        y+=valueh+gap
        l.fixed_lines(pull,"displayItalic",pullsize,pullsize*1.3,tx,y+pullsize*.85,inner,p["statementInk"] if dark else None)
        y+=pullh+gap
        l.fixed_lines(body,"bodyLight",bodysize,bodysize*1.35,tx,y+bodysize*.85,inner,p["statementInk"] if dark else None)


def status_table(l,b,bottom):
    p=l.palette;c=l.c;n=len(b["headers"]);column=l.width/n;pad=min(16,column*.08)
    ts=c["tableSize"];hs=c["tableHeaderSize"];ps=min(hs,20.65);lead=ts*1.3;status=b["statusColumn"]
    heads=[l.wrap(a,"bodyMedium",hs,column-2*pad) for a in b["headers"]]
    headh=max(len(a)*hs*1.3 for a in heads)+2*pad
    plans=[]
    for row in b["rows"]:
        cells=[]
        for i,value in enumerate(row["cells"]):
            if i==status:
                tw=l.pdf.width(value,"bodyMedium",ps)
                require("\n" not in value and tw+4*pad<=column,"Status pill text exceeds column")
                cells.append([value])
            else:cells.append(l.wrap(value,"bodyRegular",ts,column-2*pad))
        plans.append((cells,row["tone"],max(max(len(a)*lead for a in cells),ps*1.8)+2*pad))
    free=bottom-l.top-headh-sum(h for _,_,h in plans)
    require(free>=0,"Status table exceeds page; split rows into another page")
    y=l.top
    for i,head in enumerate(heads):
        l.fixed_lines(head,"bodyMedium",hs,hs*1.3,l.x+i*column+pad,y+pad+hs*.85,column-2*pad,p["accent"])
    y+=headh;l.pdf.line(l.x,y,l.x+l.width,y,p["rule"])
    for cells,tone,minimum in plans:
        h=minimum+free/len(plans)
        for i,lines in enumerate(cells):
            x=l.x+i*column+pad
            if i==status:
                fill,ink={"positive":(p["interface"],p["paper"]),"partial":(p["partial"],p["partialInk"]),"negative":(p["card"],p["ink"])}[tone]
                pw=l.pdf.width(lines[0],"bodyMedium",ps)+2*pad;ph=ps*1.8;py=y+(h-ph)/2
                if tone=="negative":
                    l.pdf.rect(x,py,pw,ph,p["rule"],ph/2)
                    l.pdf.rect(x+1,py+1,pw-2,ph-2,fill,ph/2)
                else:l.pdf.rect(x,py,pw,ph,fill,ph/2)
                l.draw(lines[0],"bodyMedium",ps,x,py+ph*.67,pw,ink,"center")
            else:
                baseline=y+(h-len(lines)*lead)/2+ts*.85
                l.fixed_lines(lines,"bodyRegular",ts,lead,x,baseline,column-2*pad)
        y+=h;l.pdf.line(l.x,y,l.x+l.width,y,p["rule"])


def summary(l,b,bottom):
    p=l.palette;c=l.c;numw=min(100,l.width*.13);width=l.width-numw-l.gap
    ts=c["bodySize"];ls=c["headingSize"]*.8;lead=c["bodyLineHeight"]
    plans=[]
    for item in b["items"]:
        labels=l.wrap(item["label"],"bodyMedium",ls,width);body=l.wrap(item["text"],"bodyLight",ts,width)
        h=len(labels)*ls*1.3+len(body)*lead+2*l.gap
        plans.append((labels,body,max(h,70)))
    extra=bottom-l.top-sum(h for _,_,h in plans)
    require(extra>=0,"Summary exceeds page; split items into another page")
    y=l.top
    for i,(labels,body,h) in enumerate(plans,1):
        h+=extra/len(plans);content=len(labels)*ls*1.3+len(body)*lead
        start=y+(h-content)/2; x=l.x+numw+l.gap
        l.draw(f"{i:02}","display",56,l.x,start+52,numw,p["accent"])
        l.fixed_lines(labels,"bodyMedium",ls,ls*1.3,x,start+ls*.85,width)
        l.fixed_lines(body,"bodyLight",ts,lead,x,start+len(labels)*ls*1.3+ts*.85,width)
        y+=h
        if i<len(plans):l.pdf.line(l.x,y,l.x+l.width,y,p["rule"])


def render_page(l,b):
    kind=b["type"]
    if kind=="statement":statement(l,b);return
    if kind=="closing":closing(l,b);return
    from input_model import CREATIVE_BLOCKS
    if kind in CREATIVE_BLOCKS:
        from render_editorial_creative import render_creative
        render_creative(l,b);return
    bottom,note=light_header(l,b)
    from render_editorial_diagrams import DIAGRAMS
    from render_editorial_reporting import REPORTS
    {"cardGrid":cards,"statusTable":status_table,"summaryPage":summary,**DIAGRAMS,**REPORTS}[kind](l,b,bottom)
    finish_note(l,note)

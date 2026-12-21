"""Private creative layouts. Supplied imagery only; no fetching or invented copy."""
from document_generation import require
from render_editorial_pages import balanced_title,light_header,finish_note,cards


def pill(l,label):
    size=l.c["tableHeaderSize"];w=l.pdf.width(label,"bodyMedium",size)+42;h=size*1.65
    y=l.c["kickerY"]-l.c["kickerSize"]-h-12
    require(len(label.splitlines())==1 and w<=l.width*.7 and y>=l.frame["inset"],"Category pill does not fit header")
    x=(l.w-w)/2;l.pdf.rect(x,y,w,h,l.palette["interface"],h/2)
    l.draw(label,"bodyMedium",size,x,y+h*.68,w,l.palette["paper"],"center")


def introducing(l,b):
    l.page("dark");p=l.palette;e=l.e["statement"];c=l.c
    ts=e["titleSize"];tl=e["titleLineHeight"];tr=e["titleTracking"];bs=c["bodySize"]*1.2;bl=bs*1.3
    titles=balanced_title(l,b["title"],ts,tr)
    labels=l.wrap(b["label"],"bodyMedium",bs,l.width*.84)
    body=l.wrap(b["text"],"bodyLight",bs,l.width*.84)
    urls=l.wrap(b["url"],"bodyLight",bs*.8,l.width*.84) if b.get("url") else []
    require(len(titles)<=2 and len(labels)<=2 and len(urls)<=1,"Introducing headline, label or URL exceeds its field")
    gap=l.gap*1.3;height=len(titles)*tl+len(labels)*bl+len(body)*bl+len(urls)*bl+gap*(3 if urls else 2)
    require(height<=l.bottom-l.top,"Introducing content exceeds dedicated page")
    y=l.top+(l.bottom-l.top-height)/2
    l.fixed_lines(titles,"display",ts,tl,l.x,y+ts*.85,l.width,p["statementInk"],"center",tr,True);y+=len(titles)*tl+gap
    x=l.x+l.width*.08;w=l.width*.84
    l.fixed_lines(labels,"bodyMedium",bs,bl,x,y+bs*.85,w,p["statementInk"],"center");y+=len(labels)*bl+gap
    l.fixed_lines(body,"bodyLight",bs,bl,x,y+bs*.85,w,p["statementInk"],"center");y+=len(body)*bl+gap
    l.fixed_lines(urls,"bodyLight",bs*.8,bl,x,y+bs*.7,w,l.e.get("creativePalette",{}).get("link",p["statementInk"]),"center")


def dark_header(l,b):
    l.page("dark");c=l.c;p=l.palette
    require(len(b["kicker"].splitlines())==1 and l.pdf.width(b["kicker"],"bodyMedium",c["kickerSize"])<=l.width,"Dark kicker must fit one line")
    require(len(b["title"].splitlines())==1 and l.pdf.width(b["title"],"display",c["titleSize"])<=l.width,"Dark title must fit one line")
    l.draw(b["kicker"],"bodyMedium",c["kickerSize"],l.x,c["kickerY"],l.width,p["statementInk"],"center")
    l.draw(b["title"],"display",c["titleSize"],l.x,c["titleY"],l.width,p["statementInk"],"center",gradient=True)
    bottom=l.bottom;note=None
    if b.get("note"):
        size=c["captionSize"];lines=l.wrap(b["note"],"bodyItalic",size,l.width)
        require(len(lines)<=2,"Dark note exceeds two lines")
        bottom-=len(lines)*size*1.35+l.gap;note=(lines,size)
    return bottom,note


def concept(l,b):
    bottom,_=dark_header(l,b)
    size=l.c["captionSize"];lines=l.wrap(b["caption"],"bodyLight",size,l.width)
    require(len(lines)<=2,"Concept caption exceeds two lines")
    height=bottom-l.top-l.gap-len(lines)*size*1.35
    require(height>80,"Concept artwork has no usable field")
    l.user_art(b["artwork"],l.x+l.width*.1,l.top,l.width*.8,height)
    l.fixed_lines(lines,"bodyLight",size,size*1.35,l.x,l.top+height+l.gap+size*.85,l.width,l.palette["statementInk"],"center")


def moodboard(l,b,bottom):
    tiles=b["tiles"];n=len(tiles);cols=3 if l.deck and n in (3,5,6) else 2;rows=(n+cols-1)//cols
    gap=l.gap;w=(l.width-(cols-1)*gap)/cols;rh=(bottom-l.top-(rows-1)*gap)/rows
    size=l.c["captionSize"];plans=[l.wrap(tile["caption"],"bodyRegular",size,w) for tile in tiles]
    require(all(len(lines)<=2 for lines in plans),"Moodboard caption exceeds two lines")
    cap=max(map(len,plans))*size*1.25+gap*.3;ih=rh-cap
    require(ih>=90,"Moodboard images too small; split the grid")
    for i,(tile,lines) in enumerate(zip(tiles,plans)):
        row,col=divmod(i,cols);count=min(cols,n-row*cols)
        x=l.x+(l.width-(count*w+(count-1)*gap))/2+col*(w+gap);y=l.top+row*(rh+gap)
        l.user_art(tile,x,y,w,ih,"crop")
        l.fixed_lines(lines,"bodyRegular",size,size*1.25,x,y+ih+gap*.3+size*.82,w,align="center")


def quotes(l,b,bottom):
    p=l.palette;size=l.c["headingSize"];attr=l.c["tableHeaderSize"];lead=size*1.28
    plans=[]
    for q in b["quotes"]:
        a=l.wrap(q["quote"],"displayItalic",size,l.width*.84);z=l.wrap(q["attribution"],"bodyMedium",attr,l.width*.84)
        require(len(z)<=2,"Quote attribution exceeds two lines")
        h=len(a)*lead+len(z)*attr*1.3+l.gap
        plans.append((a,z,h))
    field=bottom-l.top;extra=field-sum(h for _,_,h in plans)
    require(extra>=0,"Quotes exceed page; split into separate pages")
    y=l.top
    for i,(a,z,h) in enumerate(plans):
        row=h+extra/len(plans);x=l.x+l.width*.08;w=l.width*.84;start=y+(row-h)/2
        l.fixed_lines(a,"displayItalic",size,lead,x,start+size*.85,w,align="center")
        l.fixed_lines(z,"bodyMedium",attr,attr*1.3,x,start+len(a)*lead+l.gap+attr*.85,w,p["accent"],"center")
        y+=row
        if i<len(plans)-1:l.pdf.line(l.x+l.width*.2,y,l.x+l.width*.8,y,p["rule"])


def keywords(l,b,bottom):
    size=l.c["headingSize"];role="displayItalic";p=l.palette
    # Keep phrase boundaries; wrap whole supplied phrases into balanced rows.
    rows=[];row=[];used=0;gap=size*.9
    for word in b["keywords"]:
        w=l.pdf.width(word,role,size)
        require(len(word.splitlines())==1 and w<=l.width,"Keyword exceeds a line")
        if row and used+gap+w>l.width:rows.append(row);row=[];used=0
        used+=(gap if row else 0)+w;row.append((word,w))
    if row:rows.append(row)
    lead=size*1.8;require(len(rows)*lead<=bottom-l.top,"Keyword list exceeds page")
    y=l.top+(bottom-l.top-len(rows)*lead)/2+size*.9
    for row in rows:
        total=sum(w for _,w in row)+gap*(len(row)-1);x=l.x+(l.width-total)/2
        for i,(word,w) in enumerate(row):
            l.draw(word,role,size,x,y,w+1,p["ink"]);x+=w
            if i<len(row)-1:
                l.pdf.rect(x+gap/2-2,y-size*.25,4,4,p["accent"],2);x+=gap
        y+=lead


def render_creative(l,b):
    kind=b["type"]
    if kind=="introducing":introducing(l,b);return
    if kind=="concept":concept(l,b);return
    if kind=="darkCards":
        bottom,note=dark_header(l,b);cards(l,b,bottom,True)
        if note:
            lines,size=note
            l.fixed_lines(lines,"bodyItalic",size,size*1.35,l.x,l.bottom-(len(lines)-1)*size*1.35-size*.3,l.width,l.palette["statementInk"],"center")
        return
    bottom,note=light_header(l,b)
    {"moodboard":moodboard,"quotePage":quotes,"keywordPage":keywords}[kind](l,b,bottom)
    finish_note(l,note)

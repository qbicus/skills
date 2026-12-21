"""Bounded vector diagrams. All scores, coordinates and memberships are supplied.

Values are explicit normalized coordinates (0–100), not inferred scores.
Labels and numerical values are also rendered as searchable evidence.
"""
from math import cos,sin,pi,acos
from document_generation import require


def palette(l):
    p=l.palette
    return l.e.get("diagramPalette",{"dial":[p["muted"],p["interface"],p["rule"],p["partial"],p["accent"]],
                                      "track":p["partial"],"tick":p["accent"],"lens":p["card"]})


def arc(x,y,r,start,end,n=48):
    return [(x+r*cos(start+(end-start)*i/n),y+r*sin(start+(end-start)*i/n)) for i in range(n+1)]


def circle(l,x,y,r,fill=None,stroke=None):
    l.pdf.polygon(arc(x,y,r,0,2*pi,72),fill,stroke)


def one(l,text,role,size,w):
    require(len(text.splitlines())==1 and l.pdf.width(text,role,size)<=w,
            "Diagram label exceeds one line; shorten the label or split the diagram")


def fit(l,text,role,size,w,maxlines=2):
    lines=l.wrap(text,role,size,w)
    require(len(lines)<=maxlines,"Diagram label exceeds its field; shorten or split the diagram")
    return lines


def mark(l,x,y,index,highlight,r=17):
    p=l.palette;fill=p["accent"] if highlight else p["interface"]
    circle(l,x,y,r,fill)
    l.draw(str(index),"bodyMedium",r*1.05,x-r,y+r*.35,2*r,p["paper"],"center")


def sliders(l,b,bottom):
    p=l.palette;d=palette(l);size=l.c["tableHeaderSize"];rows=b["rows"]
    leftw=l.width*.24;track=l.width*.45;tx=l.x+(l.width-track)/2;rightx=tx+track+l.gap
    h=(bottom-l.top)/len(rows);require(h>=104,"Too many slider rows for this page")
    for j,row in enumerate(rows):
        y=l.top+j*h;cy=y+max(25,(h-100)/2+25)
        a=fit(l,row["left"],"bodyMedium",size,leftw);z=fit(l,row["right"],"bodyMedium",size,leftw)
        l.fixed_lines(a,"bodyMedium",size,size*1.15,l.x,cy-(len(a)-1)*size*.6+size*.3,leftw,align="right")
        l.fixed_lines(z,"bodyMedium",size,size*1.15,rightx,cy-(len(z)-1)*size*.6+size*.3,l.x+l.width-rightx)
        l.pdf.rect(tx,cy-7,track,14,d["track"],7)
        for t in (0,.25,.5,.75,1):l.pdf.line(tx+track*t,cy-10,tx+track*t,cy+10,d["tick"],1)
        # Stack coincident or close markers in two lanes rather than moving
        # their horizontal coordinates away from the approved value.
        lanes=[[],[]];r=14
        for i,m in enumerate(row["markers"],1):
            x=tx+track*m["value"]/100
            lane=next((k for k,used in enumerate(lanes) if all(abs(x-v)>2*r+3 for v in used)),None)
            require(lane is not None,"Slider markers overlap in both lanes; split this series")
            lanes[lane].append(x);my=cy+(-14 if lane==0 else 14)
            l.pdf.line(x,cy,x,my,p["interface"],1);mark(l,x,my,i,m.get("highlight",False),r)
        # Source-ordered, exact numerical legend; no data inferred from visual position.
        count=len(row["markers"]);w=l.width/count
        for i,m in enumerate(row["markers"],1):
            label=f"{i}. {m['label']}: {m['value']}"
            lines=fit(l,label,"bodyRegular",size,w-l.gap*.5)
            require(cy+38+(len(lines)-1)*size*1.2<y+h-2,"Slider legend exceeds row")
            l.fixed_lines(lines,"bodyRegular",size,size*1.2,l.x+(i-1)*w,cy+38,w-l.gap*.5,align="center")


def dial(l,b,bottom):
    p=l.palette;d=palette(l);size=l.c["tableSize"];h=bottom-l.top
    r=min(l.width*.36,h*.45);x=l.x+l.width/2;y=l.top+h*.56
    require(r>=130 and y-r>=l.top,"Dial cannot fit page")
    for i,fill in enumerate(d["dial"]):
        a=pi+i*pi/5+.018;z=pi+(i+1)*pi/5-.018
        l.pdf.polygon(arc(x,y,r,a,z,24)+arc(x,y,r*.63,z,a,24),fill)
    angle=pi+pi*b["value"]/100
    tip=(x+r*.94*cos(angle),y+r*.94*sin(angle))
    l.pdf.polygon([(x+11*cos(angle+pi/2),y+11*sin(angle+pi/2)),tip,(x+11*cos(angle-pi/2),y+11*sin(angle-pi/2))],p["interface"])
    circle(l,x,y,18,p["interface"]);circle(l,x,y,8,p["paper"])
    baseline=y+size*1.35;w=l.width*.45
    one(l,b["left"],"bodyMedium",size,w);one(l,b["right"],"bodyMedium",size,w)
    l.draw(b["left"],"bodyMedium",size,l.x,baseline,w)
    l.draw(b["right"],"bodyMedium",size,l.x+l.width-w,baseline,w,align="right")
    l.draw(f"{b['value']} / 100","display",size*2,l.x,y+size*3.1,l.width,align="center")
    sy=y+size*4.6;cell=l.width/5
    for i,label in enumerate(b["segments"]):
        lines=fit(l,label,"bodyRegular",size*.78,cell-l.gap*.4)
        l.pdf.rect(l.x+i*cell+cell*.2,sy-size,cell*.6,5,d["dial"][i])
        require(sy+size*.5+(len(lines)-1)*size<bottom,"Dial segment legend exceeds page")
        l.fixed_lines(lines,"bodyRegular",size*.78,size,l.x+i*cell,sy+size*.5,cell-l.gap*.2,align="center")


def venn(l,b,bottom):
    p=l.palette;d=palette(l);h=bottom-l.top
    r=min(l.width/3.45,h*.45);dist=1.28*r;cx=l.x+l.width/2;cy=l.top+h/2
    lx=cx-dist/2;rx=cx+dist/2
    # Draw the actual circular intersection, not an overlapping white fill.
    theta=acos(dist/(2*r))
    lens=arc(lx,cy,r,-theta,theta,48)+arc(rx,cy,r,pi-theta,pi+theta,48)
    l.pdf.polygon(lens,d["lens"])
    circle(l,lx,cy,r,stroke=p["ink"]);circle(l,rx,cy,r,stroke=p["ink"])
    size=min(l.c["tableHeaderSize"],23);lead=size*1.35
    # The three text boxes fit exclusively inside their respective regions.
    # This is a conceptual two-set diagram, never a quantitative area chart.
    for key,tx,w in (("left",lx-r*.34,r*.96),("shared",cx,r*.52),("right",rx+r*.34,r*.96)):
        region=b[key];lines=fit(l,region["label"],"bodyMedium",size,w)
        items=[fit(l,item,"bodyRegular",size,w,3) for item in region["items"]]
        height=(len(lines)+sum(map(len,items)))*lead+len(items)*8
        require(height<=r*.6,"Venn region text exceeds exclusive region; shorten or split the diagram")
        y=cy-height/2+size*.85
        l.fixed_lines(lines,"bodyMedium",size,lead,tx-w/2,y,w,p["accent"],"center")
        y+=len(lines)*lead
        for item in items:
            y+=8;l.fixed_lines(item,"bodyRegular",size,lead,tx-w/2,y,w,align="center");y+=len(item)*lead


def positioning(l,b,bottom):
    p=l.palette;size=l.c["tableHeaderSize"];h=bottom-l.top;pts=b["points"]
    # Fixed footprint for graph and a separate numbered legend. Coordinates
    # remain linear and marker numbering is source order, not a rank.
    cols=2;legendrows=(len(pts)+cols-1)//cols
    gh=min(h*.68,h-legendrows*size*2.35-size*5)
    gw=l.width*.78;x=l.x+l.width*.11;y=l.top+size*1.6
    require(gh>=160,"Positioning plot has insufficient space for its legend")
    one(l,b["xLabel"],"bodyMedium",size,l.width);one(l,b["yLabel"],"bodyMedium",size,l.width)
    # Keep visible labels in input order for structural parity.
    l.draw(b["xLabel"],"bodyMedium",size,l.x,y+gh+size*2,l.width,align="center")
    l.draw(b["yLabel"],"bodyMedium",size,l.x,l.top+size,l.width,align="center")
    for v in (0,.25,.5,.75,1):
        l.pdf.line(x+gw*v,y,x+gw*v,y+gh,p["rule"],1)
        l.pdf.line(x,y+gh*v,x+gw,y+gh*v,p["rule"],1)
    l.pdf.line(x,y+gh,x+gw,y+gh,p["ink"],1.5);l.pdf.line(x,y,x,y+gh,p["ink"],1.5)
    l.draw("0","bodyRegular",size,x-size*2,y+gh+size*1.35,size*2,align="right")
    l.draw("100","bodyRegular",size,x+gw-size*2,y+gh+size*1.35,size*4,align="center")
    l.draw("100","bodyRegular",size,x-size*4,y+size*.4,size*2.7,align="right")
    placed=[]
    for i,pt in enumerate(pts,1):
        px=x+gw*pt["x"]/100;py=y+gh*(1-pt["y"]/100)
        require(all((px-a)**2+(py-bb)**2>37**2 for a,bb in placed),"Positioning markers overlap; split the plot or use the exact comparison table")
        placed.append((px,py));mark(l,px,py,i,pt.get("highlight",False))
    ly=y+gh+size*3.2;w=l.width/cols
    for i,pt in enumerate(pts):
        label=f"{i+1}. {pt['label']}: {pt['x']}, {pt['y']}"
        lines=fit(l,label,"bodyRegular",size,w-l.gap)
        yy=ly+(i//cols)*size*2.35
        require(yy+(len(lines)-1)*size*1.15<bottom,"Positioning legend exceeds page")
        l.fixed_lines(lines,"bodyRegular",size,size*1.15,l.x+(i%cols)*w,yy,w-l.gap)


def comparison(l,b,bottom):
    p=l.palette;size=l.c["tableSize"];hs=l.c["tableHeaderSize"];lead=size*1.3;n=len(b["headers"]);cw=l.width/n;pad=min(16,cw*.08)
    heads=[fit(l,v,"bodyMedium",hs,cw-2*pad,3) for v in b["headers"]]
    hh=max(map(len,heads))*hs*1.3+2*pad
    rows=[]
    for row in b["rows"]:
        cells=[l.wrap(v,"bodyRegular",size,cw-2*pad) for v in row["cells"]]
        rows.append((cells,row.get("highlight",False),max(map(len,cells))*lead+2*pad))
    extra=bottom-l.top-hh-sum(h for _,_,h in rows)
    require(extra>=0,"Comparison table exceeds page; split rows explicitly")
    y=l.top
    for i,lines in enumerate(heads):l.fixed_lines(lines,"bodyMedium",hs,hs*1.3,l.x+i*cw+pad,y+pad+hs*.85,cw-2*pad,p["accent"])
    y+=hh;l.pdf.line(l.x,y,l.x+l.width,y,p["rule"])
    for cells,highlight,h in rows:
        h+=extra/len(rows)
        if highlight:l.pdf.rect(l.x,y,l.width,h,p["card"],l.c["cardRadius"])
        for i,lines in enumerate(cells):
            l.fixed_lines(lines,"bodyRegular",size,lead,l.x+i*cw+pad,y+(h-len(lines)*lead)/2+size*.85,cw-2*pad)
        y+=h;l.pdf.line(l.x,y,l.x+l.width,y,p["rule"])


DIAGRAMS={"sliders":sliders,"dial":dial,"venn":venn,"positioningMap":positioning,"comparison":comparison}

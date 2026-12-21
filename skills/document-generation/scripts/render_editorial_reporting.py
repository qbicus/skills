"""Static, bounded cross-team reporting pages; exact source data remains text."""
from decimal import Decimal
from document_generation import require
from render_editorial_diagrams import circle, comparison, fit, one


def sequence(l,b,bottom):
    timeline=b["type"]=="timeline"
    items=b["milestones"] if timeline else b["steps"]
    p=l.palette;size=l.c["tableHeaderSize"];body=l.c["tableSize"];pad=14
    rail=l.x+24;left=rail+40;datew=l.width*.24 if timeline else 0
    tx=left+datew;w=l.x+l.width-tx-pad
    gap=24;h=(bottom-l.top-(len(items)-1)*gap)/len(items)
    for i,item in enumerate(items):
        y=l.top+i*(h+gap);cy=y+h/2
        label=fit(l,item["label"],"bodyMedium",size,w,3)
        detail=l.wrap(item["detail"],"bodyRegular",body,w) if item.get("detail") else []
        height=len(label)*size*1.25+len(detail)*body*1.25+(6 if detail else 0)
        require(height+2*pad<=h,"Sequence item exceeds page; split the sequence")
        if i<len(items)-1:
            end=cy+h+gap
            l.pdf.line(rail,cy,rail,end,p["muted"],2)
            if not timeline:
                arrow=y+h+gap/2
                l.pdf.polygon([(rail-7,arrow-5),(rail+7,arrow-5),(rail,arrow+6)],p["muted"])
        l.pdf.rect(left-pad,y,l.x+l.width-left+pad,h,p["card"],l.c["cardRadius"])
        circle(l,rail,cy,14,p["interface"])
        if not timeline:l.draw(str(i+1),"bodyMedium",15,rail-14,cy+5,28,p["paper"],"center")
        else:
            one(l,item["date"],"bodyMedium",size,datew-pad)
            l.draw(item["date"],"bodyMedium",size,left,cy+size*.3,datew-pad,p["accent"])
        start=cy-height/2
        l.fixed_lines(label,"bodyMedium",size,size*1.25,tx,start+size*.85,w)
        if detail:l.fixed_lines(detail,"bodyRegular",body,body*1.25,tx,start+len(label)*size*1.25+6+body*.85,w)


def bounds(b):
    # Decimal calculations preserve small decimal values and avoid a float
    # rounding error when the stacked total sets the axis maximum.
    vals=[[Decimal(str(v)) for v in r["values"]] for r in b["rows"]]
    allv=[v for row in vals for v in row]
    low=min(Decimal(0),min(allv));high=max(Decimal(0),max(allv))
    if b["mode"]=="stackedBar":high=max(sum(row) for row in vals)
    if low==high:high=Decimal(1)
    return vals,low,high


def series_marker(l,px,py,index,color):
    if index==0:circle(l,px,py,6,color)
    elif index==1:l.pdf.rect(px-6,py-6,12,12,color)
    else:l.pdf.polygon([(px,py-7),(px+7,py),(px,py+7),(px-7,py)],color)


def chart(l,b,bottom):
    p=l.palette;size=l.c["tableSize"];head=l.c["tableHeaderSize"];rows=b["rows"];series=b["series"]
    # Choose distinct colors even for older editorial palettes that reuse
    # their interface and accent colors. Brand-neutral fallbacks are used
    # only when the style supplies insufficient distinct contrast colors.
    colors=list(dict.fromkeys([p["interface"],p["accent"],p["muted"],"#386F83","#AC6038","#59616A"]))[:len(series)]
    vals,low,high=bounds(b);n=len(rows);m=len(series)
    # Exact tabular data is deliberately separated from the plot. Index
    # labels map categories without shortening long category strings.
    catw=l.width*.4;col=(l.width-catw)/m;pad=8
    heads=[fit(l,s,"bodyMedium",head,col-2*pad-18,2) for s in series]
    label_lines=[fit(l,f"{i+1}. {r['label']}","bodyRegular",size,catw-2*pad,2) for i,r in enumerate(rows)]
    rowh=[max(len(lines)*size*1.25,size*1.25)+2*pad for lines in label_lines]
    hh=max(map(len,heads))*head*1.25+2*pad
    table_top=bottom-hh-sum(rowh)
    # Use endpoint and zero tick labels only; never round the data table.
    ticks=sorted({low,high,Decimal(0)})
    def tick(v):return format(v.normalize(),"f") if v else "0"
    leftw=max(l.pdf.width(tick(v),"bodyRegular",size) for v in ticks)+pad*2
    x=l.x+leftw;gw=l.width-leftw-pad
    top=l.top+head*2.1;end=table_top-size*2.2;gh=end-top
    require(gh>=140 and gw>=200,"Chart and exact values exceed page; split categories or series")
    def ypos(v):return top+float((high-v)/(high-low))*gh
    l.draw(b["unit"],"bodyMedium",head,l.x,l.top+head,l.width)
    for v in ticks:
        y=ypos(v)
        l.pdf.line(x,y,x+gw,y,p["ink"] if v==0 else p["rule"],1.5)
        # Three nearby ticks could overlap: refuse rather than mislabel.
        if v not in (low,high):
            require(min(abs(y-ypos(low)),abs(y-ypos(high)))>=size*1.15,"Chart zero tick too close to endpoint; split the series")
        l.draw(tick(v),"bodyRegular",size,l.x,y+size*.35,leftw-pad,align="right")
    step=gw/n
    centers=[x+step*(i+.5) for i in range(n)]
    for i,cx in enumerate(centers):
        l.draw(str(i+1),"bodyMedium",size,cx-step/2,end+size*1.3,step,align="center")
    mode=b["mode"]
    if mode=="line":
        for j in range(m):
            points=[(cx,ypos(row[j])) for cx,row in zip(centers,vals)]
            for a,z in zip(points,points[1:]):l.pdf.line(*a,*z,colors[j],3)
            for px,py in points:
                series_marker(l,px,py,j,colors[j])
    else:
        width=step*.65
        for cx,row in zip(centers,vals):
            total=Decimal(0)
            for j,v in enumerate(row):
                if mode=="stackedBar":
                    start=total;total+=v;bx=cx-width/2;bw=width;finish=total
                else:
                    start=Decimal(0);finish=v;bw=width/m;bx=cx-width/2+j*bw
                if finish!=start:l.pdf.rect(bx,ypos(finish),bw,ypos(start)-ypos(finish),colors[j])
    y=table_top
    l.draw("Category","bodyMedium",head,l.x+pad,y+pad+head*.85,catw-2*pad,p["accent"])
    for j,lines in enumerate(heads):
        hx=l.x+catw+j*col+pad
        # The legend lives in the exact-data header, with each series in
        # source order; color key and shape reinforce the chart mapping.
        if mode=="line":series_marker(l,hx+6,y+pad+head*.5,j,colors[j])
        else:l.pdf.rect(hx,y+pad,10,10,colors[j])
        for k,line in enumerate(lines):
            one(l,line,"bodyMedium",head,col-2*pad-18)
        l.fixed_lines(lines,"bodyMedium",head,head*1.25,hx+18,y+pad+head*.85,col-2*pad-18)
    y+=hh
    l.pdf.line(l.x,y,l.x+l.width,y,p["rule"])
    for row,lines,h in zip(rows,label_lines,rowh):
        l.fixed_lines(lines,"bodyRegular",size,size*1.25,l.x+pad,y+pad+size*.85,catw-2*pad)
        for j,v in enumerate(row["values"]):
            val=str(v);one(l,val,"bodyRegular",size,col-2*pad)
            l.draw(val,"bodyRegular",size,l.x+catw+j*col+pad,y+pad+size*.85,col-2*pad)
        y+=h;l.pdf.line(l.x,y,l.x+l.width,y,p["rule"])


def report_table(l,b,bottom):
    comparison(l,{**b,"rows":[{"cells":row} for row in b["rows"]]},bottom)


REPORTS={"processFlow":sequence,"timeline":sequence,"seriesChart":chart,"reportTable":report_table}

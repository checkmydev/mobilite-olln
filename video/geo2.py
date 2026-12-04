import json
exec(open('geo.py').read().split("S=d['s']")[0])
def inb2(pts):return any(0<x<1920 and 0<y<1080 for x,y in pts)
def ln(p):return sum(abs(a[0]-b[0])+abs(a[1]-b[1]) for a,b in zip(p,p[1:]))
def area(p):
    return abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1])))/2
def rdp(pts,eps):
    if len(pts)<3:return pts
    (x1,y1),(x2,y2)=pts[0],pts[-1];dm=0;im=0
    for i in range(1,len(pts)-1):
        x,y=pts[i];den=((x2-x1)**2+(y2-y1)**2)**.5 or 1
        dd=abs((x2-x1)*(y1-y)-(x1-x)*(y2-y1))/den
        if dd>dm:dm,im=dd,i
    if dm<eps:return [pts[0],pts[-1]]
    return rdp(pts[:im+1],eps)[:-1]+rdp(pts[im:],eps)
S=d['s'];skip={i for i in range(len(S)) if S[i][1]==0 and S[i][0] in('Avenue Lambermont',"Place de l'Europe",'Rue du Buston','Rue de Pinchart','Avenue de Jassans','Rue Alfred Haulotte')}
minor=[];major=[]
for a in d['r']:
    if a[3] in skip:continue
    pts=[xy(p) for p in dec(a,5)]
    if not inb2(pts):continue
    pts=rdp(pts,5)
    if a[0]<=3:major.append(pts)
    elif ln(pts)>=70:minor.append(pts)
def polys(key,eps,amin):
    o=[]
    for a in d[key]:
        p=[xy(q) for q in dec(a)]
        if not inb2(p):continue
        if p[0]==p[-1]:p=p[:-1]
        im=max(range(len(p)),key=lambda i:(p[i][0]-p[0][0])**2+(p[i][1]-p[0][1])**2)
        p=rdp(p[:im+1],eps)[:-1]+rdp(p[im:]+p[:1],eps)[:-1]
        if len(p)>2 and area(p)>=amin:o.append(p)
    return o
out={'minor':''.join(pd(p) for p in minor),'major':''.join(pd(p) for p in major),'bu':''.join(pd(p,1) for p in polys('bu',8,2500)),'forest':''.join(pd(p,1) for p in polys('forest',12,4000)),'water':''.join(pd(p,1) for p in polys('water',4,250)),
'rail':''.join(pd(rdp(p,4)) for p in [[xy(q) for q in dec(a)] for a in d['rail']] if inb2(p) and ln(p)>150)}
print([ (len(d[k]),sorted([round(area([xy(q) for q in dec(a)])) for a in d[k] if inb2([xy(q) for q in dec(a)])])[-8:]) for k in ('bu','forest','water')]);print({k:len(v) for k,v in out.items()},sum(len(v) for v in out.values()))
json.dump(out,open('geo2.json','w'))

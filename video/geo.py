import json
d=json.load(open('../osm-data.json'))
L0,L1=4.5345,4.5775;T0,T1=50.6897,50.6743
def dec(a,o=0):
    p=[];la=lo=0
    for i in range(o,len(a),2):
        la+=a[i];lo+=a[i+1];p.append((la/1e5,lo/1e5))
    return p
def xy(p):return (round((p[1]-L0)/(L1-L0)*1920),round((p[0]-T0)/(T1-T0)*1080))
def inb(pts,m=200):return any(-m<x<1920+m and -m<y<1080+m for x,y in pts)
def simp(pts,tol=3):
    o=[pts[0]]
    for q in pts[1:-1]:
        if abs(q[0]-o[-1][0])+abs(q[1]-o[-1][1])>=tol:o.append(q)
    if len(pts)>1:o.append(pts[-1])
    return o
def pd(pts,close=False):
    s='M%d %d'%pts[0];px,py=pts[0]
    for x,y in pts[1:]:
        s+='l%d %d'%(x-px,y-py);px,py=x,y
    return s+('z' if close else '')
S=d['s'];names={i:S[i][0] for i in range(len(S))}
key={}
want={'Avenue Lambermont':0,"Place de l'Europe":0,'Rue du Buston':0,'Rue de Pinchart':0,'Avenue de Jassans':0,'Rue Alfred Haulotte':0}
kid={i:n for i,n in names.items() if n in want and S[i][1]==0}
print(kid,[ (S[i][0],S[i][3]*10,S[i][7]) for i in kid])
minor=[];major=[];keyw={}
for a in d['r']:
    pts=[xy(p) for p in dec(a,5)]
    if not inb(pts):continue
    pts=simp(pts)
    if a[3] in kid:keyw.setdefault(kid[a[3]],[]).append(pts)
    (major if a[0]<=3 else minor).append(pts)
def chain(ws):
    ws=[list(w) for w in ws];out=ws.pop(0)
    while ws:
        best=None
        for i,w in enumerate(ws):
            for rev in (0,1):
                ww=w[::-1] if rev else w
                for end in (0,1):
                    dd=(abs(out[-1][0]-ww[0][0])+abs(out[-1][1]-ww[0][1])) if end else (abs(out[0][0]-ww[-1][0])+abs(out[0][1]-ww[-1][1]))
                    if best is None or dd<best[0]:best=(dd,i,rev,end)
        dd,i,rev,end=best
        if dd>40:print('gap',dd);
        w=ws.pop(i);w=w[::-1] if rev else w
        out=out+w[1:] if end else w[:-1]+out
    return out
K={}
for n,ws in keyw.items():
    c=chain(ws);K[n]=c;print(n,len(ws),c[0],c[-1],len(c))
poly=lambda key:[simp([xy(p) for p in dec(a)],5) for a in d[key]]
bu=[p for p in poly('bu') if inb(p,0)];fo=[p for p in poly('forest') if inb(p,0)];wa=[p for p in poly('water') if inb(p,0)]
rail=[simp([xy(p) for p in dec(a)],4) for a in d['rail']];rail=[p for p in rail if inb(p,0)]
riv=[simp([xy(p) for p in dec(a)],4) for a in d['river']];riv=[p for p in riv if inb(p,0)]
out={'minor':''.join(pd(p) for p in minor),'major':''.join(pd(p) for p in major),'bu':''.join(pd(p,1) for p in bu if len(p)>2),'forest':''.join(pd(p,1) for p in fo if len(p)>2),'water':''.join(pd(p,1) for p in wa if len(p)>2),'rail':''.join(pd(p) for p in rail),'river':''.join(pd(p) for p in riv)}
for n,c in K.items():out[n]=pd(c)
print({k:len(v) for k,v in out.items()})
json.dump(out,open('geo.json','w'),ensure_ascii=False)
for p in d['pl']:
    q=xy((p[0]/1e5,p[1]/1e5))
    if 0<q[0]<1920 and 0<q[1]<1080:print(p[3],p[2],q)
print('---')
for n in ("Place de l'Europe",'Avenue de Jassans','Rue de Pinchart','Rue du Buston'):
    for w in keyw[n]:print(n,w)
print(K['Avenue Lambermont']);print(K['Rue Alfred Haulotte'])
for n,ws in keyw.items():out[n]=''.join(pd(w) for w in ws)
json.dump(out,open('geo.json','w'),ensure_ascii=False)

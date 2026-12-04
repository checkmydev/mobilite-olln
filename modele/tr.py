import json,numpy as np,math
from collections import defaultdict,Counter
E=json.load(open('roads.json'))['elements'];BN=json.load(open('bnd.json'))['elements'];LD=json.load(open('land.json'))['elements']
z=np.load('flow.npz');flow=z['flow'];pdest=z['pdest'];ew=z['ew'];eu=z['eu'];ev=z['ev']
DN=json.load(open('dn.json'))['DN']
pair=defaultdict(list)
for i,(w,u,v) in enumerate(zip(ew,eu,ev)):
    if w>=0:pair[(min(u,v),max(u,v),w)].append(i)
best={}
for (a,b,w),ids in pair.items():
    f=flow[ids].sum()
    if w not in best or f>best[w][0]:best[w]=(f,ids)
S=11.0
LAB={'bxl':'Bruxelles','nam_e411':'Namur (E411)','n25_w':'Nivelles (N25)','n25_n':'Leuven (N25)','n4_s':'Gembloux (N4)','n243':'Perwez (N243)','scipark':'Science Park de LLN','gare_ott':"Gare et centre d'Ottignies",'wavre':'Centre de Wavre','wavre_n':'Wavre-Nord (zonings)','cse':'Court-Saint-Étienne','msg':'Mont-Saint-Guibert','genappe':'Genappe','rix':'Rixensart – Genval','chau':'Chaumont-Gistoux','lasne':'Lasne','clinique':'Clinique Saint-Pierre'}
labs=sorted(set(LAB.get(d,'Louvain-la-Neuve (centre)') for d in DN));li={l:i for i,l in enumerate(labs)}
dl=[li[LAB.get(d,'Louvain-la-Neuve (centre)')] for d in DN]
COMS=["Ottignies-Louvain-la-Neuve","Wavre","Rixensart","Genappe","Lasne","Chaumont-Gistoux","Court-Saint-Etienne","Mont-Saint-Guibert"]
CID=["olln","wavre","rix","gen","lasne","chau","cse","msg"]
def ring_segs(r):
    s=[]
    for m in r['members']:
        if m['type']=='way' and m.get('role')=='outer' and m.get('geometry'):
            g=[(p['lat'],p['lon']) for p in m['geometry']];s+=list(zip(g,g[1:]))
    return np.array(s)
segs={r['tags'].get('name'):ring_segs(r) for r in BN if r['tags'].get('name') in COMS}
def pin(lat,lon,S_):
    y1=S_[:,0,0];x1=S_[:,0,1];y2=S_[:,1,0];x2=S_[:,1,1]
    c=((y1>lat)!=(y2>lat))&(lon<(x2-x1)*(lat-y1)/(y2-y1+1e-15)+x1)
    return c.sum()%2==1
def com_of(lat,lon):
    for n,S_ in segs.items():
        if pin(lat,lon,S_):return CID[COMS.index(n)]
    return None
# residential landuse polygons
RES=[]
for e in LD:
    if e['tags'].get('landuse')!='residential':continue
    if e['type']=='way':
        g=[(p['lat'],p['lon']) for p in e['geometry']];S_=np.array(list(zip(g,g[1:])))
    else:S_=ring_segs(e)
    if len(S_)<3:continue
    RES.append((S_[:,:,0].min(),S_[:,:,1].min(),S_[:,:,0].max(),S_[:,:,1].max(),S_))
def inhabited(g):
    n=0;pts=[g[int(len(g)*f)] for f in (0.2,0.5,0.8)] if len(g)>2 else [g[0],g[-1]]
    for p in pts:
        la,lo=p['lat'],p['lon']
        for a,b,c,d,S_ in RES:
            if a<=la<=c and b<=lo<=d and pin(la,lo,S_):n+=1;break
    return n*2>=len(pts)
INTC={'lln_n':(50.6748,4.6122),'lln_w':(50.6670,4.6040),'lln_s':(50.6626,4.6190),'lln_e':(50.6703,4.6198),'scipark':(50.6643,4.6294),'gare_ott':(50.6737,4.5709),'wavre':(50.7165,4.6082),'wavre_n':(50.7252,4.6005),'cse':(50.6338,4.5682),'msg':(50.6333,4.6108),'genappe':(50.6108,4.4519),'rix':(50.7172,4.5123),'chau':(50.6856,4.7121),'lasne':(50.6877,4.4855),'clinique':(50.6675,4.5604)}
sup=0;out={}
for wi,x in enumerate(E):
    h=x['tags']['highway'];g=x['geometry'];m=g[len(g)//2]
    f,ids=best.get(wi,(0,[]));d=f*S
    rec={'d':int(round(d,-1)),'c':com_of(m['lat'],m['lon'])}
    loc=h in('residential','unclassified','living_street')
    k=''
    if loc:k='ko' if d>3000 else 'mid' if d>2000 else ''
    elif h in('tertiary','secondary') and d>3000:
        inh=inhabited(g);rec['i']=1 if inh else 0
        k=('ko' if d>6000 else 'mid') if inh else ('mid' if d>7500 and h=='tertiary' else '')
    if k and ids:
        tot_=sum(pdest[j,ids].sum() for j in range(len(DN))) or 1
        near_=sum(pdest[j,ids].sum() for j in range(len(DN)) if DN[j] in INTC and math.hypot((INTC[DN[j]][0]-m['lat'])*111.2,(INTC[DN[j]][1]-m['lon'])*70.6)<1.2)/tot_
        if near_>=0.7:k='';sup+=1
    if not rec['c']:k=''
    if ids and (k or d>1500):
        sh=defaultdict(float)
        for j in range(len(DN)):sh[dl[j]]+=pdest[j,ids].sum()
        tot=sum(sh.values()) or 1
        rec['top']=[[a,round(b/tot*100)] for a,b in sorted(sh.items(),key=lambda t:-t[1])[:4] if b/tot>=0.08]
    if k:rec['k']=k
    out[wi]=rec
print('suppressed',sup)
json.dump({'w':{str(k):v for k,v in out.items()},'labs':labs},open('tr.json','w'),ensure_ascii=False)
print(Counter((E[int(w)]['tags']['highway'],r.get('k')) for w,r in out.items() if r.get('k')))

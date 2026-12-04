import json,math,re
E=json.load(open('roads.json'))['elements']
CX=json.load(open('ctx.json'))['elements']
BN=json.load(open('bnd.json'))['elements']
B=json.load(open('base.json'));R=B['R'];V=B['VILL'];A=B['A']
def dkm(a,b):return math.hypot((a[0]-b[0])*111.2,(a[1]-b[1])*70.6)
def rdp(pts,eps):
    if len(pts)<3:return pts
    a,b=pts[0],pts[-1];dx,dy=b[1]-a[1],b[0]-a[0];L=math.hypot(dx,dy) or 1e-12
    md,mi=0,0
    for i in range(1,len(pts)-1):
        p=pts[i];d=abs(dy*(p[1]-a[1])-dx*(p[0]-a[0]))/L if L>1e-12 else math.hypot(p[0]-a[0],p[1]-a[1])
        if d>md:md,mi=d,i
    if md>eps:return rdp(pts[:mi+1],eps)[:-1]+rdp(pts[mi:],eps)
    return [a,b]
def enc(pts):
    o=[];pl=pa=0
    for la,lo in pts:
        a,b=round(la*1e5),round(lo*1e5);o+= [a-pl,b-pa];pl,pa=a,b
    return o
def geo(x):return [(p['lat'],p['lon']) for p in x['geometry'] if p]
CL={'motorway':0,'trunk':1,'primary':1,'secondary':2,'tertiary':3,'motorway_link':5,'trunk_link':5,'primary_link':5,'secondary_link':5,'tertiary_link':5}
# ---- problem streets: (id, matcher, meta)
def nm(*names,box=None,hw=None):
    rx=re.compile('^('+'|'.join(names)+')$',re.I)
    def f(x,g):
        if not rx.match(x['tags'].get('name','')):return False
        if box and not inbox(g,box):return False
        return True
    return f
def ref(*refs,box=None,hw=None,near=None,far=None):
    def f(x,g):
        if x['tags'].get('ref') not in refs:return False
        if hw and x['tags']['highway'] not in hw:return False
        if box and not inbox(g,box):return False
        if near and min(dkm(p,near[0]) for p in g)>near[1]:return False
        if far and min(dkm(p,far[0]) for p in g)<far[1]:return False
        return True
    return f
def inbox(g,b):
    la=sum(p[0] for p in g)/len(g);lo=sum(p[1] for p in g)/len(g)
    return b[0]<=la<=b[2] and b[1]<=lo<=b[3]
CORROY=((50.6575,4.636),0.75)
def corroy(x,g):
    h=x['tags']['highway'];r=x['tags'].get('ref')
    if not(r in('N4','N25','E411','A4') or h.endswith('_link')):return False
    return min(dkm(p,CORROY[0]) for p in g)<CORROY[1]
def wv(i):v=V[i];return dict(n=v['n'],w=v['v'],k=v['k'],why=v['pb'],role=v['role'],act=v['act'],s=v['s'])
def rr(i,**k):r=R[i];d=dict(n=r['n'],w='',k=r['cls'],why=r['traf'],role=r['role'],act=r['bien'],s=r['s']);d.update(k);return d
OTT=(50.655,4.50,50.70,4.60)
ST=[
 ("albert",nm("Avenue Albert 1er","Avenue de Masaya",box=OTT),dict(wv(7),n="Avenue Albert Ier et avenue de Masaya",a=[15,8],h=[16,8])),
 ("comb",nm("Avenue des Droits de l'Homme","Avenue des Combattants",box=(50.66,4.55,50.69,4.59)),dict(wv(8),a=[15],h=[5])),
 ("grandrue",nm("Rue Grand'Rue"),dict(wv(0),n="Grand'Rue",a=[11],h=[10])),
 ("buston",nm("Rue du Buston","rond-point du Buston"),dict(wv(5),n="Rue du Buston",a=[11],h=[10])),
 ("dubois",nm("Rue Charles Dubois"),dict(wv(4),a=[11],h=[])),
 ("demolder",nm("Avenue Demolder",box=OTT),dict(wv(6),a=[11,8],h=[16])),
 ("provinciale",nm("Avenue Provinciale"),dict(wv(2),a=[2,11],h=[])),
 ("franq",nm("Rue de Franquenies"),dict(wv(10),a=[11],h=[10])),
 ("rofessart",nm("Rue de Rofessart"),dict(wv(9),n="Rue de Rofessart",a=[],h=[10])),
 ("wavre",nm("Rue du Pont du Christ","Rue Provinciale","Place Alphonse Bosch","Rue de Namur","Place Henri Berger",box=(50.705,4.59,50.725,4.62)),dict(n="Centre de Wavre",w="Wavre",k="mid",role="Rues commerçantes traversées par le trafic local faute de contournement",why=A[9]['d'],act="Le PST de Wavre prévoit une étude d'entrée de ville sur le Bd de l'Europe ; priorité bus demandée",s=A[9]['s'],a=[10],h=[4,11])),
 ("corroy",corroy,dict(rr(2),w="Mont-Saint-Guibert, Chaumont-Gistoux",a=[1],h=[12])),
 ("lauzelle",nm("Boulevard de Lauzelle","Boulevard Baudouin 1er"),dict(rr(5),w="Ottignies-LLN",a=[5],h=[10,0])),
 ("cse",ref("N237","N237a",box=(50.60,4.48,50.652,4.60)),dict(rr(6),w="Court-Saint-Étienne, Genappe",a=[2],h=[])),
 ("n275",ref("N275",box=(50.64,4.49,50.70,4.56)),dict(wv(1),a=[11],h=[])),
 ("e411",ref("E411","A4",hw=("motorway",)),dict(rr(0),w="Wavre, Ottignies-LLN, Rixensart",a=[4],h=[9,13,14])),
 ("n25",ref("N25","N25a"),dict(rr(3),w="Court-Saint-Étienne, Mont-Saint-Guibert",a=[3],h=[2])),
 ("n4",ref("N4","N4b"),dict(rr(1),w="Wavre, Ottignies-LLN, Mont-Saint-Guibert",a=[6],h=[6,15,7])),
 ("n238",ref("N238","N238a"),dict(rr(4),w="Wavre, Ottignies-LLN, Mont-Saint-Guibert",a=[10],h=[])),
]
TR=json.load(open('tr.json'));TW=TR['w']
CID=["olln","wavre","rix","gen","lasne","chau","cse","msg"]
CLAMP={'e411':(60000,80000),'n4':(15000,25000),'n25':(15000,20000),'n238':(10000,20000)}
HR={'motorway':0,'trunk':1,'primary':1,'secondary':2,'tertiary':3,'unclassified':4,'residential':5,'living_street':6}
KV={'':0,'mid':1,'ko':2}
sidx={};SS=[];SX={}
roads=[];stw={i:[] for i in range(len(ST))}
for wi,x in enumerate(E):
    h=x['tags']['highway'];g=geo(x)
    if len(g)<2:continue
    si=-1
    for i,(sid,f,m) in enumerate(ST):
        if f(x,g):si=i;break
    c=CL.get(h,4)
    tr=TW.get(str(wi),{});d=tr.get('d',0);k=KV[tr.get('k','')]
    if si>=0 and ST[si][0] in CLAMP:lo,hi=CLAMP[ST[si][0]];d=min(max(d,lo),hi)
    nm_=x['tags'].get('name','');g0=g[0];com=tr.get('c');meas=False
    if nm_ in("Place de l'Europe","Rue de l'Europe","Avenue de Jassans") and 50.683<g0[0]<50.686 and 4.5645<g0[1]<4.572 and h=='tertiary':
        meas=True;k=2;nm_="Place de l'Europe";com='olln'
    if h.endswith('_link') or x['tags'].get('junction') in('roundabout','circular'):nm_=nm_ if not h.endswith('_link') else ''
    if not nm_ and x['tags'].get('ref') and c<=2:nm_=x['tags']['ref']
    gi=-1
    if nm_:
        key=(nm_,com or '')
        if key not in sidx:sidx[key]=len(SS);SS.append({'n':nm_,'c':com,'h':9,'d':0,'km':0,'k':0,'i':0,'lL':0,'lp':None,'top':None,'pl':-1})
        gi=sidx[key];F=SS[gi]
        if meas:F['m']=5000;F['mll']=[50.68440,4.56900]
        F['h']=min(F['h'],HR.get(h,5))
        if d>=F['d']:F['d']=d;F['top']=tr.get('top') or F['top']
        F['k']=max(F['k'],k);F['i']=max(F['i'],tr.get('i',0))
        _L=sum(dkm(g[j],g[j+1]) for j in range(len(g)-1));F['km']+=_L
        pr=(k,_L)
        if (k,_L)>(F['pl'],F['lL']):
            _h=_L/2;_acc=0
            for j in range(len(g)-1):
                _s=dkm(g[j],g[j+1])
                if _acc+_s>=_h:_t=(_h-_acc)/_s if _s else 0;F['lp']=[round((g[j][0]+(g[j+1][0]-g[j][0])*_t)*1e5),round((g[j][1]+(g[j+1][1]-g[j][1])*_t)*1e5)];break
                _acc+=_s
            F['lL']=_L;F['pl']=k
    eps=0.00002 if (si>=0 or k) else (0.00004 if c<4 else 0.00006)
    p=rdp(g,eps);roads.append([c,si,round(d/10),gi,k]+enc(p))
    if si>=0:stw[si].append(g)
S_=[];
for i,F in enumerate(SS):
    S_.append([F['n'],CID.index(F['c']) if F['c'] in CID else -1,F['h'],round(F['d']/10),round(F['km']*100)]+(F['lp'] or [0,0])+[F['k'],F['i']])
    ex={}
    if F['top'] and (F['k'] or F['d']>=1500):ex['top']=F['top']
    if F.get('m'):ex['m']=F['m'];ex['mll']=F['mll']
    if ex:SX[i]=ex
out={'r':roads,'s':S_,'sx':SX,'labs':TR['labs']}
print('streets',len(S_),'flagged',sum(1 for s in S_ if s[7]),'ko',sum(1 for s in S_ if s[7]==2))
# places / poi / land
PO=json.load(open('poi.json'))['elements'];LD=json.load(open('land.json'))['elements']
RK={'town':0,'village':1,'hamlet':2,'suburb':2,'neighbourhood':2,'quarter':2}
pl=[];poi=[];seen=set()
for e in PO:
    t=e['tags'];cc=e.get('center') or e;n=t.get('name')
    if not n or 'lat' not in cc:continue
    if t.get('place') in RK:
        if n in seen:continue
        seen.add(n);pl.append([round(cc['lat']*1e5),round(cc['lon']*1e5),RK[t['place']],n])
    elif t.get('amenity')=='hospital':poi.append([round(cc['lat']*1e5),round(cc['lon']*1e5),'h',n])
    elif t.get('shop')=='mall':poi.append([round(cc['lat']*1e5),round(cc['lon']*1e5),'m',n])
out['pl']=pl;out['poi']=poi;print('places',len(pl),'poi',poi)
def area(g):
    s=0
    for i in range(len(g)-1):s+=g[i][1]*g[i+1][0]-g[i+1][1]*g[i][0]
    return abs(s)/2*111*70.6
bu=[];ind=[]
for e in LD:
    lu=e['tags'].get('landuse');rings=[]
    if e['type']=='way':rings=[[(p['lat'],p['lon']) for p in e['geometry']]]
    else:rings=[[(p['lat'],p['lon']) for p in m['geometry']] for m in e['members'] if m['type']=='way' and m.get('role')=='outer' and m.get('geometry') and m['geometry'][0]==m['geometry'][-1]]
    for g in rings:
        if len(g)<4 or area(g)<0.012:continue
        (bu if lu=='residential' else ind).append(enc(rdp(g,.00012)))
out['bu']=bu;out['ind']=ind;print('bu',len(bu),'ind',len(ind))
# context
def poly(x,eps):return enc(rdp(geo(x),eps))
out['rail']=[poly(x,.00005) for x in CX if x['type']=='way' and x['tags'].get('railway') in('rail','light_rail') and x['tags'].get('service') is None]
out['river']=[poly(x,.00005) for x in CX if x['type']=='way' and x['tags'].get('waterway')=='river']
out['water']=[poly(x,.00004) for x in CX if x['type']=='way' and x['tags'].get('natural')=='water' and len(x['geometry'])>6]
fo=[x for x in CX if x['type']=='way' and (x['tags'].get('landuse')=='forest' or x['tags'].get('natural')=='wood')]
out['forest']=[enc(rdp(geo(x),.00012)) for x in fo if area(geo(x))>0.02]
EIGHT={"Ottignies-Louvain-la-Neuve","Wavre","Rixensart","Genappe","Court-Saint-Etienne","Mont-Saint-Guibert","Lasne","Chaumont-Gistoux"}
bl=[]
for rel in BN:
    nmn=rel['tags'].get('name');k=1 if nmn in EIGHT else 0
    for m in rel['members']:
        if m['type']=='way' and m.get('role')=='outer' and m.get('geometry'):
            bl.append([k]+enc(rdp([(p['lat'],p['lon']) for p in m['geometry']],.00008)))
out['b']=bl
json.dump(out,open('../osm-data.json','w'),separators=(',',':'),ensure_ascii=False)
# ST meta
meta=[]
for i,(sid,f,m) in enumerate(ST):
    gs=stw[i];pts=[p for g in gs for p in g]
    if pts:
        la=sum(p[0] for p in pts)/len(pts);lo=sum(p[1] for p in pts)/len(pts)
        best=min(pts,key=lambda p:dkm(p,(la,lo)));bb=[min(p[0] for p in pts),min(p[1] for p in pts),max(p[0] for p in pts),max(p[1] for p in pts)]
        km=sum(dkm(g[j],g[j+1]) for g in gs for j in range(len(g)-1))
    else:best=None;bb=None;km=0
    d=dict(id=sid,ll=[round(best[0],5),round(best[1],5)] if best else None,bb=[round(v,5) for v in bb] if bb else None,km=round(km,1),nw=len(gs));d.update(m);meta.append(d)
    print(sid,len(gs),d['km'],d['ll'])
json.dump(meta,open('st.json','w'),ensure_ascii=False)

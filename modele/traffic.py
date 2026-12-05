import json,math,numpy as np,time
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
t0=time.time()
import os
LF=float(os.environ.get('LF','1.3'));JD=float(os.environ.get('JD','2'));Z30=int(os.environ.get('Z30','0'))
LOCAL=('tertiary','unclassified','residential','living_street','tertiary_link')
JDC={'motorway':0,'motorway_link':.02,'trunk':.03,'trunk_link':.05,'primary':.06,'primary_link':.08,'secondary':.1,'secondary_link':.1,'tertiary':.15,'tertiary_link':.15,'unclassified':.2,'residential':.22,'living_street':.25}
E=json.load(open('roads.json'))['elements']
BN=json.load(open('bnd.json'))['elements']
SPD={'motorway':110,'trunk':80,'primary':62,'secondary':50,'tertiary':40,'unclassified':33,'residential':25,'living_street':12,'motorway_link':55,'trunk_link':45,'primary_link':40,'secondary_link':35,'tertiary_link':30}
CAP={'motorway':2000,'trunk':1700,'primary':1300,'secondary':1000,'tertiary':800,'unclassified':500,'residential':350,'living_street':120,'motorway_link':1500,'trunk_link':1400,'primary_link':1100,'secondary_link':900,'tertiary_link':700}
nid={};coords=[]
def node(p):
    k=(round(p['lat']*1e7),round(p['lon']*1e7))
    if k not in nid:nid[k]=len(coords);coords.append((p['lat'],p['lon']))
    return nid[k]
eu=[];ev=[];el=[];et=[];ec=[];ew=[];eh=[]
for wi,x in enumerate(E):
    t=x['tags'];h=t['highway']
    if h=='pedestrian' or t.get('access') in('no','private') or t.get('motor_vehicle')=='no' or t.get('motorcar')=='no':continue
    sp=SPD[h]
    ms=t.get('maxspeed','')
    if ms.isdigit():sp=int(ms)*0.9 if h!='motorway' else int(ms)*0.93
    elif Z30 and h in('residential','unclassified'):sp=min(sp,24)
    if h in LOCAL:sp=sp/LF
    ow=t.get('oneway');rb=t.get('junction') in('roundabout','circular')
    fwd=True;bwd=not(ow in('yes','1','true') or rb or h=='motorway')
    ln=t.get('lanes','');ln=int(ln) if ln.isdigit() else (2 if h in('motorway','trunk') and not bwd else 1 if not bwd else 2)
    cap=CAP[h]*max(1,ln if not bwd else ln//2)
    if ow=='-1':fwd,bwd=False,True
    g=x['geometry']
    for a,b in zip(g,g[1:]):
        u,v=node(a),node(b);L=math.hypot((a['lat']-b['lat'])*111.2,(a['lon']-b['lon'])*70.6)
        if L<=0:continue
        for (p,q,ok) in((u,v,fwd),(v,u,bwd)):
            if ok:eu.append(p);ev.append(q);el.append(L);et.append(L/sp*60);ec.append(cap);ew.append(wi);eh.append(JDC[h])
N=len(coords)
_nb={}
for _a,_b in zip(eu,ev):_nb.setdefault(_a,set()).add(_b);_nb.setdefault(_b,set()).add(_a)
for _i in range(len(eu)):
    if len(_nb[ev[_i]])>=3:et[_i]+=JD*eh[_i]
_co=np.array(coords);outd=np.bincount(eu,minlength=N);ind=np.bincount(ev,minlength=N)
edge=(_co[:,0]<50.589)|(_co[:,0]>50.766)|(_co[:,1]<4.445)|(_co[:,1]>4.715)
so=np.where(edge&(outd==0)&(ind>0))[0];si=np.where(edge&(ind==0)&(outd>0))[0]
for a in so:
    if len(si)==0:break
    d=np.hypot((_co[si,0]-_co[a,0])*111.2,(_co[si,1]-_co[a,1])*70.6);j=d.argmin()
    if d[j]<0.6:eu.append(int(a));ev.append(int(si[j]));el.append(d[j]);et.append(1.0);ec.append(9000);ew.append(-1)
print('virtual links',len(so),len(si))
M=len(eu);eu=np.array(eu);ev=np.array(ev);el=np.array(el);t0e=np.array(et);ec=np.array(ec,float);ew=np.array(ew)
co=np.array(coords);print('graph',N,M,round(time.time()-t0,1))
from scipy.sparse.csgraph import connected_components
_,lab=connected_components(csr_matrix((np.ones(M),(eu,ev)),shape=(N,N)),connection='strong')
big=np.bincount(lab).argmax();SCC=lab==big;print('scc',SCC.sum())
def nearest(ll,mask=None):
    d=(co[:,0]-ll[0])**2*1.0+((co[:,1]-ll[1])*0.635)**2
    d=np.where(SCC if mask is None else (mask&SCC),d,1e9)
    return int(np.argmin(d))
def nodes_of(f):
    m=np.zeros(N,bool)
    for x in E:
        if f(x['tags']):
            for p in x['geometry']:
                k=(round(p['lat']*1e7),round(p['lon']*1e7))
                if k in nid:m[nid[k]]=True
    return m
mw=nodes_of(lambda t:t['highway']=='motorway')
def ext(f,key):
    m=nodes_of(f)&SCC;idx=np.where(m)[0];return int(idx[np.argmax(key(co[idx]))])
G={}
G['bxl_e411']=ext(lambda t:t['highway']=='motorway',lambda c:c[:,0]-c[:,1])
G['nam_e411']=ext(lambda t:t['highway']=='motorway',lambda c:c[:,1]-c[:,0])
G['n4_n']=ext(lambda t:t.get('ref')=='N4',lambda c:c[:,0])
G['n4_s']=ext(lambda t:t.get('ref')=='N4',lambda c:-c[:,0])
G['n25_w']=ext(lambda t:t.get('ref')=='N25',lambda c:-c[:,1])
G['n25_n']=ext(lambda t:t.get('ref')=='N25',lambda c:c[:,0])
G['n275_n']=ext(lambda t:t.get('ref')=='N275',lambda c:c[:,0])
G['n5_n']=ext(lambda t:t.get('ref')=='N5',lambda c:c[:,0])
G['n243']=ext(lambda t:t.get('ref')=='N243',lambda c:c[:,1])
for k,v in G.items():print(k,co[v])
INT={'lln_n':((50.6745,4.6125),5),'lln_w':((50.6655,4.6060),4),'lln_s':((50.6630,4.6180),4),'lln_e':((50.6705,4.6200),5),'scipark':((50.6640,4.6290),8),'gare_ott':((50.6738,4.5702),8),'wavre':((50.7160,4.6075),9),'wavre_n':((50.7290,4.6040),8),
 'cse':((50.6335,4.5670),3),'msg':((50.6330,4.6110),3),'genappe':((50.6110,4.4520),3),'rix':((50.7180,4.5100),4),'chau':((50.6850,4.7120),2),'lasne':((50.6880,4.4840),2),'clinique':((50.6675,4.5604),2)}
EXW={'bxl_e411':30,'nam_e411':8,'n4_n':6,'n275_n':8,'n5_n':4,'n25_w':6,'n25_n':4,'n4_s':3,'n243':2}
MAJ=nodes_of(lambda t:t['highway'] in('trunk','primary','secondary','tertiary'))
BX=N;N+=1;co=np.vstack([co,[[51.0,4.4]]]);SCC=np.append(SCC,False)
BXT={'bxl_e411':14,'n4_n':16,'n275_n':17,'n5_n':20}
_k=list(BXT);eu=np.append(eu,[G[k] for k in _k]);ev=np.append(ev,[BX]*4);el=np.append(el,[0]*4);t0e=np.append(t0e,[BXT[k] for k in _k]);ec=np.append(ec,[99999]*4);ew=np.append(ew,[-1]*4);M=len(eu)
EXW={'bxl':36,'nam_e411':5,'n25_w':4,'n25_n':3,'n4_s':2,'n243':1.5}
MAJ=np.append(MAJ,False)
DEST=[(k,BX if k=='bxl' else G[k],w) for k,w in EXW.items()]+[(k,nearest(ll,MAJ),w) for k,(ll,w) in INT.items()]
for d in DEST[len(EXW):]:print(d[0],co[d[1]])
TS={'bxl':36,'nam_e411':5,'n25_w':4,'n25_n':3,'n4_s':2,'n243':1.5,'lln_n':3.5,'lln_w':3,'lln_s':2.5,'lln_e':3,'scipark':6,'wavre':7,'wavre_n':6,'gare_ott':float(os.environ.get('GARE','3.5')),'clinique':float(os.environ.get('CLIN','1.2')),'cse':2.5,'msg':2.5,'genappe':2.5,'rix':3.5,'chau':1.5,'lasne':1.5}
BETA=float(os.environ.get('BETA','18'))
DN=[d[0] for d in DEST];DI=np.array([d[1] for d in DEST]);DW=np.array([d[2] for d in DEST],float)
NI=len(EXW)
# origins: residential way lengths inside communes
segs={}
for r in BN:
    n=r['tags'].get('name');s=[]
    for m in r['members']:
        if m['type']=='way' and m.get('role')=='outer' and m.get('geometry'):
            g=[(p['lat'],p['lon']) for p in m['geometry']];s+=list(zip(g,g[1:]))
    segs[n]=np.array(s)
def inside(pts,S):
    y=pts[:,0][:,None];x=pts[:,1][:,None]
    y1=S[:,0,0][None];x1=S[:,0,1][None];y2=S[:,1,0][None];x2=S[:,1,1][None]
    c=((y1>y)!=(y2>y))&(x<(x2-x1)*(y-y1)/(y2-y1+1e-15)+x1)
    return c.sum(1)%2==1
POP={'Ottignies-Louvain-la-Neuve':(31766,.97),'Wavre':(35564,1.22),'Rixensart':(23059,1.29),'Genappe':(16570,1.29),'Lasne':(14171,1.68),'Chaumont-Gistoux':(11893,1.56),'Court-Saint-Etienne':(10929,1.29),'Mont-Saint-Guibert':(8443,1.29)}
rn=[];rw=[]
for x in E:
    if x['tags']['highway'] in('residential','living_street','unclassified'):
        g=x['geometry'];L=sum(math.hypot((a['lat']-b['lat'])*111.2,(a['lon']-b['lon'])*70.6) for a,b in zip(g,g[1:]))
        mid=g[len(g)//2];k=(round(mid['lat']*1e7),round(mid['lon']*1e7))
        if k in nid:rn.append(nid[k]);rw.append(L)
rn=np.array(rn);rw=np.array(rw);kk=SCC[rn];rn=rn[kk];rw=rw[kk];pts=co[rn]
O=np.zeros(N)
# origine des trajets par commune (colonnes = ordre de POP), pour la décomposition par origine
OC=np.zeros((N,len(POP)))
for ci,(n,(pop,cph)) in enumerate(POP.items()):
    m=inside(pts,segs[n]);trips=pop/2.3*cph*float(os.environ.get('RATE','0.17'))
    O[rn[m]]+=rw[m]/rw[m].sum()*trips
    OC[rn[m],ci]+=rw[m]/rw[m].sum()*trips  # même règle que O (doublons non cumulés)
    print(n,m.sum(),round(trips))
print('origins total',round(O.sum()))
TGT=np.array([TS[d] for d in DN]);TGT=TGT/TGT.sum()*O.sum()
DW=np.array([TS[d] for d in DN],float)
# external inbound to internal attractors + through
EXIN={'nam_e411':2500,'bxl_e411':1500,'n4_s':900,'n25_w':800,'n243':800,'n25_n':600,'n5_n':400,'n275_n':400}
TH=float(os.environ.get('TH','1.2'))
THRU=[('nam_e411','bxl',3000),('bxl_e411','nam_e411',2000),('n25_w','n25_n',220),('n25_n','n25_w',220),('n25_w','nam_e411',300),('nam_e411','n25_w',300),('n25_w','n243',150),('n243','n25_w',150),('n4_s','bxl',300),('bxl_e411','n4_s',200),('n243','bxl',300),('bxl_e411','n243',150)]
NC=len(POP)+1  # communes + « extérieur » (trafic entrant et de transit)
def run():
    flow=np.zeros(M);pdest=None;porig=None
    cost=t0e.copy()
    K=6
    for it in range(K):
        A=csr_matrix((cost,(ev,eu)),shape=(N,N))  # reversed graph
        dist,pred=dijkstra(A,indices=DI,return_predecessors=True)
        # gravity demand o->d
        imp=np.exp(-dist/BETA)*DW[:,None];imp[~np.isfinite(dist)]=0
        bj=np.ones(len(DI))
        for _ in range(25):
            share=imp*bj[:,None];share=share/np.maximum(share.sum(0),1e-12)
            tot=(share*O[None,:]).sum(1);bj*=np.where(tot>0,TGT/np.maximum(tot,1e-9),1)
        share=imp*bj[:,None];share=share/np.maximum(share.sum(0),1e-12)
        if it==0:print('dest totals',{DN[j]:int((share[j]*O).sum()) for j in range(len(DI))})
        aon=np.zeros(M);pd=np.zeros((len(DI),M));po=np.zeros((NC,M))
        # edge lookup for tree: edge from n to pred[n] (forward graph u=n,v=pred)
        key={}
        order_cost=cost
        for j in range(len(DI)):
            dem=O*share[j]
            # demande par origine : une colonne par commune, la dernière pour l'extérieur
            F=np.zeros((N,NC));F[:,:-1]=OC*share[j][:,None]
            if j>=NI:
                for g,v in EXIN.items():dem[G[g]]+=v*DW[j]/DW[NI:].sum()
            for _o,_d,_v in THRU:
                if DN[j]==_d:dem[G[_o]]+=_v*TH
            F[:,-1]=dem-O*share[j]
            p=pred[j];d=dist[j];ok=np.isfinite(d)&(p>=0)
            if it==0:print(DN[j],ok.sum())
            idx=np.where(ok)[0];idx=idx[np.argsort(-d[idx])]
            f=dem.copy()
            for n in idx:
                f[p[n]]+=f[n]
            # même accumulation le long de l'arbre, colonne par colonne
            pidx=p[idx]
            for c in range(NC):
                fc=F[:,c].copy()
                if fc.any():
                    for n,q in zip(idx,pidx):fc[q]+=fc[n]
                    F[:,c]=fc
            # map node->edge
            ee=edge_of(idx,pidx)
            np.add.at(pd[j],ee,f[idx])
            for c in range(NC):np.add.at(po[c],ee,F[idx,c])
        aon=pd.sum(0)
        lam=1/(it+1);flow=(1-lam)*flow+lam*aon
        pdest=pd if pdest is None else (1-lam)*pdest+lam*pd
        porig=po if porig is None else (1-lam)*porig+lam*po
        cost=t0e*(1+0.15*(flow/ec)**4)
        print('iter',it,round(time.time()-t0,1),'max v/c',round((flow/ec).max(),2))
    return flow,pdest,porig
# edge lookup (u,v)->cheapest edge
ek={}
for i in np.argsort(-t0e):ek[(int(eu[i]),int(ev[i]))]=i
def edge_of(us,vs):return np.array([ek[(int(u),int(v))] for u,v in zip(us,vs)],dtype=int)
flow,pdest,porig=run()
print('controle origine/flux',round(float(np.abs(porig.sum(0)-flow).max()),3))
np.savez('flow.npz',flow=flow,pdest=pdest,porig=porig,ew=ew,eu=eu,ev=ev,el=el)
json.dump({'DN':DN,'ORIG':list(POP)+['Extérieur']},open('dn.json','w'))

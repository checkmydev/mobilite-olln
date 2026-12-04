import json,numpy as np
from collections import defaultdict
E=json.load(open('roads.json'))['elements']
z=np.load('flow.npz');flow=z['flow'];ew=z['ew'];eu=z['eu'];ev=z['ev']
pair=defaultdict(float);pw={}
for f,w,u,v in zip(flow,ew,eu,ev):
    if w<0:continue
    k=(min(u,v),max(u,v));pair[k]+=f;pw[k]=w
wf=defaultdict(float)
for k,f in pair.items():
    w=pw[k];wf[w]=max(wf[w],f)
def rep(lab,f):
    v=[wf[i] for i,x in enumerate(E) if f(x['tags'],x)]
    v=np.array(v) if v else np.array([0])
    print(f"{lab:35s} n={len(v):4d} med={np.median(v):7.0f} p90={np.percentile(v,90):7.0f} max={v.max():7.0f}")
box=lambda x,a,b,c,d:a<=x['geometry'][len(x['geometry'])//2]['lat']<=c and b<=x['geometry'][len(x['geometry'])//2]['lon']<=d
rep("E411 (motorway)",lambda t,x:t['highway']=='motorway' and t.get('ref') in('E411','A4'))
rep("N4 Wavre-LLN",lambda t,x:t.get('ref')=='N4' and box(x,50.67,4.60,50.71,4.65))
rep("N25 MSG/CSE",lambda t,x:t.get('ref')=='N25' and box(x,50.61,4.45,50.65,4.62))
rep("N238",lambda t,x:t.get('ref')=='N238')
rep("Bd Lauzelle",lambda t,x:t.get('name')=='Boulevard de Lauzelle')
rep("Avenue Lambermont",lambda t,x:t.get('name')=='Avenue Lambermont')
rep("Rue Grand'Rue Céroux",lambda t,x:t.get('name')=="Rue Grand'Rue")
rep("Rue Charles Dubois",lambda t,x:t.get('name')=="Rue Charles Dubois")
rep("Rue du Buston",lambda t,x:t.get('name')=="Rue du Buston")
rep("residential all",lambda t,x:t['highway']=='residential')
rep("tertiary all",lambda t,x:t['highway']=='tertiary')
rep("unclassified all",lambda t,x:t['highway']=='unclassified')
# top residential/unclassified
top=sorted([(wf[i],x['tags'].get('name') or '',x['tags']['highway'],round(x['geometry'][0]['lat'],3),round(x['geometry'][0]['lon'],3)) for i,x in enumerate(E) if x['tags']['highway'] in('residential','unclassified','living_street')],reverse=True)[:25]
for t in top:print([round(t[0])]+list(t[1:]))
json.dump({str(k):v for k,v in wf.items()},open('wf.json','w'))

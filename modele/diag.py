import numpy as np,json,sys
z=np.load('flow.npz');pd=z['pdest'];ew=z['ew'];eu=z['eu'];ev=z['ev'];DN=json.load(open('dn.json'))['DN']
E=json.load(open('roads.json'))['elements']
for w in map(int,sys.argv[1:]):
    ids=np.where(ew==w)[0];u0,v0=eu[ids[0]],ev[ids[0]]
    for a,b,lab in((u0,v0,'fwd'),(v0,u0,'bwd')):
        k=[i for i in ids if eu[i]==a and ev[i]==b]
        if not k:continue
        t=pd[:,k[0]];print(E[w]['tags'].get('name'),lab,int(t.sum()),{DN[j]:int(t[j]) for j in np.argsort(-t)[:8]})

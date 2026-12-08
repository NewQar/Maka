import numpy as np, json, struct
def write_skinned(path, V, F, J, W, H, names, parents, UV=None, color=(1,1,1,1), name='garment', extra=None, ibm=None):
    V=np.asarray(V,np.float32); F=np.asarray(F,np.uint32); J=np.asarray(J,np.uint16); W=np.asarray(W,np.float32)
    bin=bytearray(); views=[]; acc=[]
    def add(arr, target=None, comp=None, typ=None, minmax=False):
        off=len(bin); b=arr.tobytes(); bin.extend(b)
        while len(bin)%4: bin.append(0)
        v={'buffer':0,'byteOffset':off,'byteLength':len(b)}
        if target: v['target']=target
        views.append(v); a={'bufferView':len(views)-1,'componentType':comp,'count':len(arr),'type':typ}
        if minmax: a['min']=arr.min(0).tolist(); a['max']=arr.max(0).tolist()
        acc.append(a); return len(acc)-1
    attrs={'POSITION':add(V,34962,5126,'VEC3',True),'JOINTS_0':add(J,34962,5123,'VEC4'),'WEIGHTS_0':add(W,34962,5126,'VEC4')}
    if UV is not None: attrs['TEXCOORD_0']=add(np.asarray(UV,np.float32),34962,5126,'VEC2')
    for k,arr in (extra or {}).items():
        arr=np.asarray(arr,np.float32); attrs[k]=add(arr,34962,5126,{1:'SCALAR',2:'VEC2',3:'VEC3',4:'VEC4'}[arr.shape[1]])
    ind=add(F.reshape(-1),34963,5125,'SCALAR')
    IBM=np.zeros((len(names),16),np.float32)
    for i in range(len(names)):
        M=np.eye(4); M[:3,3]=-H[i]
        if ibm is not None: M=ibm[i]
        IBM[i]=M.T.reshape(-1)
    ibm=add(IBM,None,5126,'MAT4')
    idx={n:i for i,n in enumerate(names)}
    nodes=[{'name':name,'mesh':0,'skin':0}]
    for i,n in enumerate(names):
        p=parents[i]; rel=H[i]-(H[idx[p]] if p else 0); nodes.append({'name':str(n),'translation':[float(x) for x in rel]})
    for i,n in enumerate(names):
        kids=[1+j for j in range(len(names)) if parents[j]==n]
        if kids: nodes[1+i]['children']=kids
    g={'asset':{'version':'2.0','generator':'MAKA garment'},'scene':0,'scenes':[{'nodes':[0,1]}],'nodes':nodes,
       'meshes':[{'primitives':[{'attributes':attrs,'indices':ind,'material':0}]}],
       'materials':[{'name':name,'pbrMetallicRoughness':{'baseColorFactor':list(color),'roughnessFactor':0.9,'metallicFactor':0},'doubleSided':True}],
       'skins':[{'joints':list(range(1,1+len(names))),'inverseBindMatrices':ibm,'skeleton':1}],
       'accessors':acc,'bufferViews':views,'buffers':[{'byteLength':len(bin)}]}
    js=json.dumps(g).encode()
    while len(js)%4: js+=b' '
    out=b'glTF'+struct.pack('<II',2,12+8+len(js)+8+len(bin))+struct.pack('<I',len(js))+b'JSON'+js+struct.pack('<I',len(bin))+b'BIN\x00'+bytes(bin)
    open(path,'wb').write(out); return len(out)

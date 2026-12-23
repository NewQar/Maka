"""Flat pictures (mix and match, product cards, AI try-on) shot from the 3D garments themselves, so both views show the same clothes.
/home/claude/work/shared/heavy python3 tools/v2/stage/flatshots.py            every picture
/home/claude/work/shared/heavy python3 tools/v2/stage/flatshots.py jacket denim cord      only these (names from SETS)
Colourable pieces become a 2x2 sheet (light, shine, colour mask, outline) worked out from two shots, one in mid grey and one in black.
Full-colour pieces (embroidered jeans) become one finished picture. Needs the site on port 3100."""
import sys,os,json,base64,numpy as np,cv2; from playwright.sync_api import sync_playwright
#      picture: (slot, 3D asset, fabric, angle, camera height, px per metre)
SETS={'tee':('top','tee-clo','jersey'),'tee-classic':('top','tee-classic','jersey'),'lstee':('top','lstee','jersey'),'hoodie':('top','hoodie','fleece'),'knit':('top','hoodie-knit','knit'),'biker':('top','biker','leather'),
 'jacket':('top','jacket','twill'),'denim':('top','jacket','denim'),'cord':('top','jacket','cord'),'straight':('bottom','pants','twill'),'relaxed':('bottom','wide','canvas'),'wide':('bottom','wide','canvas'),'cargo':('bottom','cargo','canvas'),
 'shorts':('bottom','shorts','twill'),'jeans':('bottom','jeans','denim'),'cap':('hat','cap','twill',52,.16,2000),'fitted':('hat','fitted','twill',52,.16,2000),'bucket':('hat','bucket','canvas',28,.12,2000),
 'sneaker':('shoes','sneaker','leather',0,.30,2000),'slide':('shoes','slide','rubber',0,.30,2000),'3d-jeans-tecoma':('bottom','jeans-tecoma','denim'),'3d-jeans-bungaraya':('bottom','jeans-bungaraya','denim'),'3d-jeans-melur':('bottom','jeans-melur','denim')}
HERE=os.path.dirname(os.path.abspath(__file__)); R=HERE+'/../../../public'; os.system(f'node {HERE}/manifest.mjs'); FJ=R+'/flat/flat.json'
JS="""async ({asset,slot,fabric,px,s,angle,el,color,box:B}) => { const {st,w,THREE,cam}=__fit; st.keep = st.keep || st.frame.bind(st); st.frame=()=>false; st.floor.visible=false; const none={r:null,sig:'none'}, pieces={hat:none,top:none,bottom:none,shoes:none};
 pieces[slot]={sig:asset+color+fabric,r:{asset,style:asset.split('-')[0],variant:asset,fabric,color,p:{}}}; await w.dress({fig:'man',pieces}); w.hideBody(true); w.root.position.y=0; w.root.updateMatrixWorld(true); const box=new THREE.Box3().setFromObject(w.slots[slot].obj), c=box.getCenter(new THREE.Vector3()), z=box.getSize(new THREE.Vector3());
 const a=angle*Math.PI/180, W=Math.abs(z.x*Math.cos(a))+Math.abs(z.z*Math.sin(a))+.08, H=z.y*Math.cos(el)+z.z*Math.sin(el)+.08, D=7, pw=Math.round(W*px/2)*2, ph=Math.round(H*px/2)*2; st.samples=s; st.setSize(pw,ph,1); cam.fov=2*Math.atan(H/2/D)*180/Math.PI; cam.near=1; cam.far=14; cam.updateProjectionMatrix(); cam.position.set(c.x+Math.sin(a)*Math.cos(el)*D,c.y+Math.sin(el)*D,c.z+Math.cos(a)*Math.cos(el)*D); cam.lookAt(c);
 st.touch(); for(let i=0;i<s+3;i++) st.keep(0); return {url:st.renderer.domElement.toDataURL(),used:w.slots[slot].g.v2,x:c.x-W/2,y:c.y+H/2}; }"""
lin=lambda g:np.where(g<=.04045,g/12.92,((g+.055)/1.055)**2.4)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']); pg=b.new_page(viewport={'width':200,'height':200}); pg.set_default_timeout(560000); pg.on('pageerror',lambda e:print('ERR',e)); pg.goto('http://localhost:3100/fit?s=0'); pg.wait_for_function('window.__ready===true')
    for n in sys.argv[1:] or SETS:
        slot,a,f,*o=SETS[n]; ang,el,px=o or (0,0,1000); full=n.startswith('3d-')
        def shot(c): r=pg.evaluate(JS,dict(asset=a,slot=slot,fabric=f,px=px,s=20,angle=ang,el=el,color=c)); assert r['used'],a+' has no v2 file'; return cv2.imdecode(np.frombuffer(base64.b64decode(r['url'].split(',')[1]),np.uint8),-1),r
        im,r=shot('#bcbcbc'); al=im[...,3]; k=al>8; ys=np.where(k.any(1))[0]; xs=np.where(k.any(0))[0]; y0,x0=max(ys[0]-3,0),max(xs[0]-3,0); cut=lambda q:q[y0:ys[-1]+4,x0:xs[-1]+4]; im=cut(im); h,w=im.shape[0]//2*2,im.shape[1]//2*2; im=im[:h,:w]; J=json.load(open(FJ))
        m=dict(w=w,h=h,pxm=float(px),x=round(r['x']+x0/px,4) if slot!='hat' else round(-w/2/px,4),y=round(r['y']-y0/px,4) if slot!='hat' else round(h/2/px,4))
        if full: cv2.imwrite(f'{R}/flat/{n}.webp',im,[cv2.IMWRITE_WEBP_QUALITY,88]); m['full']=n+'.webp'
        else:
            bl=cut(shot('#000000')[0])[:h,:w]; G=lin(im[...,:3].astype(float)/255)@[.07,.71,.22]; K=lin(bl[...,:3].astype(float)/255)@[.07,.71,.22]; d=np.maximum(G-K,0); mask=np.clip(d/np.maximum(G,1e-4)*1.25-.12,0,1); mask=np.where(d>.02,mask,mask*0+(G<.03)*1.0); mask=cv2.GaussianBlur((mask>.45).astype(np.float32),(0,0),.7)
            alb=.5026; L=d/alb*mask+G*(1-mask); S=K*mask; e=lambda v:(np.clip(v,0,1)**(1/2.2)*255+.5).astype(np.uint8)
            cv2.imwrite(f'{R}/flat/{n}.webp',np.vstack([np.hstack([e(L/1.395),e(S/.7)]),np.hstack([(mask*255).astype(np.uint8),im[...,3]])]),[cv2.IMWRITE_WEBP_QUALITY,88])
        if n=='tee': A=im[...,3]>128; m['hem']=[[round(x,2),round(m['y']-(np.where(A[:,int((x-m['x'])*px)])[0].max())/px,4)] for x in np.arange(-.21,.2101,.03) if 0<=int((x-m['x'])*px)<w and A[int((m['y']-1.0)*px),int((x-m['x'])*px)]]
        J[n]=m; json.dump(J,open(FJ,'w'),separators=(',',':')); print(n,w,h,os.path.getsize(f'{R}/flat/{n}.webp')//1024,'KB',flush=True)
    b.close()

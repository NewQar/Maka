"""Pictures for the flat view, product cards and AI try-on, taken in the 3D studio, for pieces the flat set has no picture of.
/home/claude/work/shared/heavy python3 tools/v2/stage/flatshots.py jeans-tecoma [jeans-bungaraya ...]     full-colour pieces -> public/flat/3d-<asset>.webp
/home/claude/work/shared/heavy python3 tools/v2/stage/flatshots.py slide:shoes                              colourable pieces -> public/flat/<asset>.webp (light, shine, mask, outline)"""
import sys,os,json,base64,numpy as np,cv2; from playwright.sync_api import sync_playwright
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../../public'); os.system('node '+os.path.join(os.path.dirname(os.path.abspath(__file__)),'manifest.mjs')); FJ=R+'/flat/flat.json'
JS="""async ({asset,slot,fig,px,s,angle}) => { const {st,w,THREE,cam,piece}=__fit; __fit.busy=true; st.frame0 = st.frame0 || st.frame; st.floor.visible=false; w.hideBody(true); const none={r:null,sig:'none'}, pieces={hat:none,top:none,bottom:none,shoes:none};
 pieces[slot]={sig:asset,r:{asset,style:asset.split('-')[0],variant:asset,fabric:slot==='bottom'?'denim':'twill',color:'#ffffff',p:{}}}; await w.dress({fig,pieces}); w.hideBody(true); const box=new THREE.Box3().setFromObject(w.slots[slot].obj), c=box.getCenter(new THREE.Vector3()), z=box.getSize(new THREE.Vector3());
 const a=angle*Math.PI/180, W=Math.abs(z.x*Math.cos(a))+Math.abs(z.z*Math.sin(a))+.06, H=z.y+.06+(slot==='shoes'?z.z*.5:0), pw=Math.round(W*px), ph=Math.round(H*px); st.samples=s; st.n=0; const D=5, e=slot==='shoes'?.22:0; st.setSize(pw,ph,1); cam.fov=2*Math.atan(H/2/D)*180/Math.PI; cam.near=1; cam.far=12; cam.updateProjectionMatrix(); cam.position.set(c.x+Math.sin(a)*Math.cos(e)*D,c.y+Math.sin(e)*D,c.z+Math.cos(a)*Math.cos(e)*D); cam.lookAt(c);
 st.touch(); for(let i=0;i<s+3;i++) st.frame(0); return {url:st.renderer.domElement.toDataURL(),w:pw,h:ph,x:c.x-W/2,y:c.y+H/2+(w.root.position.y?-w.root.position.y:0)}; }"""
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']); pg=b.new_page(viewport={'width':200,'height':200}); pg.set_default_timeout(560000); pg.on('pageerror',lambda e:print('ERR',e))
    for it in sys.argv[1:]:
        a,*o=it.split(':'); slot=o[0] if o else 'bottom'; pg.goto('http://localhost:3100/fit?s=0'); pg.wait_for_function('window.__ready===true'); r=pg.evaluate(JS,dict(asset=a,slot=slot,fig='man',px=1000 if slot!='shoes' else 1600,s=32,angle=0 if slot!='shoes' else -38)); im=cv2.imdecode(np.frombuffer(base64.b64decode(r['url'].split(',')[1]),np.uint8),-1); J=json.load(open(FJ)); px=1000 if slot!='shoes' else 1600; k=im[...,3]>8; ys=np.where(k.any(1))[0]; xs=np.where(k.any(0))[0]; y0,y1,x0,x1=max(ys[0]-3,0),ys[-1]+4,max(xs[0]-3,0),xs[-1]+4; im=im[y0:y1,x0:x1]; im=im[:im.shape[0]//2*2,:im.shape[1]//2*2]; r['x']+=x0/px; r['y']-=y0/px; r['h'],r['w']=im.shape[:2]
        if slot!='shoes':
            cv2.imwrite(f'{R}/flat/3d-{a}.webp',im,[cv2.IMWRITE_WEBP_QUALITY,88]); J['3d-'+a]=dict(w=r['w'],h=r['h'],pxm=float(px),x=round(r['x'],4),y=round(r['y'],4),full=f'3d-{a}.webp')
        else:
            g=im[...,:3].max(2).astype(float)/255; lin=np.where(g<=.04045,g/12.92,((g+.055)/1.055)**2.4); L=(np.clip(lin/1.395,0,1)**(1/2.2)*255).astype(np.uint8); z=np.zeros_like(L); f=np.full_like(L,255)
            cv2.imwrite(f'{R}/flat/{a}.webp',np.vstack([np.hstack([L,z]),np.hstack([f,im[...,3]])]),[cv2.IMWRITE_WEBP_QUALITY,90]); J[a]=dict(w=r['w'],h=r['h'],pxm=float(px),x=round(r['x'],4),y=round(r['y'],4))
        json.dump(J,open(FJ,'w'),separators=(',',':')); print(a,r['w'],r['h'],os.path.getsize(f"{R}/flat/{'' if slot=='shoes' else '3d-'}{a}.webp")//1024,'KB')
    b.close()

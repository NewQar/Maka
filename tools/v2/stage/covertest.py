"""Layer test: every top x trousers x figure, 8 views, no skin, no cloth insides and no trousers where they shouldn't be.
/home/claude/work/shared/heavy python3 tools/v2/stage/covertest.py [--tops a,b] [--bottoms a,b] [--figs man,woman] [--out sheet.jpg]   exit code 1 if anything shows."""
import argparse,os,base64,sys,time
import numpy as np,cv2
from playwright.sync_api import sync_playwright
ap=argparse.ArgumentParser(); ap.add_argument('--tops',default='tee-clo,tee-classic,lstee,hoodie,hoodie-knit,jacket,biker,'); ap.add_argument('--bottoms',default='pants,wide,cargo,jeans-tecoma,shorts'); ap.add_argument('--figs',default='man,woman'); ap.add_argument('--out',default='/tmp/covertest.jpg'); ap.add_argument('--host',default='http://localhost:3100'); a=ap.parse_args()
os.system('node '+os.path.join(os.path.dirname(os.path.abspath(__file__)),'manifest.mjs'))
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']); pg=b.new_page(viewport={'width':300,'height':300}); pg.set_default_timeout(560000)
    pg.on('console',lambda m:print('PAGE',m.text[:300]) if m.type=='error' else None); pg.on('pageerror',lambda e:print('ERR',str(e)[:400])); pg.goto(a.host+'/fit?s=0',wait_until='domcontentloaded'); pg.wait_for_function('window.__ready===true'); t=time.time()
    r=pg.evaluate(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'covertest.js')).read().split('*/',1)[1],dict(figs=a.figs.split(','),tops=a.tops.split(','),bottoms=a.bottoms.split(','),shoes='sneaker',keep=3)); b.close()
# cyan at the edge of a fold or an open pocket is normal cloth, so only a real patch of it counts
bad=[o for o in r['out'] if o['magenta']+o['red']>0 or o['cyan']>400]; print(len(r['out']),'outfits,',len(bad),'with something showing, %.0f s'%(time.time()-t))
for o in sorted(bad,key=lambda o:-(o['magenta']+o['cyan']+o['red']))[:40]: print(' ',o)
if r['pics']:
    T=[]; 
    for n,u in r['pics'][:14]: im=cv2.imdecode(np.frombuffer(base64.b64decode(u.split(',')[1]),np.uint8),1); cv2.putText(im,n,(4,14),0,.42,(255,255,255),1); T.append(im)
    while len(T)%7: T.append(np.zeros_like(T[0]))
    cv2.imwrite(a.out,np.vstack([np.hstack(T[i:i+7]) for i in range(0,len(T),7)]))
sys.exit(1 if bad else 0)

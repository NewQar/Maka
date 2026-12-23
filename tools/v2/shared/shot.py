#!/usr/bin/env python3
"""Realtime preview (the real site look): /home/claude/work/shared/heavy python3 /home/claude/work/shared/shot.py out.png "fig=tall&top=tee-clo:%23e8e4dc&bottom=jeans&shoes=sneaker" [--views 0,35,90,180] [--focus x,y,z,h] [--px 700] [--w 434] [--s 24] [--dpr 1] [--live]
Same params as /fit (see public/fit.html). '#' may be written as is. Several views are tiled side by side. Prints which files were used, and any page errors."""
import argparse,time,subprocess,io
from playwright.sync_api import sync_playwright
ap=argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('q'); ap.add_argument('--views'); ap.add_argument('--focus'); ap.add_argument('--px',type=int,default=700); ap.add_argument('--w',type=int); ap.add_argument('--s',type=int,default=24); ap.add_argument('--dpr',type=float,default=1); ap.add_argument('--live',action='store_true'); ap.add_argument('--host',default='http://localhost:3100'); a=ap.parse_args()
subprocess.run(['node','/home/claude/maka/tools/v2/stage/manifest.mjs'])
q=a.q.lstrip('?').replace('#','%23'); focus=a.focus or ('focus=' in q); w=a.w or (a.px if focus else int(a.px*.62)); T=[]
import numpy as np,cv2
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    pg=b.new_page(viewport={'width':w,'height':a.px},device_scale_factor=a.dpr); pg.set_default_timeout(560000)
    seen=set()
    def con(m):
        if m.type in('error','warning') and 'GPU stall' not in m.text and m.text not in seen: seen.add(m.text); print('PAGE',m.type,m.text[:1500])
    pg.on('console',con); pg.on('pageerror',lambda e:print('PAGE ERROR',e))
    for i,v in enumerate((a.views or '').split(',')):
        u=f'{a.host}/fit?{q}&clean=1&s={a.s}'+(f'&view={v}' if v else '')+(f'&focus={a.focus}' if a.focus else '')+('&live=1' if a.live else '')
        t=time.time(); pg.goto(u,wait_until='domcontentloaded'); pg.wait_for_function('window.__ready===true',timeout=560000)
        if not i: print(pg.evaluate('JSON.stringify({used:__fit.used,error:__fit.error,ms:__fit.ms,tris:__fit.st.renderer.info.render.triangles})'))
        T.append(cv2.imdecode(np.frombuffer(pg.screenshot(timeout=560000),np.uint8),1)); print('view',v or 0,'%.1fs'%(time.time()-t))
    b.close()
cv2.imwrite(a.out,np.hstack(T))

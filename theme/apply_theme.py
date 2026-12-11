"""Applies the eldritch carnival theme to an unthemed app/index.html (already applied to the current app; do not run it twice).
Usage: python theme/apply_theme.py <unthemed index.html> <output.html> <fontsource folder>"""
import base64, math
import sys
SRC, OUT = sys.argv[1], sys.argv[2]  # an app/index.html WITHOUT the theme, and where to write the themed page
F = sys.argv[3] + '/'  # folder holding npm-packed @fontsource/sancreek and @fontsource/im-fell-english
b64=lambda p: base64.b64encode(open(p,'rb').read()).decode()
san=b64(F+'fontsource-sancreek-5.3.1/package/files/sancreek-latin-400-normal.woff2')
import glob
ART={k:b64('theme/art/'+k+'.webp') for k in ['sky','curtain','valance','velvet','tentacles','moon','iris']}
fell_dir=glob.glob(F+'fontsource-im-fell-english*/package/files/')[0]
fell=b64(fell_dir+'im-fell-english-latin-400-normal.woff2'); felli=b64(fell_dir+'im-fell-english-latin-400-italic.woff2')
t=open(SRC).read()
def rep(a,b):
    global t
    assert t.count(a)==1,(a[:80],t.count(a)); t=t.replace(a,b)

# ---------- tentacle: filled tapering shape with suckers ----------
def bez(p0,p1,p2,p3,u):
    return [ (1-u)**3*p0[i]+3*(1-u)**2*u*p1[i]+3*(1-u)*u*u*p2[i]+u**3*p3[i] for i in (0,1)]
def tentacle(segs,w0,suck_side=1):
    pts=[]
    for (p0,p1,p2,p3) in segs:
        for k in range(24): pts.append(bez(p0,p1,p2,p3,k/24))
    pts.append(segs[-1][3])
    n=len(pts); L=[];R=[];suck=[]
    for i,p in enumerate(pts):
        a=pts[max(0,i-1)]; b=pts[min(n-1,i+1)]
        dx,dy=b[0]-a[0],b[1]-a[1]; d=math.hypot(dx,dy) or 1
        nx,ny=-dy/d,dx/d; w=w0*(1-i/n)**1.15+0.6
        L.append((p[0]+nx*w,p[1]+ny*w)); R.append((p[0]-nx*w,p[1]-ny*w))
        if i%5==2 and i<n*0.85: suck.append((p[0]+nx*w*0.55*suck_side,p[1]+ny*w*0.55*suck_side,max(1.2,w*0.32)))
    path='M'+' L'.join(f'{x:.1f} {y:.1f}' for x,y in L+R[::-1])+'Z'
    s=''.join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}"/>' for x,y,r in suck)
    return path,s
tp,ts=tentacle([((40,300),(30,230),(110,210),(90,150)),((90,150),(70,95),(150,90),(140,50)),((140,50),(132,20),(100,22),(108,40))],22,-1)
tp2,ts2=tentacle([((60,300),(80,250),(20,220),(40,170)),((40,170),(58,125),(10,105),(30,80)),((30,80),(42,62),(66,70),(56,84))],15,1)
def tent_svg(cls):
    return (f'<svg class="ctent {cls}" viewBox="0 0 200 300" aria-hidden="true"><defs><linearGradient id="tg{cls}" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#14091f"/><stop offset=".6" stop-color="#2a1340"/><stop offset="1" stop-color="#4b2370"/></linearGradient></defs>'
            f'<g class="ctw a"><path d="{tp}" fill="url(#tg{cls})"/><g fill="#7c4aa8" opacity=".55">{ts}</g></g>'
            f'<g class="ctw b"><path d="{tp2}" fill="url(#tg{cls})" opacity=".9"/><g fill="#7c4aa8" opacity=".5">{ts2}</g></g></svg>')
craters=''.join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#7c97a6" opacity="{o}"/>' for x,y,r,o in [(-34,-30,9,.25),(30,34,7,.22),(38,-26,5,.2),(-30,36,4,.2),(6,-46,5,.18)])
moon=('<svg class="cmoon" viewBox="-80 -80 160 160" aria-hidden="true"><defs><radialGradient id="mg" cx=".38" cy=".35"><stop offset="0" stop-color="#e3f1f4"/><stop offset=".7" stop-color="#a9c4cf"/><stop offset="1" stop-color="#7d97a5"/></radialGradient>'
      '<radialGradient id="ig"><stop offset="0" stop-color="#f1d6ff"/><stop offset=".35" stop-color="#b47bff"/><stop offset=".8" stop-color="#5b1fa8"/><stop offset="1" stop-color="#25073f"/></radialGradient>'
      '<clipPath id="eyeclip"><path d="M-44 0 Q 0 -30 44 0 Q 0 30 -44 0Z"/></clipPath></defs>'
      f'<image href="data:image/webp;base64,{ART["moon"]}" x="-66" y="-66" width="132" height="132"/>'
      '<g class="clid"><path d="M-44 0 Q 0 -30 44 0 Q 0 30 -44 0Z" fill="#1a0b26"/><g clip-path="url(#eyeclip)"><g class="ceye-iris"><image href="data:image/webp;base64,'+ART['iris']+'" x="-18" y="-18" width="36" height="36"/><ellipse rx="3.4" ry="13" fill="#07020c"/><circle cx="-6" cy="-7" r="3" fill="#fff" opacity=".8"/></g></g>'
      '<path d="M-44 0 Q 0 -30 44 0" fill="none" stroke="#3b1f4f" stroke-width="2.5"/><path d="M-44 0 Q 0 30 44 0" fill="none" stroke="#3b1f4f" stroke-width="1.5"/></g></svg>')
skull=('<svg class="ccrest" viewBox="0 0 120 64" aria-hidden="true"><defs><linearGradient id="gold" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f6d58b"/><stop offset=".5" stop-color="#c9963f"/><stop offset="1" stop-color="#7a5520"/></linearGradient></defs>'
       '<path d="M4 50 C 20 50 22 34 38 36 C 30 44 34 52 44 52 M116 50 C 100 50 98 34 82 36 C 90 44 86 52 76 52" fill="none" stroke="url(#gold)" stroke-width="4" stroke-linecap="round"/>'
       '<path d="M60 6 C 44 6 36 17 36 29 C 36 37 41 41 45 43 L45 52 L75 52 L75 43 C 79 41 84 37 84 29 C 84 17 76 6 60 6Z" fill="url(#gold)" stroke="#4a3010" stroke-width="1.5"/>'
       '<path d="M45 27 C 45 22 53 21 55 26 C 56 31 51 34 47 33 C 45 32 45 30 45 27Z M75 27 C 75 22 67 21 65 26 C 64 31 69 34 73 33 C 75 32 75 30 75 27Z" fill="#1a0b14"/>'
       '<circle cx="50" cy="28" r="1.6" fill="#b47bff"/><circle cx="70" cy="28" r="1.6" fill="#b47bff"/>'
       '<path d="M60 33 L57 39 L63 39Z" fill="#1a0b14"/><path d="M49 45 V52 M54 45 V52 M60 45 V52 M66 45 V52 M71 45 V52" stroke="#4a3010" stroke-width="1.6"/></svg>')
sign=(f'<section class="csign" aria-label="Midway Run Helper"><div class="cdrape l"></div><div class="cdrape r"></div>{moon}<div class="ctent l"><div class="ctw"></div></div><div class="ctent r"><div class="ctw"></div></div>'
      f'<div class="cboard">{skull}<span class="cpre">Step closer, if you dare, to the</span><h1 class="ctitle">Midway of Madness</h1><div class="cribbon"><span>Run Helper</span></div>'
      '<p class="csub">Pick your hero, show your souvenir, and we\'ll tell you what to buy.</p><p class="cwhisper">The Midway remembers every run.</p></div></section>')
assert '`' not in sign and '${' not in sign
rep("body=`<h2 class=\"rq\">Who are you playing?</h2>","body=`${carnivalSign()}<h2 class=\"rq\">Who are you playing?</h2>")
rep("function heroCard(k){","function carnivalSign(){return `"+sign+"`}\nfunction heroCard(k){")
rep('<div id="run"></div>','<div class="cgrain" aria-hidden="true"></div><div id="run"></div>')
# the eye follows the pointer
rep("document.addEventListener('pointermove',e=>{","document.addEventListener('pointermove',e=>{const iris=document.querySelector('.ceye-iris');if(iris){const b=iris.ownerSVGElement.getBoundingClientRect(),cx=b.left+b.width/2,cy=b.top+b.height/2,dx=e.clientX-cx,dy=e.clientY-cy,d=Math.hypot(dx,dy)||1,m=Math.min(1,d/400);iris.setAttribute('transform',`translate(${(dx/d*16*m).toFixed(1)} ${(dy/d*7*m).toFixed(1)})`)}\n");
pass

noise="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='3' stitchTiles='stitch'/%3E%3CfeColorMatrix values='0 0 0 0 1 0 0 0 0 1 0 0 0 0 1 0 0 0 .55 0'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E"
cracks="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='320' height='220'%3E%3Cg fill='none' stroke='%235a3a1a' stroke-opacity='.28' stroke-width='.8'%3E%3Cpath d='M0 40 L40 52 L62 44 L90 70 L130 66 L150 92'/%3E%3Cpath d='M62 44 L70 20 L96 8'/%3E%3Cpath d='M210 0 L200 30 L222 58 L214 90 L240 120 L236 160'/%3E%3Cpath d='M222 58 L262 64 L290 50 L320 58'/%3E%3Cpath d='M40 220 L52 190 L84 176 L96 150'/%3E%3Cpath d='M84 176 L120 186 L150 172'/%3E%3Cpath d='M260 220 L270 196 L300 186'/%3E%3C/g%3E%3C/svg%3E"
skullico="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 20 20'%3E%3Cpath d='M10 1C5 1 3 4.5 3 8c0 2.4 1.4 3.6 2.6 4.2V15h8.8v-2.8C15.6 11.6 17 10.4 17 8c0-3.5-2-7-7-7z' fill='%23c9963f'/%3E%3Ccircle cx='7' cy='8' r='1.8' fill='%23120a1c'/%3E%3Ccircle cx='13' cy='8' r='1.8' fill='%23120a1c'/%3E%3Cpath d='M10 10.2l-1 1.8h2z' fill='%23120a1c'/%3E%3C/svg%3E"
css=open('theme/eldritch.css').read()+open('theme/eldritch_art.css').read()
for k,v in ART.items(): css=css.replace('@@'+k.upper()+'@@','data:image/webp;base64,'+v)
css=css.replace('@@NOISE@@',noise).replace('@@CRACKS@@',cracks).replace('@@SKULL@@',skullico)
css=(f'@font-face{{font-family:Sancreek;font-display:swap;src:url(data:font/woff2;base64,{san}) format("woff2")}}\n'
     f'@font-face{{font-family:"IM Fell English";font-display:swap;src:url(data:font/woff2;base64,{fell}) format("woff2")}}\n'
     f'@font-face{{font-family:"IM Fell English";font-style:italic;font-display:swap;src:url(data:font/woff2;base64,{felli}) format("woff2")}}\n')+css
i=t.rfind('</style>',0,t.find('<script>'))
t=t[:i]+css+t[i:]
open(OUT,'w').write(t)
print('built',len(t))

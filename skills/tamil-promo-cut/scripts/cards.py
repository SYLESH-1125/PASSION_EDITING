"""Tamil-promo card renderer: deterministic frame-by-frame PNG sequences at 30 fps, rendered in headless
Chromium (HarfBuzz shaping, so Tamil vowel signs like கொ / கூ / ரஜினி come out right; PIL cannot do this
without raqm).

Every card type and every timing below comes from the frame-by-frame measurements in
references/measurements.md (17 official Tamil promos, all 24 fps sources, timings converted to f30).

usage (python = a Python with playwright + chromium installed):
  python -I cards.py SPEC_JSON OUT_DIR
SPEC_JSON = {"type": "...", "frames": N, ...type params...}  -> OUT_DIR/f_00000.png ...

types
  credit      role + name, small tracked caps, 3-frame glow-in, hard cut out      (Leo/Coolie/Vikram crew cards, 30 f)
  hero_name   prefix + giant name, 4-frame scale/flash entry                       (THALAPATHY VIJAY, 76 f)
  dotmatrix   LED dot grid ripples, words light left->right, gold name slams in    (SUPER STAR RAJNI, 177 f)
  title_build Tamil title stroke/particle build 45 f + ornament draw 45 f + hold    (Vikram title, ~120 f)
  lang_flip   one title per language, coin flip (edge-on) between                  (Coolie emblem, ~55 f each, 6 f flip)
  flat        flat brand-colour card, bold condensed text                          (Master: AN ANIRUDH / MASTER / date)
  billing     title + credits block + release line                                  (end of every trailer, 50-120 f)
  beatflip    flat illustrated credit, colourway flips every beat                   (Kaavaalaa promo, 1 beat each)
  lyric       transparent two-layer lyric type, giant word + small sung word        (Monica / Hukum lyric videos)
  any type + "strobe": [on, off, cycles]  -> card blinks against black              (Naa Ready THALAPATHY VIJAY card)
"""
import json, os, sys, html

W, H = 1920, 1080

PAGE = r"""<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;width:1920px;height:1080px;background:#000;overflow:hidden}
#c{position:absolute;inset:0}
.tamil{font-family:'Nirmala UI','Latha',sans-serif}
.serif{font-family:'Times New Roman',Georgia,serif}
.sans{font-family:'Bahnschrift','Arial Narrow','Segoe UI',Arial,sans-serif}
.gold{background:linear-gradient(180deg,#fff2c4 0%,#f1c560 38%,#b47a22 62%,#ffd98a 100%);-webkit-background-clip:text;background-clip:text;color:transparent}
.silver{background:linear-gradient(180deg,#ffffff 0%,#cfd3d8 40%,#6c7178 58%,#e9ecef 100%);-webkit-background-clip:text;background-clip:text;color:transparent}
.orange{color:#e47a2c}
.white{color:#f2f2f2}
.center{position:absolute;left:0;right:0;text-align:center}
</style></head><body><canvas id="bg" width="1920" height="1080" style="position:absolute;inset:0"></canvas><div id="c"></div>
<script>
const S = __SPEC__;
function rnd(i){let x=Math.sin(i*127.1+311.7)*43758.5453;return x-Math.floor(x)}
function ease(t){t=Math.min(1,Math.max(0,t));return 1-Math.pow(1-t,3)}
function bg(f){
  const g=document.getElementById('bg').getContext('2d');
  if(S.transparent){g.clearRect(0,0,1920,1080);document.body.style.background='transparent';document.documentElement.style.background='transparent';return}
  g.fillStyle=S.bg_color||'#000';g.fillRect(0,0,1920,1080);
  if(S.texture==='embers'){
    // grunge vignette + drifting embers (Leo cards)
    const r=g.createRadialGradient(960,540,100,960,540,1100);r.addColorStop(0,'rgba(60,35,20,0.55)');r.addColorStop(1,'rgba(0,0,0,1)');
    g.fillStyle=r;g.fillRect(0,0,1920,1080);
    for(let i=0;i<90;i++){const x=(rnd(i)*1920+f*(0.6+rnd(i+9)*1.4))%1920,y=(rnd(i+3)*1080-f*(0.8+rnd(i+5)*1.6)+5000)%1080;
      const a=0.25+0.6*Math.abs(Math.sin(f*0.13+i));g.fillStyle=`rgba(255,${120+rnd(i+7)*80|0},40,${a})`;
      g.beginPath();g.arc(x,y,1+rnd(i+1)*2.2,0,7);g.fill();}
  }
}
function set(h){document.getElementById('c').innerHTML=h}
function esc(s){return s}
const R = {
 credit(f){ // 3-frame glow-in, then static hold. Hard cut out (no fade) - measured Leo/Coolie/Vikram.
   const t=ease(f/3), blur=(1-t)*8, ls=(S.tracking||0.32)+(1-t)*0.18, op=t;
   const cls=S.color||'gold';
   set(`<div class="center sans" style="top:${S.y||470}px;opacity:${op};filter:blur(${blur}px)">
     <div class="${cls}" style="font-size:${S.role_size||22}px;letter-spacing:${ls+0.1}em;font-weight:600">${S.role||''}</div>
     <div class="${cls}" style="font-size:${S.name_size||58}px;letter-spacing:${ls}em;font-weight:700;margin-top:6px">${S.name}</div></div>`)},
 hero_name(f){ // 4-frame entry: scale 1.12->1, brightness 2.2->1, then hold (THALAPATHY VIJAY 76 f)
   const t=ease(f/4), sc=1.12-0.12*t, br=2.2-1.2*t;
   set(`<div class="center serif" style="top:330px;transform:scale(${sc});filter:brightness(${br}) drop-shadow(0 4px 10px rgba(0,0,0,.8))">
     <div class="gold" style="font-size:44px;letter-spacing:.12em;font-weight:700">${S.prefix||''}</div>
     <div class="gold" style="font-size:190px;line-height:1;font-weight:900;letter-spacing:.02em">${S.name}</div></div>`)},
 dotmatrix(f){ // SUPER STAR card: 0-34 dot ripple, 41-60 word1 lights L->R, 64-79 word2, 90 gold name slam 4x->1x in 8 f
   const g=document.getElementById('bg').getContext('2d');
   const words=[S.word1||'SUPER',S.word2||'STAR'];
   const off=document.createElement('canvas');off.width=1920;off.height=1080;const o=off.getContext('2d');
   o.fillStyle='#fff';o.font='bold 230px Bahnschrift, Arial';o.textAlign='center';
   o.fillText(words[0],960,430);o.fillText(words[1],960,780);
   const d=o.getImageData(0,0,1920,1080).data;const step=16;
   for(let y=8;y<1080;y+=step)for(let x=8;x<1920;x+=step){
     const on=d[(y*1920+x)*4]>128;let a=0.06+0.05*Math.sin((x+y)*0.02-f*0.5);
     if(f<34)a*=Math.min(1,f/10);
     if(on){const w=y<600?0:1;const start=w?64:41,len=w?16:20;const lit=(f-start)/len*1920>x;if(lit)a=1}
     const big=a>=1;g.fillStyle=big?'rgb(255,58,46)':`rgba(255,40,40,${a})`;if(big){g.shadowColor='rgba(255,40,30,.9)';g.shadowBlur=8}else g.shadowBlur=0;g.beginPath();g.arc(x,y,big?5:3,0,7);g.fill();}
   g.shadowBlur=0;
   let h='';
   if(f>=90){const t=ease((f-90)/8),sc=4-3*t;const full=f>=118;
     const txt=full?(f>=147&&S.name_native?S.name_native:S.name):S.name[0];
     h=`<div class="center ${f>=147&&S.name_native?'tamil':'serif'} gold" style="top:500px;font-size:${full?72:120}px;font-weight:900;letter-spacing:.18em;transform:scale(${full?1:sc})">${txt}</div>`;}
   set(h)},
 title_build(f){ // 0-45 title builds from particles/strokes (mask grows from centre, sparks converge), 45-90 ornament draw-on, then hold
   const io=t=>{t=Math.min(1,Math.max(0,t));return t<.5?4*t*t*t:1-Math.pow(-2*t+2,3)/2};
   const t1=io(f/45), t2=io((f-45)/45);
   const g=document.getElementById('bg').getContext('2d');
   if(f<50){for(let i=0;i<160;i++){const k=1-t1;const a=rnd(i)*6.283,rr=(200+rnd(i+2)*700)*k;
     g.fillStyle=`rgba(230,230,240,${0.8*k})`;g.fillRect(960+Math.cos(a)*rr,540+Math.sin(a)*rr*0.5,2,2);}}
   const clip=`inset(0 ${50-50*t1}% 0 ${50-50*t1}%)`;
   const dash=3200*(1-t2);
   set(`<svg width="1920" height="1080" style="position:absolute;inset:0"><g fill="none" stroke="#d9dde2" stroke-width="3" stroke-dasharray="3200" stroke-dashoffset="${dash}">
      <ellipse cx="960" cy="540" rx="430" ry="210"/><ellipse cx="960" cy="540" rx="455" ry="232" stroke-width="1.5"/></g></svg>
     <div class="center ${S.script==='latin'?'serif':'tamil'} ${S.color||'silver'}" style="top:${S.script==='latin'?400:420}px;font-size:${S.size||240}px;font-weight:900;clip-path:${clip};filter:blur(${(1-t1)*6}px) drop-shadow(0 6px 14px rgba(0,0,0,.9))">${S.title}</div>`)},
 lang_flip(f){ // each language held S.hold frames, flip = scaleX cos over 6 frames (edge-on mid-flip)
   const hold=S.hold||55, flip=6, per=hold+flip; const i=Math.min(S.titles.length-1,Math.floor(f/per)); const p=f-i*per;
   let sx=1, txt=S.titles[i];
   if(i<S.titles.length-1&&p>=hold){const q=(p-hold)/flip;sx=Math.abs(Math.cos(q*Math.PI));if(q>0.5)txt=S.titles[i+1];}
   const ent=i===0?ease(f/15):1; const x=(1-ent)*700;
   set(`<div style="position:absolute;left:${960-330+x}px;top:330px;width:660px;height:420px;border-radius:50%;
      background:radial-gradient(ellipse at 40% 35%,#c98a4a,#6b3a17 70%,#2a160a);box-shadow:inset 0 0 40px #000,0 10px 40px #000;transform:scaleX(${Math.max(0.03,sx)});opacity:${ent}">
      <div class="tamil" style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font-size:170px;font-weight:900;color:#f0b77a;text-shadow:0 3px 0 #3a1a08,0 -2px 0 #ffd9a8">${txt}</div></div>`)},
 flat(f){ // flat brand colour + bold condensed (Master). 2-frame scale settle.
   const t=ease(f/2);
   set(`<div class="center sans" style="top:${S.y||420}px;color:${S.fg||'#111'};transform:scale(${1.04-0.04*t})">
     <div style="font-size:${S.small_size||26}px;letter-spacing:.5em;font-weight:600">${S.small||''}</div>
     <div style="font-size:${S.size||120}px;font-weight:800;letter-spacing:${S.tracking||'.02em'};line-height:1">${S.text}</div></div>`)},
 beatflip(f){ // Kaavaalaa promo: flat illustrated credit, colourway flips EVERY BEAT (13-14 f at 132 BPM), 2-frame pop per flip
   const bf=S.beat_f||13.6, k=Math.floor(f/bf), p=f-k*bf, cw=(S.colors||[['#b8221c','#f5c242'],['#6e9a9b','#f5c242']])[k%2];
   const sc=p<2?1.06-0.03*p:1;
   const zig=`repeating-linear-gradient(45deg,${cw[1]} 0 14px,transparent 14px 28px)`;
   set(`<div style="position:absolute;inset:0;background:${cw[0]}"></div>
     <div style="position:absolute;left:0;right:0;top:0;height:70px;background:${zig};opacity:.85"></div>
     <div style="position:absolute;left:0;right:0;bottom:0;height:70px;background:${zig};opacity:.85"></div>
     <div class="center sans" style="top:390px;color:${cw[1]};transform:scale(${sc})">
       <div style="font-size:54px;font-weight:600">${S.role||''}</div>
       <div style="font-size:150px;font-weight:800;line-height:1;letter-spacing:-.01em">${S.name}</div></div>`)},
 lyric(f){ // lyric-video two-layer type (Monica/Hukum): giant condensed word (sits BEHIND the singer via matte) + small tracked sung word
   const t=Math.min(1,f/2), sc=1.15-0.15*t, bl=(1-t)*6, st=Math.min(1,f/3);
   const x=S.big_x===undefined?-40:S.big_x;
   set(`<div style="position:absolute;left:${x}px;top:${S.big_y||150}px;white-space:nowrap;font-family:Impact,'Bahnschrift Condensed',sans-serif;
        font-size:${S.big_size||560}px;line-height:.85;color:${S.big_color||'#f2b630'};letter-spacing:-.01em;transform:scale(${sc});transform-origin:left top;filter:blur(${bl}px);opacity:${S.big_opacity||1}">${S.big||''}</div>
     <div class="center serif" style="top:${S.small_y||760}px;font-size:${S.small_size||64}px;letter-spacing:.32em;color:${S.small_color||'#fff'};opacity:${st};text-shadow:0 2px 12px rgba(0,0,0,.7)">${S.small||''}</div>`)},
 billing(f){ // static: title, credits block, release line (no animation in any measured trailer)
   const lines=(S.block||[]).map(l=>`<div>${l}</div>`).join('');
   set(`<div class="center"><div class="${S.title_script==='latin'?'serif':'tamil'} ${S.color||'gold'}" style="margin-top:250px;font-size:150px;font-weight:900">${S.title}</div>
     <div class="sans" style="color:#bbb;font-size:15px;letter-spacing:.18em;line-height:1.7;margin-top:30px">${lines}</div>
     <div class="sans" style="color:${S.date_color||'#e0b050'};font-size:34px;letter-spacing:.35em;font-weight:700;margin-top:28px">${S.date||''}</div></div>`)}
};
window.renderFrame=f=>{bg(f);R[S.type](f);
  // strobe: [on, off, cycles] -> black 'off' frames in the first cycles (Naa Ready name card: 2-3 on / 2-3 off x8)
  if(S.strobe){const [on,off,cyc]=S.strobe,per=on+off,k=Math.floor(f/per);
    if(k<cyc&&(f%per)>=on){document.getElementById('c').innerHTML='';const g=document.getElementById('bg').getContext('2d');g.fillStyle='#000';g.fillRect(0,0,1920,1080);}}
};
</script></body></html>"""


def render(spec, outdir):
    from playwright.sync_api import sync_playwright
    os.makedirs(outdir, exist_ok=True)
    page_html = PAGE.replace("__SPEC__", json.dumps(spec, ensure_ascii=False))
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H})
        pg.set_content(page_html)
        pg.wait_for_timeout(300)  # fonts
        for f in range(spec["frames"]):
            pg.evaluate(f"renderFrame({f})")
            pg.screenshot(path=os.path.join(outdir, f"f_{f:05d}.png"), omit_background=bool(spec.get("transparent")))
        b.close()


if __name__ == "__main__":
    spec = json.load(open(sys.argv[1], encoding="utf-8"))
    render(spec, sys.argv[2])
    print("rendered", spec["frames"], "frames ->", sys.argv[2])

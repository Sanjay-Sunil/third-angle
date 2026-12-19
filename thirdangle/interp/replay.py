"""Build a self-contained HTML replay (docs/results/layers/index.html) from runs/layer_traces/*.json.

Play/scrub through the model's layers for any recorded item: what each layer would answer (logit lens),
how far the picture has changed the hidden state vs. a blank page, where the attention lands on the drawing,
and the layer where the final answer locks in.
"""
from __future__ import annotations

import base64
import json
from pathlib import Path

SRC = Path("runs/layer_traces")
OUT = Path("docs/results/layers/index.html")


def main():
    items = []
    for f in sorted(SRC.glob("*.json")):
        if f.name == "index.json":
            continue
        d = json.loads(f.read_text())
        if "layers" not in d:
            continue
        img = Path(d["image"])
        d["img64"] = "data:image/png;base64," + base64.b64encode(img.read_bytes()).decode()
        items.append(d)
    items.sort(key=lambda d: (d["family"], d["correct"], d["id"]))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(TEMPLATE.replace("__DATA__", json.dumps(items)))
    print(f"wrote {OUT} with {len(items)} items")


TEMPLATE = r"""<!doctype html><html lang="en"><meta charset="utf-8"><title>Third Angle: inside the model, layer by layer</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
:root{--ink:#16181d;--mut:#6b7280;--line:#e5e7eb;--bad:#d9480f;--good:#2b8a3e;--acc:#1c6dd0;--bg:#fff}
*{box-sizing:border-box}body{margin:0;font:15px/1.45 system-ui,Segoe UI,sans-serif;color:var(--ink);background:var(--bg)}
header{padding:18px 28px;border-bottom:1px solid var(--line)}h1{margin:0;font:600 22px/1.2 Georgia,serif}
header p{margin:4px 0 0;color:var(--mut);max-width:900px}
main{display:grid;grid-template-columns:260px 1fr;gap:0;min-height:80vh}
#list{border-right:1px solid var(--line);padding:12px;overflow:auto;max-height:calc(100vh - 90px)}
#list h3{margin:12px 6px 4px;font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:var(--mut)}
.it{display:block;width:100%;text-align:left;border:1px solid transparent;background:none;padding:6px 8px;border-radius:8px;cursor:pointer;font:inherit}
.it:hover{background:#f4f5f7}.it.on{border-color:var(--acc);background:#eef4fd}
.b{display:inline-block;font-size:11px;padding:1px 7px;border-radius:99px;margin-left:6px;color:#fff}
.b.w{background:var(--bad)}.b.r{background:var(--good)}
#stage{padding:18px 28px}
#banner{padding:12px 16px;border-radius:10px;background:#f4f5f7;margin-bottom:14px;font-size:16px}
#banner b{font-weight:650}
.row{display:grid;grid-template-columns:minmax(260px,1fr) minmax(280px,1fr);gap:22px;align-items:start}
.imgwrap{position:relative;border:1px solid var(--line);border-radius:10px;overflow:hidden;background:#fff}
.imgwrap img{display:block;width:100%}.imgwrap canvas{position:absolute;inset:0;width:100%;height:100%;mix-blend-mode:multiply;pointer-events:none}
.cap{font-size:12px;color:var(--mut);margin-top:4px}
#bars .bar{display:grid;grid-template-columns:70px 1fr 54px;gap:8px;align-items:center;margin:5px 0;font-family:ui-monospace,monospace;font-size:13px}
#bars .t{height:20px;background:#e8ebf0;border-radius:4px;position:relative}#bars .t i{position:absolute;inset:0 auto 0 0;border-radius:4px;background:#9aa3b2}
#bars .bar.pred .t i{background:var(--bad)}#bars .bar.gold .t i{background:var(--good)}
.leg span{font-size:12px;margin-right:12px}.dot{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:4px}
#ctl{display:flex;gap:12px;align-items:center;margin:16px 0 4px}
#ctl button{border:1px solid var(--line);background:#fff;border-radius:8px;padding:6px 14px;cursor:pointer;font:inherit}
#sl{flex:1}#chart{width:100%;height:210px;border:1px solid var(--line);border-radius:10px}
.q{color:var(--mut);font-size:13px;margin:0 0 10px}
</style>
<header><h1>Inside the model: where did it go wrong?</h1>
<p>Qwen3.5-4B (open weights, 4-bit) on Third Angle drawings. API models only show their final answer. With open weights we read every layer: what it would answer at that depth, how much the picture changed its internal state, and where it looked.</p></header>
<main><nav id="list"></nav><section id="stage">
<div id="banner"></div><p class="q" id="q"></p>
<div class="row"><div><div class="imgwrap"><img id="im"><canvas id="cv"></canvas></div>
<div class="cap" id="cap"></div></div>
<div><div class="leg"><span><i class="dot" style="background:var(--bad)"></i>model's answer token</span><span><i class="dot" style="background:var(--good)"></i>correct token</span></div>
<div id="bars"></div></div></div>
<div id="ctl"><button id="play">Play</button><input id="sl" type="range" min="0" value="0"><b id="ln"></b></div>
<canvas id="chart"></canvas>
<div class="cap">Lines: probability of the model's own answer token (red) and of the correct token (green) if generation stopped at that layer; blue: how different the layer's state is from the same question on a blank page (flat = picture ignored).</div>
</section></main>
<script>
const D=__DATA__;let cur=null,L=0,timer=null;
const $=id=>document.getElementById(id);
function list(){const by={};D.forEach((d,i)=>(by[d.family]=by[d.family]||[]).push([d,i]));let h='';
for(const f in by){h+=`<h3>${f}</h3>`;by[f].forEach(([d,i])=>{h+=`<button class="it" data-i="${i}">${d.id.split('-').slice(1).join('-')} <span class="b ${d.correct?'r':'w'}">${d.correct?'right':'wrong'}</span></button>`})}
$('list').innerHTML=h;document.querySelectorAll('.it').forEach(b=>b.onclick=()=>pick(+b.dataset.i))}
function pick(i){cur=D[i];document.querySelectorAll('.it').forEach(b=>b.classList.toggle('on',+b.dataset.i===i));
$('im').src=cur.img64;$('q').textContent=cur.question;$('sl').max=cur.n_layers;L=0;$('sl').value=0;stop();render()}
function attLayer(l){let best=null;for(const k in cur.attention){if(+k<=l&&(best===null||+k>best))best=+k}return best}
function render(){const r=cur.layers[L],s=cur.summary,n=cur.n_layers;$('ln').textContent=`layer ${L} / ${n}`;
let msg;const c=s.commit_layer;
if(c!==null&&L>=c)msg=`Layer ${L}: the answer <b>${esc(cur.pred_token)}</b> is locked in (it first took the top spot at layer ${c} and never changed). ${cur.correct?'That is correct.':'Correct would be <b>'+esc(cur.gold_token)+'</b>.'}`;
else msg=`Layer ${L}: if generation stopped here the model would say <b>${esc(r.top5[0][0])}</b>${r.top5[0][0]===cur.gold_token?' (the correct token)':''}.`;
if(L>=s.best_gold_layer&&!cur.correct&&s.best_gold_rank<=3)msg+=` The correct token reached rank ${s.best_gold_rank} at layer ${s.best_gold_layer}, then lost.`;
$('banner').innerHTML=msg;
let h='';const seen=new Set();r.top5.forEach(([t,p])=>{const cl=t===cur.pred_token?'pred':(t===cur.gold_token?'gold':'');h+=`<div class="bar ${cl}"><span>${esc(JSON.stringify(t))}</span><div class="t"><i style="width:${Math.max(1,p*100)}%"></i></div><span>${(p*100).toFixed(1)}%</span></div>`});
h+=`<div class="cap">correct token ${esc(JSON.stringify(cur.gold_token))}: rank ${r.gold_rank}, p=${(r.p_gold*100).toFixed(2)}%</div>`;$('bars').innerHTML=h;
const a=attLayer(L),cv=$('cv'),ctx=cv.getContext('2d');cv.width=cur.grid[1]*8;cv.height=cur.grid[0]*8;ctx.clearRect(0,0,cv.width,cv.height);
if(a!==null){const hm=cur.attention[a].heat;const all=hm.flat().sort((a,b)=>a-b);const mx=all[Math.floor(all.length*0.97)]||1;
hm.forEach((row,y)=>row.forEach((v,x)=>{const t=Math.min(1,v/mx);ctx.fillStyle=`rgba(255,${Math.round(255*(1-t))},${Math.round(255*(1-t))},${Math.min(1,t*1.1)})`;ctx.fillRect(x*8,y*8,8,8)}));
$('cap').textContent=`Where the model looks (attention at layer ${a}): ${(cur.attention[a].image_share*100).toFixed(0)}% of its attention is on the drawing.`}else $('cap').textContent='Attention maps appear from the first full-attention layer (layer 4).';
chart()}
function chart(){const c=$('chart'),dpr=devicePixelRatio||1,W=c.clientWidth,H=c.clientHeight;c.width=W*dpr;c.height=H*dpr;const x=c.getContext('2d');x.scale(dpr,dpr);x.clearRect(0,0,W,H);
const n=cur.n_layers,P=36,px=l=>P+(W-P-12)*l/n,py=v=>H-24-(H-40)*v;
x.strokeStyle='#eee';x.fillStyle='#888';x.font='11px system-ui';for(let l=0;l<=n;l+=4){x.beginPath();x.moveTo(px(l),8);x.lineTo(px(l),H-24);x.stroke();x.fillText(l,px(l)-4,H-8)}
const maxd=Math.max(1e-6,...cur.layers.map(r=>r.blank_divergence));
const line=(f,col)=>{x.strokeStyle=col;x.lineWidth=2;x.beginPath();cur.layers.forEach((r,l)=>{const X=px(l),Y=py(f(r));l?x.lineTo(X,Y):x.moveTo(X,Y)});x.stroke()};
line(r=>r.blank_divergence/maxd,'#1c6dd0');line(r=>r.p_gold,'#2b8a3e');line(r=>r.p_pred,'#d9480f');
const c0=cur.summary.commit_layer;if(c0!==null){x.setLineDash([4,3]);x.strokeStyle='#d9480f';x.beginPath();x.moveTo(px(c0),8);x.lineTo(px(c0),H-24);x.stroke();x.setLineDash([]);x.fillStyle='#d9480f';x.fillText('answer locks in',px(c0)+4,18)}
x.strokeStyle='#16181d';x.lineWidth=1.5;x.beginPath();x.moveTo(px(L),4);x.lineTo(px(L),H-24);x.stroke()}
function esc(s){return String(s).replace(/[&<>]/g,m=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[m]))}
function stop(){clearInterval(timer);timer=null;$('play').textContent='Play'}
$('play').onclick=()=>{if(timer)return stop();if(L>=cur.n_layers)L=0;$('play').textContent='Pause';timer=setInterval(()=>{if(L>=cur.n_layers)return stop();L++;$('sl').value=L;render()},350)};
$('sl').oninput=e=>{stop();L=+e.target.value;render()};addEventListener('resize',()=>cur&&chart());
list();if(D.length)pick(Math.max(0,D.findIndex(d=>!d.correct)));
</script></html>"""

if __name__ == "__main__":
    main()

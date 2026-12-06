"""Build a blind, local labelling page for the real LLM drafts.

    python scripts/build_labeler.py runs/drafts_0 runs/drafts_1 runs/drafts_2 --out runs/label --judge runs/drafts_judge.jsonl

Labels every draft vtcheck flags plus a seeded random sample of unflagged drafts, then the pairs (two
samples of one reference and setting) on which the vtcheck selector and the VLM-judge selector disagree
(needs scripts/judge_drafts.py first). Writes <out>/index.html plus copies of the screenshots under
neutral names (d001.png ...). Nothing on the page reveals model, setting, sample, flag status or any
score; order and A/B position are shuffled with a fixed seed. Answers persist in the browser and are
exported as labels.json. key.json unblinds afterwards: do not open it while labelling.
"""
from __future__ import annotations

import argparse
import json
import random
import shutil
from pathlib import Path

KINDS = [("missing", "An expected text is not visible at all"),
         ("clipped", "A text is cut off by its box"),
         ("covered", "A text is partly or fully under another element"),
         ("overlap", "Two texts are drawn over each other"),
         ("contrast", "A text is hard to read (colour too close to background)"),
         ("fallback", "Some text is in an odd, different typeface"),
         ("hoverflow", "The page is wider than the screen (content runs off the right)")]


_BR = None


def _render_desktop(seed: int, dest: Path):
    global _BR
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from PIL import Image
    from vtbench.generate import make_page
    from vtbench.render import Browser
    if _BR is None:
        _BR = Browser()
    pg = make_page(seed, viewport=1280)
    _BR.load(pg.html, 1280, scripts=())
    Image.fromarray(_BR.shot()).save(dest)


def _vt_cost(r) -> tuple:
    """Draft cost for the vtcheck selector: texts with any visible-text flag, then total score."""
    flagged = sum(max(u["s"].values()) > 0 for u in r["units"]) + int(r["vt"]["hoverflow"] > 0)
    return (flagged, round(sum(max(u["s"].values()) for u in r["units"]) + r["vt"]["hoverflow"], 6))


def _pick(ca, cb):
    return "tie" if ca == cb else ("A" if ca < cb else "B")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="+")
    ap.add_argument("--out", default="runs/label")
    ap.add_argument("--judge", default="runs/drafts_judge.jsonl")
    ap.add_argument("--unflagged", type=int, default=64, help="random unflagged drafts added to all flagged ones")
    ap.add_argument("--pairs", type=int, default=40, help="at most this many selector-disagreement pairs")
    a = ap.parse_args()
    out = Path(a.out)
    if (out / "img").exists():
        shutil.rmtree(out / "img")
    (out / "img").mkdir(parents=True)
    judge = {}
    for line in Path(a.judge).open(encoding="utf-8"):
        j = json.loads(line)
        if "error" not in j and j.get("parsed"):
            judge[j["id"]] = j["scores"].get("any", max(j["scores"].values()))
    drafts = {}
    for d in map(Path, a.dirs):
        for line in (d / "drafts_scored.jsonl").open(encoding="utf-8"):
            r = json.loads(line)
            if r.get("vt") and (d / "png" / f"{r['id']}.png").exists():
                r["_dir"] = d
                drafts[r["id"]] = r
    rng = random.Random(7)
    # Drafts to label: every draft vtcheck flags, plus a seeded random sample of the rest.
    flagged = sorted(i for i, r in drafts.items() if max(r["vt"].values()) > 0)
    rest = sorted(i for i in drafts if i not in set(flagged))
    sample = flagged + rng.sample(rest, min(a.unflagged, len(rest)))
    # Pairs: two samples of one reference and setting where the vtcheck selector and the judge selector
    # choose differently. Pairs where they agree cannot tell the two selectors apart.
    groups = {}
    for i in sorted(drafts):
        groups.setdefault(i.rsplit("_", 1)[0], []).append(i)
    dis = []
    for g, v in sorted(groups.items()):
        if len(v) != 2 or not all(x in judge for x in v):
            continue
        x, y = v
        pv = _pick(_vt_cost(drafts[x]), _vt_cost(drafts[y]))
        pj = _pick(judge[x], judge[y])
        if pv != pj:
            dis.append((x, y, pv, pj))
    rng.shuffle(dis)
    n_dis = len(dis)
    dis = dis[: a.pairs]
    need = set(sample) | {i for x, y, _, _ in dis for i in (x, y)}
    order = sorted(need)
    rng.shuffle(order)
    name_of, key, refs = {}, {}, {}
    for n, i in enumerate(order, 1):
        r = drafts[i]
        name = f"d{n:03d}"
        name_of[i] = name
        shutil.copy(r["_dir"] / "png" / f"{i}.png", out / "img" / f"{name}.png")
        ref = r["ref"] + ("_desk" if r["setting"] == "flash-mobile" else "")
        if ref not in refs:
            refs[ref] = f"r{len(refs) + 1:03d}"
            if r["setting"] == "flash-mobile":  # the desktop render is what the model saw
                _render_desktop(int(r["ref"][1:]), out / "img" / f"{refs[ref]}.png")
            else:
                shutil.copy(r["_dir"] / "png" / f"{r['ref']}_ref.png", out / "img" / f"{refs[ref]}.png")
        key[name] = {"id": i, "ref": refs[ref], "labelled": i in set(sample), "vt_flagged": i in set(flagged)}
    items = [{"name": name_of[i], "ref": key[name_of[i]]["ref"], "w": drafts[i]["viewport"]}
             for i in order if i in set(sample)]
    pairs, pair_key = [], []
    for x, y, pv, pj in dis:
        flip = rng.random() < 0.5  # position on screen is random; key records what A and B are
        a_, b_ = (y, x) if flip else (x, y)
        swap = {"A": "B", "B": "A", "tie": "tie"}
        pairs.append({"a": name_of[a_], "b": name_of[b_], "ref": key[name_of[a_]]["ref"]})
        pair_key.append({"a": name_of[a_], "b": name_of[b_], "vt_pick": swap[pv] if flip else pv, "judge_pick": swap[pj] if flip else pj})
    key["_pairs"] = pair_key
    key["_counts"] = {"drafts_total": len(drafts), "flagged": len(flagged), "unflagged_sampled": len(sample) - len(flagged),
                      "disagreement_pairs_total": n_dis, "pairs_shown": len(dis), "judge_scored": len(judge)}
    (out / "key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")  # unblinding key; do not open while labelling
    (out / "index.html").write_text(PAGE.replace("__ITEMS__", json.dumps(items)).replace("__PAIRS__", json.dumps(pairs))
                                    .replace("__KINDS__", json.dumps(KINDS)), encoding="utf-8")
    print(f"{len(items)} drafts to label ({len(flagged)} flagged), {len(pairs)} pairs -> {out / 'index.html'}")


PAGE = r"""<!doctype html><html><head><meta charset="utf-8"><title>Draft labelling</title>
<style>
body{font:14px system-ui,sans-serif;margin:0;background:#f4f4f4;color:#111}
header{position:sticky;top:0;background:#fff;border-bottom:1px solid #ccc;padding:8px 16px;display:flex;gap:16px;align-items:center;flex-wrap:wrap;z-index:2}
main{display:grid;grid-template-columns:1fr 1fr 290px;gap:12px;padding:12px}
main.pair{grid-template-columns:1fr 1fr 1fr 220px}
.pane{background:#fff;border:1px solid #ccc;overflow:auto;max-height:calc(100vh - 90px)}
.pane h3{margin:0;padding:6px 8px;background:#eee;font-size:13px;position:sticky;top:0}
.pane img{display:block;max-width:none}
form{background:#fff;border:1px solid #ccc;padding:12px;align-self:start}
label{display:block;margin:5px 0}
kbd{background:#eee;border:1px solid #bbb;border-radius:3px;padding:0 4px;font-size:12px}
button{padding:6px 12px}
.small{color:#555;font-size:12px}
.done{color:#070}
</style></head><body>
<header><b id="title"></b><span id="progress" class="small"></span>
<button onclick="go(-1)">&larr; prev</button><button onclick="go(1)">next &rarr;</button>
<button onclick="nextTodo()">next unlabelled</button>
<button onclick="exportJson()">Export labels.json</button>
<label class="small"><input type="checkbox" id="fit" checked onchange="render()"> fit width</label>
<span class="small">Keys: <kbd>1</kbd>&ndash;<kbd>7</kbd> defect, <kbd>Y</kbd>/<kbd>N</kbd> broken, <kbd>A</kbd>/<kbd>B</kbd>/<kbd>T</kbd> pair, <kbd>Enter</kbd> next, <kbd>&larr;</kbd> back</span></header>
<main id="main"></main>
<script>
const ITEMS=__ITEMS__, PAIRS=__PAIRS__, KINDS=__KINDS__;
const N=ITEMS.length+PAIRS.length, SK="vt-labels-v2", SP="vt-pos-v2";
let st={}; try{st=JSON.parse(localStorage.getItem(SK)||"{}")}catch(e){}
let pos=0; try{pos=Math.min(N-1,+(localStorage.getItem(SP)||0))}catch(e){}
const save=()=>{try{localStorage.setItem(SK,JSON.stringify(st));localStorage.setItem(SP,pos)}catch(e){}};
const keyAt=p=>p<ITEMS.length?ITEMS[p].name:PAIRS[p-ITEMS.length].a+"|"+PAIRS[p-ITEMS.length].b;
const complete=p=>{const a=st[keyAt(p)];return !!a&&(p<ITEMS.length?!!a.broken:!!a.better)};
function img(src){const f=document.getElementById("fit").checked;return `<img src="img/${src}.png" style="${f?'width:100%':''}">`}
function render(){
  const m=document.getElementById("main"); let done=0; for(let p=0;p<N;p++) if(complete(p)) done++;
  document.getElementById("progress").innerHTML=`${pos+1} / ${N} &middot; complete ${done}`+(done===N?' <b class="done">all done &mdash; export</b>':'');
  if(pos<ITEMS.length){
    const it=ITEMS[pos], a=st[it.name]||{};
    m.className="";
    document.getElementById("title").textContent=`Draft ${it.name} (${it.w}px)`;
    m.innerHTML=`<div class="pane"><h3>Reference ${it.ref}</h3>${img(it.ref)}</div>
      <div class="pane"><h3>Draft ${it.name}</h3>${img(it.name)}</div>
      <form onchange="rec()"><b>Which defects do you SEE in the draft?</b>
      <p class="small">Visible text problems only, not colours or layout that merely differ from the reference.</p>
      ${KINDS.map(([k,d],i)=>`<label><input type="checkbox" name="${k}" ${a[k]?"checked":""}> <kbd>${i+1}</kbd> <b>${k}</b><br><span class="small">${d}</span></label>`).join("")}
      <hr><b>Overall: is this draft visibly broken?</b>
      <label><input type="radio" name="broken" value="yes" ${a.broken==="yes"?"checked":""}> <kbd>Y</kbd> yes</label>
      <label><input type="radio" name="broken" value="no" ${a.broken==="no"?"checked":""}> <kbd>N</kbd> no</label>
      <label>Note<br><textarea name="note" rows="2" style="width:100%">${a.note||""}</textarea></label></form>`;
  } else {
    const P=PAIRS[pos-ITEMS.length], k=P.a+"|"+P.b, a=st[k]||{};
    m.className="pair";
    document.getElementById("title").textContent=`Pair ${pos-ITEMS.length+1} of ${PAIRS.length}`;
    m.innerHTML=`<div class="pane"><h3>Reference ${P.ref}</h3>${img(P.ref)}</div><div class="pane"><h3>A: ${P.a}</h3>${img(P.a)}</div><div class="pane"><h3>B: ${P.b}</h3>${img(P.b)}</div>
      <form onchange="rec()"><b>Which draft shows its text better (fewer visible text problems)?</b>
      ${[["A","A"],["B","B"],["tie","T"]].map(([v,kk])=>`<label><input type="radio" name="better" value="${v}" ${a.better===v?"checked":""}> <kbd>${kk}</kbd> ${v}</label>`).join("")}</form>`;
  }
}
function rec(){
  const f=document.querySelector("form"), o={};
  if(pos<ITEMS.length){ KINDS.forEach(([k])=>o[k]=f[k].checked); o.broken=(f.querySelector("[name=broken]:checked")||{}).value||null; o.note=f.note.value; st[ITEMS[pos].name]=o; }
  else { const P=PAIRS[pos-ITEMS.length]; o.a=P.a;o.b=P.b;o.better=(f.querySelector("[name=better]:checked")||{}).value||null; st[P.a+"|"+P.b]=o; }
  save(); const y=[...document.querySelectorAll(".pane")].map(e=>e.scrollTop); render(); document.querySelectorAll(".pane").forEach((e,i)=>e.scrollTop=y[i]||0);
}
function go(d){pos=Math.max(0,Math.min(N-1,pos+d));save();render();scrollTo(0,0)}
function nextTodo(){for(let i=1;i<=N;i++){const p=(pos+i)%N;if(!complete(p)){pos=p;save();render();return}}}
function exportJson(){const b=new Blob([JSON.stringify(st,null,1)],{type:"application/json"});const u=URL.createObjectURL(b);const l=document.createElement("a");l.href=u;l.download="labels.json";l.click()}
document.addEventListener("keydown",e=>{
  if(e.target.tagName==="TEXTAREA"){if(e.key==="Escape")e.target.blur();return}
  const f=document.querySelector("form"); if(!f) return; const k=e.key.toLowerCase();
  if(e.key==="ArrowRight"||e.key==="Enter"){e.preventDefault();go(1);return}
  if(e.key==="ArrowLeft"){go(-1);return}
  if(pos<ITEMS.length){
    if(k>="1"&&k<="7"){const c=f[KINDS[+k-1][0]];c.checked=!c.checked;rec();}
    else if(k==="y"||k==="n"){f.querySelector(`[name=broken][value=${k==="y"?"yes":"no"}]`).checked=true;rec();}
  } else {
    const v={a:"A",b:"B",t:"tie"}[k]; if(v){f.querySelector(`[name=better][value=${v}]`).checked=true;rec();}
  }
});
render();
</script></body></html>
"""

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Regenerate the /demo page from the app's engine.

Usage: python scripts/refresh-demo.py /absolute/path/to/rcckm-nextjs-preview

Runs the app's "CKD with albuminuria" demo patient (synthetic; the hero's patient):
his chart, the engine's action lines with their guideline citations, today's
PREVENT ASCVD risk and the plan for each combination of the two options, and the
EMR note. Writes demo/index.html. Nothing is typed by hand: the page builds its
wording from these structured fields.
"""
import contextlib, datetime, html, io, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASE, DATE = "ckd_albuminuria", "2026-11-01"
DOMAINS = ("lipid_lowering", "blood_pressure", "kidney_protection", "plaque_cac", "glycemia_metabolic", "aspirin_antiplatelet")
COMBOS = {"none": (), "bp": ("bp",), "statin": ("statin",), "both": ("bp", "statin")}
TEMPLATE = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>A 57-year-old in your clinic today · Risk Continuum</title>
<meta name="description" content="57, BP 142/86, LDL-C 126, A1c 6.0%: what do today's guidelines say? A synthetic patient, run through Risk Continuum.">
<meta property="og:title" content="57, BP 142/86, LDL-C 126, A1c 6.0%: what do today's guidelines say?">
<meta property="og:description" content="Tap a treatment and watch his 30-year risk bend. Synthetic patient; every number is Risk Continuum engine output.">
<link rel="canonical" href="https://riskcontinuum.health/demo/">
<meta property="og:type" content="website">
<meta property="og:url" content="https://riskcontinuum.health/demo/">
<meta property="og:image" content="https://riskcontinuum.health/demo/og.png">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Jost:wght@500;600&family=Instrument+Sans:wght@400;500;600&display=swap" rel="stylesheet">
<style>
:root{--bg:#F8F5F3;--surface:#fff;--ink:#1D1416;--body:#3C2D31;--muted:#6F6064;--faint:#9C8D90;--line:#ECE4E3;--line-2:#DDD0CF;--garnet:#861327;--garnet-soft:#F6E4E7;--good:#1E7148;--good-soft:#E4F1E8;
--display:"Jost",system-ui,sans-serif;--ui:"Instrument Sans",system-ui,-apple-system,sans-serif;--shadow:0 1px 1px rgba(45,12,20,.03),0 2px 6px rgba(45,12,20,.035),0 18px 40px -22px rgba(45,12,20,.16)}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:var(--ui);font-size:17px;line-height:1.55;color:var(--body);background:var(--bg);-webkit-text-size-adjust:100%}
.wrap{max-width:640px;margin:0 auto;padding:0 20px}
header{display:flex;align-items:center;justify-content:space-between;padding:14px 20px;max-width:640px;margin:0 auto}
.brand{display:flex;align-items:center;gap:8px;text-decoration:none;color:var(--ink);font:600 15px var(--display);letter-spacing:.14em}
.dots{display:flex;align-items:flex-end;gap:3px}.dots i{display:block;border-radius:50%;background:var(--garnet)}
.tag{font-size:12.5px;font-weight:600;color:var(--garnet);background:var(--garnet-soft);border-radius:99px;padding:4px 10px}
section{padding:22px 0 8px}
h1{font:600 clamp(30px,8.4vw,44px)/1.08 var(--display);color:var(--ink);letter-spacing:-.01em}
h2{font:600 24px/1.2 var(--display);color:var(--ink);margin-bottom:12px}
.lede{color:var(--muted);margin-top:8px;font-size:16px}
.card{background:var(--surface);border:1px solid var(--line);border-radius:20px;box-shadow:var(--shadow);padding:18px}
.chart{display:grid;grid-template-columns:auto 1fr;gap:6px 14px;font-size:16px}
.chart dt{color:var(--muted)}.chart dd{color:var(--ink);font-weight:500}
.steps{list-style:none;display:grid;gap:10px}
.step{background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:14px 16px}
.step .dom{font-size:13px;font-weight:600;color:var(--muted)}
.step .head{font-weight:600;color:var(--ink);font-size:17px;line-height:1.35;margin-top:2px}
.step .sup{font-size:15px;color:var(--body);margin-top:2px}
.step details{margin-top:6px}.step summary{cursor:pointer;color:var(--garnet);font-weight:600;font-size:14.5px;list-style:none;display:inline-block;padding:4px 0}
.step summary::-webkit-details-marker{display:none}
.why{font-size:14.5px;color:var(--body);border-left:3px solid var(--garnet-soft);padding:4px 0 4px 12px;margin-top:6px}
.why b{color:var(--ink)}.why p+p{margin-top:6px}
.step.quiet .head{color:var(--muted);font-weight:500}
.chips{display:flex;flex-wrap:wrap;gap:10px;margin-bottom:6px}
.chip{appearance:none;border:2px solid var(--line-2);background:var(--surface);color:var(--ink);border-radius:99px;padding:10px 16px;font:600 16px var(--ui);display:flex;align-items:center;gap:8px;cursor:pointer;min-height:48px}
.chip .box{width:22px;height:22px;border-radius:7px;border:2px solid var(--line-2);display:grid;place-items:center}
.chip[aria-pressed=true]{border-color:var(--good);background:var(--good-soft);color:var(--good)}
.chip[aria-pressed=true] .box{background:var(--good);border-color:var(--good)}
.chip .box svg{opacity:0}.chip[aria-pressed=true] .box svg{opacity:1}
.chip small{font-weight:500;color:var(--muted)}
.chip:focus-visible,summary:focus-visible,a:focus-visible{outline:3px solid var(--garnet);outline-offset:3px}
svg.curve{display:block;width:100%;height:auto;overflow:visible}
.count{text-align:center;margin-top:4px}
.count b{display:block;font:600 28px/1.15 var(--display);color:var(--good)}
.count span{color:var(--muted);font-size:15px}
.hint{font-size:14.5px;color:var(--muted);text-align:center;margin-top:8px}
.home{background:var(--surface);border:1px solid var(--line);border-radius:20px;padding:18px;font-size:17px;color:var(--ink)}
.home .big{font:600 19px/1.35 var(--display)}
.people{display:grid;grid-template-columns:repeat(20,1fr);gap:4px;margin:14px 0 6px}
.people i{aspect-ratio:1;border-radius:50%;background:var(--line-2)}
.people i.hit{background:var(--garnet)}.people i.saved{background:var(--good)}
pre.note{white-space:pre-wrap;font:13px/1.5 ui-monospace,Menlo,monospace;color:var(--body);background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:14px;margin-top:10px;max-height:340px;overflow:auto}
details.notebox summary{cursor:pointer;font-weight:600;color:var(--garnet);padding:8px 0}
.cta{background:var(--ink);color:#fff;border-radius:22px;padding:24px 20px;margin:26px 0 8px;text-align:center}
.cta h2{color:#fff}.cta p{color:#e9dfe1;font-size:15.5px}
.btn{display:inline-block;margin-top:14px;background:var(--garnet);color:#fff;text-decoration:none;font-weight:600;border-radius:99px;padding:14px 24px;min-height:48px}
.cta a.alt{display:block;margin-top:12px;color:#e9dfe1;font-size:15px}
.cta .own{margin-top:18px;padding-top:16px;border-top:1px solid rgba(255,255,255,.16);font-size:15px}.cta .own a{color:#fff;font-weight:600}
.trynow{margin:0 0 18px;text-align:center}.trynow .btn{margin-top:0}.trynow p{font-size:14.5px;color:var(--muted);margin-top:8px}
footer{font-size:13px;color:var(--faint);padding:16px 0 40px;text-align:center}footer a{color:var(--muted)}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}
</style>
</head>
<body>
<header>
 <a class="brand" href="https://riskcontinuum.health/" aria-label="Risk Continuum home"><span class="dots" aria-hidden="true"><i style="width:5px;height:5px"></i><i style="width:7px;height:7px"></i><i style="width:9px;height:9px"></i><i style="width:11px;height:11px"></i></span>RISK CONTINUUM</a>
 <span class="tag">Synthetic patient</span>
</header>
<main class="wrap">
<section data-analytics-section="demo_patient">
 <h1>A 57-year-old man in your clinic today.</h1>
 <p class="lede">What do today's guidelines say about him, and what would a plan change? Everything below is Risk Continuum's own output for this synthetic patient.</p>
 <div class="card" style="margin-top:16px"><dl class="chart">
  <dt>Blood pressure</dt><dd>__SBP__/__DBP__ on __MEDS__</dd>
  <dt>Cholesterol</dt><dd>LDL-C __LDL__, HDL-C __HDL__, TG __TG__ mg/dL</dd>
  <dt>Glucose</dt><dd>A1c __A1C__% &middot; BMI __BMI__</dd>
  <dt>Kidneys</dt><dd>eGFR __EGFR__ &middot; urine albumin __UACR__ mg/g</dd>
 </dl></div>
</section>
<section data-analytics-section="demo_plan" class="demo">
 <h2>What if&hellip;</h2>
 <p class="lede" style="margin:-4px 0 14px">His chance of a heart attack or stroke: __R30__% over 30 years (__R10__% over 10, Intermediate). Tap a treatment to see what it could change.</p>
 <div class="chips" role="group" aria-label="Choose treatments">
  <button class="chip" type="button" data-k="bp" aria-pressed="false"><span class="box"><svg width="14" height="14" viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg></span>__LBP__ <small>&minus;__FBP__ in 100</small></button>
  <button class="chip" type="button" data-k="statin" aria-pressed="false"><span class="box"><svg width="14" height="14" viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg></span>__LST__ <small>&minus;__FST__ in 100</small></button>
 </div>
 <div class="card" style="padding:14px 10px 12px">
  <svg class="curve" id="curve" viewBox="0 0 360 230" role="img" aria-label="30-year chance of a heart attack or stroke, today's path and with the plan"></svg>
  <div class="count" aria-live="polite"><b id="count">Tap a treatment</b><span id="countsub">to see how many of 100 men like him it could spare over 30 years</span></div>
 </div>
 <p class="hint">PREVENT 30-year estimates, modeled, if treatment is kept up.</p>
 <div style="height:18px"></div>
 <div class="trynow">
  <a class="btn" href="https://app.riskcontinuum.health/try?case=__CASE__">Try this fictional case in the app</a>
  <p>No account needed. It runs on your device.</p>
 </div>
</section>
<section data-analytics-section="demo_steps">
 <h2>Risk Continuum's starting point</h2>
 <p class="lede" style="margin:-4px 0 12px">The guideline-based plan for him, one line per area. Tap "Why?" for the guideline behind each line.</p>
 <ol class="steps" id="steps"></ol>
</section>
<section data-analytics-section="demo_home">
 <h2>What he takes home</h2>
 <div class="home"><p class="big" id="home1"></p><div class="people" id="people" aria-hidden="true"></div><p style="font-size:15px;color:var(--muted)" id="home2"></p></div>
</section>
<section data-analytics-section="demo_note">
 <h2>The note it writes</h2>
 <details class="notebox"><summary>Show the EMR note</summary><pre class="note" id="note"></pre></details>
</section>
<section class="cta" data-analytics-section="demo_cta">
 <h2>See him in the full app.</h2>
 <p>No account needed for this fictional case. It runs on your device.</p>
 <a class="btn" href="https://app.riskcontinuum.health/try?case=__CASE__">Try this fictional case in the app</a>
 <a class="alt" href="https://app.riskcontinuum.health/try?case=featured_silent_progression">See another patient</a>
 <p class="own">Ready for your own patient? <a href="https://app.riskcontinuum.health/sign-up">Create a free account</a>. Sign in with an emailed code; chart text is read on your device and never sent to our servers.</p>
</section>
<footer>Synthetic patient: every number above is Risk Continuum engine output for this fictional man, generated __DATE__ from Risk Continuum app commit __APP__ (scenario date __SCENARIO__). Decision support for clinicians; it does not replace clinical judgment. <a href="/methods.html">Methods &amp; evidence</a></footer>
</main>
<script src="/rcckm-analytics.js" defer></script>
<script type="application/json" id="demo-data">__DATA__</script>
<script>
(function(){
var D=JSON.parse(document.getElementById('demo-data').textContent), S=D.states;
var esc=function(t){var e=document.createElement('span');e.textContent=t==null?'':String(t);return e.innerHTML;};
var ol=document.getElementById('steps');
D.actions.forEach(function(a){
 var quiet=/^Not indicated|^Stable|^Continue routine/.test(a.headline);
 var li=document.createElement('li'); li.className='step'+(quiet?' quiet':'');
 var why=a.recs.map(function(r){return '<p><b>'+esc(r.short)+' '+esc(r.label)+'</b> ('+esc(r.grade)+'): '+esc(r.summary)+'</p>';}).join('');
 if(a.because.length) why='<p>Because: '+a.because.map(esc).join('; ')+'.</p>'+why;
 li.innerHTML='<div class="dom">'+esc(a.label)+'</div><div class="head">'+esc(a.headline)+'</div>'+(a.supporting?'<div class="sup">'+esc(a.supporting)+'</div>':'')+(why?'<details><summary>Why?</summary><div class="why">'+why+'</div></details>':'');
 ol.appendChild(li);
});
document.getElementById('note').textContent=D.note;
// curve: age 57 today, 10-year and 30-year PREVENT points, smooth
var x0=40,x1=290,y0=196,yTop=24,maxR=30;
var X=function(y){return x0+(x1-x0)*y/30;}, Y=function(r){return y0-(y0-yTop)*r/maxR;};
function path(st){
 // Smooth monotone curve through the engine's three points: today (0), 10 years, 30 years.
 var xs=[0,10,30], ys=[0,st.r10,st.r30], n=3, d=[], m=[];
 for(var i=0;i<n-1;i++) d.push((ys[i+1]-ys[i])/(xs[i+1]-xs[i]));
 m[0]=d[0]*0.35; m[n-1]=d[n-2];
 for(i=1;i<n-1;i++) m[i]=(d[i-1]*d[i]<=0)?0:2/(1/d[i-1]+1/d[i]);
 var out='M'+X(0)+' '+Y(0);
 for(i=0;i<n-1;i++){var h=xs[i+1]-xs[i];
  out+=' C'+X(xs[i]+h/3)+' '+Y(ys[i]+m[i]*h/3)+' '+X(xs[i+1]-h/3)+' '+Y(ys[i+1]-m[i+1]*h/3)+' '+X(xs[i+1])+' '+Y(ys[i+1]);}
 return out;}
var svg=document.getElementById('curve');
function draw(key){
 var now=S.none, pl=S[key], on=key!=='none';
 var gap=on?(path(now)+' L'+X(30)+' '+Y(pl.r30)+' '+path(pl).replace(/^M[^C]*/,'').split(' ').reverse().join(' ')):'';
 var t='<line x1="'+x0+'" y1="'+y0+'" x2="'+x1+'" y2="'+y0+'" stroke="#DDD0CF" stroke-width="1.5"/>'+
  '<text x="'+x0+'" y="'+(y0+20)+'" font-size="12.5" fill="#6F6064" font-weight="600">Age 57, today</text>'+
  '<text x="'+x1+'" y="'+(y0+20)+'" font-size="12.5" fill="#6F6064" font-weight="600" text-anchor="end">Age 87</text>'+
  '<text x="'+x0+'" y="14" font-size="12.5" fill="#6F6064" font-weight="600">Chance of a heart attack or stroke</text>'+
  '<path d="'+path(now)+'" fill="none" stroke="#861327" stroke-width="3.5" stroke-linecap="round"/>'+
  '<circle cx="'+X(30)+'" cy="'+Y(now.r30)+'" r="5" fill="#861327"/>'+
  '<text x="'+(X(30)+8)+'" y="'+(Y(now.r30)+6)+'" font-size="22" font-weight="600" fill="#861327" font-family="Jost,sans-serif">'+Math.round(now.r30)+'%</text>'+
  '<text x="'+(X(30)+8)+'" y="'+(Y(now.r30)+22)+'" font-size="11.5" fill="#861327" font-weight="600">today’s path</text>';
 if(on){ t+='<path d="'+path(pl)+'" fill="none" stroke="#1E7148" stroke-width="4.5" stroke-linecap="round"/>'+
  '<circle cx="'+X(30)+'" cy="'+Y(pl.r30)+'" r="5" fill="#1E7148"/>'+
  '<text x="'+(X(30)+8)+'" y="'+(Math.max(Y(pl.r30),Y(now.r30)+44)+6)+'" font-size="22" font-weight="600" fill="#1E7148" font-family="Jost,sans-serif">'+Math.round(pl.r30)+'%</text>'+
  '<text x="'+(X(30)+8)+'" y="'+(Math.max(Y(pl.r30),Y(now.r30)+44)+22)+'" font-size="11.5" fill="#1E7148" font-weight="600">with the plan</text>'; }
 svg.innerHTML=t;
 var c=document.getElementById('count'), cs=document.getElementById('countsub');
 if(on){c.textContent='About '+pl.fewer+' fewer in 100'; cs.textContent='men like him over 30 years ('+pl.lo+' to '+pl.hi+')';}
 else {c.textContent='Tap a treatment'; cs.textContent='to see how many of 100 men like him it could spare over 30 years';}
 var h1=document.getElementById('home1'), h2=document.getElementById('home2'), ppl=document.getElementById('people');
 var saved=on?pl.fewer:0, hit=now.now100;
 h1.textContent=on?('Out of 100 men like you, about '+now.now100+' have a heart attack or stroke in the next 30 years. With your plan, about '+pl.plan100+'.'):('Out of 100 men like you, about '+now.now100+' have a heart attack or stroke in the next 30 years.');
 h2.textContent=on?('Green: the '+saved+' your plan could spare.'):'Choose a treatment above to see what your plan could change.';
 var dots=''; for(var i=0;i<100;i++){dots+='<i class="'+(i<hit-saved?'hit':(i<hit?'saved':''))+'"></i>';} ppl.innerHTML=dots;
}
var sel={bp:false,statin:false};
document.querySelectorAll('.chip').forEach(function(b){b.addEventListener('click',function(){var k=b.dataset.k; sel[k]=!sel[k]; b.setAttribute('aria-pressed',sel[k]); draw(sel.bp&&sel.statin?'both':sel.bp?'bp':sel.statin?'statin':'none');});});
draw('none');
try { document.dispatchEvent(new CustomEvent('rcckm:demo-ready')); window.__rcckmDemoReady = Math.round(performance.now()); } catch (e) {}
})();
</script>
</body>
</html>'''


def engine_data(app: Path) -> dict:
    sys.path.insert(0, str(app))
    from api import worksheet_api as wa
    from api.headless_worksheet import WorksheetSession
    from api.simulate import simulate
    from ui.demo_case_gallery import DEMO_PATIENTS
    with contextlib.redirect_stdout(io.StringIO()):
        s = WorksheetSession(); s.state["input_assessment_date"] = DATE
        wa.load_demo(s, CASE); a = wa.assess(s); base = simulate(s, {})
    levers = {l["id"]: l for l in base["levers"]}
    missing = [k for k in ("bp", "statin") if k not in levers]
    if missing:
        raise SystemExit(f"Engine no longer offers {missing} for {CASE}; pick the demo again.")
    states = {}
    for key, combo in COMBOS.items():
        patch = {}
        for lid in combo:
            patch.update(levers[lid]["patch"])
        with contextlib.redirect_stdout(io.StringIO()):
            sim = simulate(s, patch) if combo else base
        plan = sim["plan"] if combo else sim["now"]
        ppl = (sim.get("people_per_100") or {}).get("ascvd_30y") or {}
        rng = (sim.get("people_per_100_range") or {}).get("ascvd_30y") or {}
        states[key] = {"r10": plan["ascvd_10y"], "r30": plan["ascvd_30y"], "cat10": plan.get("category"),
                       "now100": ppl.get("now"), "plan100": ppl.get("plan"), "fewer": ppl.get("fewer", 0),
                       "lo": (rng.get("worst") or {}).get("fewer"), "hi": (rng.get("best") or {}).get("fewer")}
    # Today's whole-person count comes from a plan run (people_per_100 is filled only when a plan is applied).
    states["none"].update(now100=states["both"]["now100"], plan100=states["both"]["now100"], fewer=0)
    by = {x["domain_id"]: x for x in a["actions"]}
    actions = []
    for d in DOMAINS:
        x = by.get(d)
        if not x:
            continue
        why = x.get("why") or {}
        actions.append({"domain": d, "label": x["label"], "headline": x["headline"], "supporting": x.get("supporting") or "",
                        "because": [b["text"] for b in why.get("because") or []],
                        "recs": [{k: r.get(k) for k in ("short", "label", "grade", "summary")} for r in (why.get("recommendations") or [])[:2]]})
    p = DEMO_PATIENTS[CASE]
    get = (lambda k: p.get(k)) if isinstance(p, dict) else (lambda k: getattr(p, k, None))
    chart = {k: get(k) for k in ("age", "sex", "bmi", "sbp", "dbp", "medications_raw", "ldl_c", "hdl_c", "tc", "triglycerides", "a1c", "egfr", "uacr")}
    return {"case": CASE, "assessment_date": DATE, "chart": chart, "actions": actions, "states": states,
            "levers": {k: levers[k]["title"] for k in ("bp", "statin")}, "note": a["emr_note"]}


def render(d: dict, app_commit: str = "unknown") -> str:
    c = d["chart"]
    meds = "; ".join(m.strip().split(" daily")[0] for m in c["medications_raw"].split(";"))
    rep = {"__SBP__": c["sbp"], "__DBP__": c["dbp"], "__MEDS__": html.escape(meds), "__LDL__": c["ldl_c"], "__HDL__": c["hdl_c"],
           "__TG__": c["triglycerides"], "__A1C__": c["a1c"], "__BMI__": f"{c['bmi']:g}", "__EGFR__": c["egfr"], "__UACR__": c["uacr"],
           "__R10__": f"{d['states']['none']['r10']:.1f}", "__R30__": f"{d['states']['none']['r30']:.1f}",
           "__LBP__": html.escape(d["levers"]["bp"]), "__LST__": html.escape(d["levers"]["statin"]),
           "__FBP__": d["states"]["bp"]["fewer"], "__FST__": d["states"]["statin"]["fewer"],
           "__CASE__": CASE, "__APP__": html.escape(app_commit), "__SCENARIO__": DATE, "__DATE__": datetime.date.today().strftime("%B %-d, %Y"),
           "__DATA__": json.dumps(d, ensure_ascii=False).replace("</", "<\\/")}
    out = TEMPLATE
    for k, v in rep.items():
        out = out.replace(k, str(v))
    return out


def main() -> None:
    app = Path(sys.argv[1]).resolve()
    (ROOT / "demo").mkdir(exist_ok=True)
    # Provenance: the exact app commit the numbers came from, so the page can be traced and re-checked.
    import subprocess
    commit = subprocess.run(["git", "-C", str(app), "rev-parse", "--short=12", "HEAD"], capture_output=True, text=True).stdout.strip() or "unknown"
    dirty = subprocess.run(["git", "-C", str(app), "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True).stdout.strip()
    if dirty:
        raise SystemExit("The app checkout has uncommitted changes; refresh the demo from a committed, tested app revision.")
    (ROOT / "demo" / "index.html").write_text(render(engine_data(app), commit))
    print("Wrote demo/index.html")


if __name__ == "__main__":
    main()

/* Behaviour for the homepage, how-it-works, health-systems and partners. Each block runs only where its section exists. */
(function () {
  var reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var NS = "http://www.w3.org/2000/svg";
  var PERSON = '<circle cx="12" cy="5" r="4.2"/><path d="M7 11h10a3 3 0 0 1 3 3v8h-3v12h-4v-9h-2v9H7V22H4v-8a3 3 0 0 1 3-3z"/>';
  function onView(el, cb, threshold) {
    new IntersectionObserver(function (es) { es.forEach(function (e) { cb(e.isIntersecting); }); }, { threshold: threshold || 0.3 }).observe(el);
  }
  function tween(from, to, ms, step, done) {
    if (reduced || !ms) { step(to); if (done) done(); return; }
    var t0 = performance.now();
    function f(t) {
      var k = Math.min(1, (t - t0) / ms), e = 1 - Math.pow(1 - k, 3);
      step(from + (to - from) * e);
      if (k < 1) requestAnimationFrame(f); else if (done) done();
    }
    requestAnimationFrame(f);
  }

  // Show the nav logo only after the hero logo scrolls out of view
  var navEl = document.querySelector(".nav"), heroLockup = document.querySelector(".hero-lockup");
  if (heroLockup) {
    // Measure the sticky nav so the two logos never show at once, whatever its height on this device.
    var navH = Math.ceil(navEl.getBoundingClientRect().bottom) || 80;
    new IntersectionObserver(function (es) { navEl.classList.toggle("show-logo", !es[0].isIntersecting); }, { rootMargin: "-" + navH + "px 0px 0px 0px" }).observe(heroLockup.querySelector(".hero-mark") || heroLockup);
  }

  var navMenu = document.querySelector(".nav-menu"), navSummary = navMenu.querySelector("summary");
  navMenu.querySelectorAll("a").forEach(function (link) {
    link.addEventListener("click", function () { navMenu.open = false; });
  });
  document.addEventListener("click", function (event) {
    if (!navMenu.contains(event.target)) navMenu.open = false;
  });
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && navMenu.open) { navMenu.open = false; navSummary.focus(); }
  });

  // Reveal on scroll
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); } });
  }, { threshold: 0.12 });
  document.querySelectorAll(".reveal").forEach(function (el) { io.observe(el); });

  /* 2. Trajectory: the engine's dated results for this demo patient (Feb 2024, Jun 2025, Sep 2026). */
  (function () {
    if (!document.getElementById("sparks")) return;
  var XS = [0, 483 / 946, 1];
  var TRENDS = [
    { label: "LDL-C", unit: "mg/dL", pts: [91, 105, 122], delta: "+31 mg/dL over 31 months", badge: "Worsening" },
    { label: "Triglycerides", unit: "mg/dL", pts: [107, 135, 168], delta: "+61 mg/dL over 31 months", badge: "Worsening" },
    { label: "Systolic BP", unit: "mmHg", pts: [112, 120, 128], delta: "+16 mmHg over 31 months", badge: "Worsening" },
    { label: "Weight", unit: "lb", pts: [152, 169, 184], delta: "+32 lb over 31 months", badge: "Rising", neutral: true },
    { label: "eGFR", unit: "mL/min/1.73m\u00b2", pts: [104, 96, 88], delta: "\u221216 over 31 months", badge: "Worsening" },
    { label: "UACR", unit: "mg/g", pts: [4, 8, 12], delta: "+8 mg/g over 31 months", badge: "Worsening" }
  ];
  var sparks = document.getElementById("sparks"), sparkEls = [];
  TRENDS.forEach(function (t, idx) {
    var d = document.createElement("div");
    d.className = "spark reveal" + (t.neutral ? " up-good" : "");
    var lo = Math.min.apply(null, t.pts), hi = Math.max.apply(null, t.pts), pad = (hi - lo) * 0.18 || 1;
    var pts = t.pts.map(function (v, i) { return [6 + XS[i] * 188, 50 - ((v - lo + pad) / (hi - lo + 2 * pad)) * 44]; });
    var dPath = "M" + pts.map(function (p) { return p[0].toFixed(1) + "," + p[1].toFixed(1); }).join(" L");
    var col = t.neutral ? "#9C8D90" : "#861327", gid = "sg" + idx;
    d.innerHTML = '<div class="spark-top"><span>' + t.label + '</span><i class="badge' + (t.neutral ? " neutral" : "") + '">' + t.badge + '</i></div>' +
      '<div class="spark-val"><span class="num">' + t.pts[0] + '</span><small>' + t.unit + '</small></div>' +
      '<svg viewBox="0 0 200 56" preserveAspectRatio="none" aria-hidden="true"><defs><linearGradient id="' + gid + '" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="' + col + '" stop-opacity=".28"/><stop offset="1" stop-color="' + col + '" stop-opacity="0"/></linearGradient></defs>' +
      '<path class="ar" fill="url(#' + gid + ')" d="' + dPath + ' L194,56 L6,56 Z" opacity="0"/>' +
      '<path class="ln" d="' + dPath + '"/></svg>' +
      '<div class="delta">' + t.delta + '</div>';
    sparks.appendChild(d);
    io.observe(d);
    sparkEls.push({ el: d, t: t });
  });
  function drawSpark(s, delay) {
    var ln = s.el.querySelector("path.ln"), ar = s.el.querySelector("path.ar"), num = s.el.querySelector(".num");
    var L = ln.getTotalLength();
    ln.style.strokeDasharray = L; ln.style.strokeDashoffset = reduced ? 0 : L;
    if (reduced) { ar.setAttribute("opacity", 1); num.textContent = s.t.pts[2]; return; }
    setTimeout(function () {
      ln.style.transition = "stroke-dashoffset 1.6s cubic-bezier(.4,0,.2,1)"; ln.style.strokeDashoffset = 0;
      setTimeout(function () { ar.style.transition = "opacity .8s"; ar.setAttribute("opacity", 1); }, 900);
      tween(s.t.pts[0], s.t.pts[2], 1600, function (v) { num.textContent = Math.round(v); });
    }, delay);
  }
  var a1c = document.getElementById("a1c-chart");
  function buildA1c() {
    var W = Math.max(300, Math.round(a1c.getBoundingClientRect().width) || 520), H = W < 420 ? 230 : 250, L = 46, R = 12, T = 30, B = 40, lo = 5.0, hi = 6.7;
    a1c.setAttribute("viewBox", "0 0 " + W + " " + H);
    function x(f) { return L + f * (W - L - R); }
    function y(v) { return H - B - ((v - lo) / (hi - lo)) * (H - T - B); }
    var vals = [5.2, 5.7, 6.1], dates = ["Feb 2024", "Jun 2025", "Sep 2026"], h = "";
    [[5.7, "Prediabetes 5.7%"], [6.5, "Diabetes 6.5%"]].forEach(function (r) {
      h += '<line x1="' + L + '" x2="' + (W - R) + '" y1="' + y(r[0]) + '" y2="' + y(r[0]) + '" stroke="#861327" stroke-opacity=".45" stroke-dasharray="4 5"/>';
      h += '<text x="' + (W - R) + '" y="' + (y(r[0]) - 7) + '" font-size="13" text-anchor="end" fill="#861327" fill-opacity=".85">' + r[1] + '</text>';
    });
    [5.2, 5.8, 6.4].forEach(function (v) { h += '<text x="' + (L - 10) + '" y="' + (y(v) + 4) + '" font-size="13" text-anchor="end" fill="#6F6064">' + v.toFixed(1) + '%</text>'; });
    var p = vals.map(function (v, i) { return [x(XS[i]), y(v)]; });
    var d = "M" + p.map(function (q) { return q[0].toFixed(1) + "," + q[1].toFixed(1); }).join(" L");
    h += '<defs><linearGradient id="a1cg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#861327" stop-opacity=".3"/><stop offset="1" stop-color="#861327" stop-opacity="0"/></linearGradient></defs>';
    h += '<path class="ar" d="' + d + ' L' + p[2][0] + ',' + (H - B) + ' L' + p[0][0] + ',' + (H - B) + ' Z" fill="url(#a1cg)" opacity="0"/>';
    h += '<path class="ln" d="' + d + '" fill="none" stroke="#861327" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>';
    p.forEach(function (q, i) {
      var anchor = i === 0 ? "start" : i === 2 ? "end" : "middle";
      h += '<g class="pt" opacity="0"><circle cx="' + q[0] + '" cy="' + q[1] + '" r="' + (i === 2 ? 6 : 4.5) + '" fill="#861327"/>' +
        '<text x="' + q[0] + '" y="' + (q[1] - 14) + '" font-size="16" font-weight="700" text-anchor="' + anchor + '" fill="#1D1416">' + vals[i].toFixed(1) + '%</text>' +
        '<text x="' + q[0] + '" y="' + (H - 12) + '" font-size="13" text-anchor="' + anchor + '" fill="#6F6064">' + dates[i] + '</text></g>';
    });
    a1c.innerHTML = h;
  }
  buildA1c();
  function drawA1c() {
    var ln = a1c.querySelector("path.ln"), ar = a1c.querySelector("path.ar"), pts = a1c.querySelectorAll("g.pt");
    var L = ln.getTotalLength();
    ln.style.strokeDasharray = L; ln.style.strokeDashoffset = reduced ? 0 : L;
    if (reduced) { ar.setAttribute("opacity", 1); pts.forEach(function (g) { g.setAttribute("opacity", 1); }); return; }
    requestAnimationFrame(function () { requestAnimationFrame(function () {
      ln.style.transition = "stroke-dashoffset 2s cubic-bezier(.4,0,.2,1)"; ln.style.strokeDashoffset = 0;
      pts.forEach(function (g, i) { setTimeout(function () { g.style.transition = "opacity .4s"; g.setAttribute("opacity", 1); }, XS[i] * 1900); });
      setTimeout(function () { ar.style.transition = "opacity 1s"; ar.setAttribute("opacity", 1); }, 1200);
    }); });
  }
  var trajDone = false;
  onView(sparks, function (v) {
    if (v && !trajDone) { trajDone = true; drawA1c(); sparkEls.forEach(function (s, i) { drawSpark(s, 300 + i * 160); }); }
  }, 0.2);
  var lastW = window.innerWidth, rsz = null;
  window.addEventListener("resize", function () {
    clearTimeout(rsz);
    rsz = setTimeout(function () {
      if (Math.abs(window.innerWidth - lastW) < 40) return;
      lastW = window.innerWidth;
      buildA1c(); if (trajDone) { var ln = a1c.querySelector("path.ln"), ar = a1c.querySelector("path.ar"); ln.style.strokeDasharray = "none"; ar.setAttribute("opacity", 1); a1c.querySelectorAll("g.pt").forEach(function (g) { g.setAttribute("opacity", 1); }); }
    }, 200);
  });
  })();

  /* 2b. Risk Signal Score tower: engine contributors; each block falls in from the top and lands on the stack. */
  (function () {
    if (!document.getElementById("tower")) return;
  var RSS = [{"name": "52F · Level 3B", "score": 12, "label": "Low", "items": [{"label": "A1c 6.1%", "sub": "", "tag": "A1c 6.1%", "pts": 2, "color": "#7C3AED"}, {"label": "Reproductive history", "sub": "", "tag": "Reproductive history", "pts": 2, "color": "#C2410C"}, {"label": "Triglycerides 168 mg/dL", "sub": "", "tag": "TG 168 mg/dL", "pts": 4, "color": "#2F5F8F"}, {"label": "ApoB 92 mg/dL", "sub": "", "tag": "ApoB 92 mg/dL", "pts": 4, "color": "#D97706"}]}, {"name": "67M · Level 5", "score": 55, "label": "High", "items": [{"label": "A1c 5.9%", "sub": "", "tag": "A1c 5.9%", "pts": 2, "color": "#7C3AED"}, {"label": "Triglycerides 190 mg/dL", "sub": "", "tag": "TG 190 mg/dL", "pts": 4, "color": "#2F5F8F"}, {"label": "Blood pressure, 126/74 mmHg; treated", "sub": "", "tag": "126/74 mmHg; treated", "pts": 3, "color": "#2563EB"}, {"label": "Lp(a) 210.0 nmol/L", "sub": "", "tag": "Lp(a) 210.0 nmol/L", "pts": 8, "color": "#4F46E5"}, {"label": "ApoB 102 mg/dL", "sub": "", "tag": "ApoB 102 mg/dL", "pts": 8, "color": "#D97706"}, {"label": "Coronary calcium 420", "sub": "", "tag": "CAC 420", "pts": 30, "color": "#7A1530"}]}];
  var CANVAS = 100, FALL_MS = 380, LABEL_MIN_PX = 24;
  var towerEl = document.getElementById("tower"), contribEl = document.getElementById("contribs");
  var rssNum = document.getElementById("rss-num"), rssPill = document.getElementById("rss-pill"), rssChips = document.getElementById("rss-chips");
  var rssTimers = [], rssCur = 0, rssScore = 0;
  RSS.forEach(function (r, i) {
    var c = document.createElement("button");
    c.type = "button"; c.className = "pchip"; c.setAttribute("role", "tab"); c.textContent = r.name + " \u00b7 RSS " + r.score;
    c.addEventListener("click", function () { stopRssAuto(); playRss(i); });
    rssChips.appendChild(c);
  });
  function playRss(i) {
    rssTimers.forEach(clearTimeout); rssTimers = []; rssCur = i;
    rssChips.querySelectorAll(".pchip").forEach(function (c, k) { c.classList.toggle("is-on", k === i); c.setAttribute("aria-selected", k === i ? "true" : "false"); });
    var r = RSS[i], H = towerEl.clientHeight || 440, ppp = H / Math.max(CANVAS, r.score);
    var bottomUp = r.items.slice().reverse(), acc = 0;
    towerEl.innerHTML = ""; contribEl.innerHTML = "";
    towerEl.setAttribute("aria-label", "Risk Signal Score " + r.score + ", " + r.items.length + " contributors");
    rssPill.className = "rss-pill " + r.label; rssPill.textContent = r.label;
    r.items.forEach(function (it) {
      var row = document.createElement("div"); row.className = "contrib" + (reduced ? "" : " pending");
      row.innerHTML = '<span class="sw" style="background:' + it.color + '"></span><span class="c-main"><span class="c-label">' + it.label + '</span>' + (it.sub ? '<span class="c-sub">' + it.sub + '</span>' : "") + '</span><span class="c-pts">+' + it.pts + '</span>';
      contribEl.appendChild(row); it._row = row;
    });
    var segs = bottomUp.map(function (it) {
      var bottom = acc * ppp, h = Math.max(4, it.pts * ppp); acc += it.pts;
      var seg = document.createElement("div"); seg.className = "tblock";
      seg.style.cssText = "bottom:" + bottom + "px;height:" + h + "px;background:" + it.color + ";transform:translateY(" + (reduced ? 0 : -(H - bottom + 10)) + "px)";
      if (h >= LABEL_MIN_PX) seg.textContent = it.tag;
      towerEl.appendChild(seg); return seg;
    });
    if (reduced) { rssNum.textContent = r.score; rssPill.classList.add("show"); return; }
    rssPill.classList.remove("show");
    tween(rssScore, 0, 200, function (v) { rssScore = v; rssNum.textContent = Math.round(v); });
    var t = 500, landed = 0;
    bottomUp.forEach(function (it, k) {
      rssTimers.push(setTimeout(function () { segs[k].style.transform = "translateY(0)"; }, t));
      rssTimers.push(setTimeout(function () {
        landed += it.pts;
        r.items.forEach(function (x) { x._row.classList.remove("hl"); });
        it._row.classList.remove("pending"); it._row.classList.add("hl");
        var from = rssScore; tween(from, landed, 240, function (v) { rssScore = v; rssNum.textContent = Math.round(v); });
        if (k === bottomUp.length - 1) rssTimers.push(setTimeout(function () { it._row.classList.remove("hl"); rssPill.classList.add("show"); }, 500));
      }, t + FALL_MS));
      t += Math.max(180, 420 - k * 30);
    });
    return t + FALL_MS + 600;
  }
  var rssAuto = !reduced, rssAutoTimer = null, rssStarted = false;
  function stopRssAuto() { rssAuto = false; if (rssAutoTimer) clearTimeout(rssAutoTimer); rssAutoTimer = null; }
  function rssLoop(i) {
    var dur = playRss(i) || 3000;
    if (rssAuto) rssAutoTimer = setTimeout(function () { if (rssAuto) rssLoop((i + 1) % RSS.length); }, dur + 2600);
  }
  document.getElementById("rss-replay").addEventListener("click", function () { stopRssAuto(); playRss(rssCur); });
  onView(document.getElementById("rss"), function (v) {
    if (v && !rssStarted) { rssStarted = true; rssLoop(0); }
    if (!v && rssAutoTimer) { clearTimeout(rssAutoTimer); rssAutoTimer = null; }
    else if (v && rssStarted && rssAuto && !rssAutoTimer) rssAutoTimer = setTimeout(function () { rssLoop((rssCur + 1) % RSS.length); }, 1500);
  }, 0.35);
  if (reduced) playRss(0);
  })();

  /* 2c. Action plan: steps arrive one by one, then the statin step shows its work. */
  (function () {
    var card = document.getElementById("ap"); if (!card) return;
    var rows = card.querySelectorAll(".ap-row"), pop = document.getElementById("ap-pop"), focus = document.getElementById("ap-focus"), timers = [];
    function play() {
      timers.forEach(clearTimeout); timers = [];
      rows.forEach(function (r) { r.classList.remove("in"); }); focus.classList.remove("focus"); pop.classList.remove("show");
      if (reduced) { rows.forEach(function (r) { r.classList.add("in"); }); focus.classList.add("focus"); pop.classList.add("show"); return; }
      rows.forEach(function (r, i) { timers.push(setTimeout(function () { r.classList.add("in"); }, 150 + i * 220)); });
      var t = 150 + rows.length * 220 + 500;
      timers.push(setTimeout(function () { focus.classList.add("focus"); }, t));
      timers.push(setTimeout(function () { pop.classList.add("show"); }, t + 450));
    }
    var started = false;
    onView(card, function (v) { if (v && !started) { started = true; play(); } }, 0.35);
    document.getElementById("ap-replay").addEventListener("click", play);
  })();

  /* 2d. Patient roadmap: the handout assembles step by step. */
  (function () {
    var card = document.getElementById("rm"); if (!card) return;
    var steps = card.querySelectorAll(".rm-step"), nums = card.querySelectorAll(".rm-num b"), done = false;
    onView(card, function (v) {
      if (!v || done) return; done = true;
      card.classList.add("in");
      steps.forEach(function (st, i) { setTimeout(function () { st.classList.add("in"); }, reduced ? 0 : 200 + i * 420); });
      nums.forEach(function (b) { var to = parseFloat(b.dataset.to), from = parseFloat(b.dataset.from || 0), ms = parseFloat(b.dataset.ms || 900); if (reduced) return; b.textContent = from.toFixed(2) + "%"; setTimeout(function () { tween(from, to, ms, function (x) { b.textContent = x.toFixed(2) + "%"; }); }, parseFloat(b.dataset.delay || 350)); });
    }, 0.2);
  })();

  /* Guideline parity: each guideline checks off in turn as the section comes into view. */
  (function () {
    var g = document.getElementById("gp-grid"); if (!g) return;
    var cards = g.querySelectorAll(".gp-card");
    cards.forEach(function (c, i) { var k = c.querySelector(".gp-chk"); k.style.transitionDelay = reduced ? "0s" : (i * 0.18) + "s"; k.querySelector("svg").style.transitionDelay = reduced ? "0s" : (i * 0.18 + 0.15) + "s"; });
    onView(g, function (v) { if (v) g.classList.add("in"); }, 0.3);
  })();

  /* 3. Try a plan: the engine's simulate output for this demo patient (ckd_albuminuria, the hero's 57-year-old;
     assessment date 2026-11-01), per combination. f30 is the engine's whole-person count of people in 100 spared
     over 30 years; cat is the engine's 10-year PREVENT category. */
  (function () {
    if (!document.getElementById("rk-curve")) return;
  var AGE = 57;
  var SCEN = {
    none:        { r10: 6.72, r30: 24.7,  f30: 0,  cat: "Intermediate" },
    statin:      { r10: 5.11, r30: 19.26, f30: 6,  cat: "Intermediate" },
    bp:          { r10: 4.35, r30: 16.6,  f30: 8,  cat: "Borderline" },
    "statin+bp": { r10: 3.3,  r30: 12.79, f30: 12, cat: "Borderline" }
  };
  var ORDER = ["statin", "bp"];
  var NOW = SCEN.none;
  var on = { statin: false, bp: false };
  var rows = document.querySelectorAll(".rk-row[data-lever]");
  var curve = document.getElementById("rk-curve");
  var CW = 560, CH = 200, CL = 36, CR = 70, CT = 16, CB = 28, YMAX = 28;
  var cx = function (yr) { return CL + (CW - CL - CR) * yr / 30; };
  var cy = function (v) { return CT + (CH - CT - CB) * (1 - v / YMAX); };
  function path(r10, r30) { return "M" + cx(0) + " " + cy(0) + " L" + cx(10) + " " + cy(r10).toFixed(1) + " L" + cx(30) + " " + cy(r30).toFixed(1); }
  function drawCurve(s, moved) {
    var g = '<line x1="' + CL + '" y1="' + cy(0) + '" x2="' + (CW - CR) + '" y2="' + cy(0) + '" stroke="var(--line-2)"/>';
    [0, 10, 30].forEach(function (yr) { g += '<text x="' + cx(yr) + '" y="' + (CH - 8) + '" text-anchor="middle" font-size="12" fill="var(--muted)">' + (yr ? "age " + (AGE + yr) : AGE + " (now)") + '</text>'; });
    if (moved) g += '<path d="' + path(NOW.r10, NOW.r30) + ' L' + cx(30) + ' ' + cy(s.r30).toFixed(1) + ' L' + cx(10) + ' ' + cy(s.r10).toFixed(1) + ' Z" fill="var(--good)" opacity=".12"/>';
    g += '<path d="' + path(NOW.r10, NOW.r30) + '" fill="none" stroke="var(--ink)" stroke-width="2" stroke-dasharray="1.5 5" stroke-linecap="round"/>';
    g += '<circle cx="' + cx(30) + '" cy="' + cy(NOW.r30).toFixed(1) + '" r="5" fill="#fff" stroke="var(--ink)" stroke-width="2"/>';
    g += '<text x="' + (cx(30) + 10) + '" y="' + (cy(NOW.r30) + 4).toFixed(1) + '" font-size="14" font-weight="700" fill="var(--ink)">' + NOW.r30.toFixed(1) + '%</text>';
    if (moved) {
      g += '<path d="' + path(s.r10, s.r30) + '" fill="none" stroke="var(--good)" stroke-width="2.5" stroke-dasharray="8 5" stroke-linecap="round"/>';
      g += '<circle cx="' + cx(30) + '" cy="' + cy(s.r30).toFixed(1) + '" r="5" fill="var(--good)"/>';
      g += '<text x="' + (cx(30) + 10) + '" y="' + (cy(s.r30) + 4).toFixed(1) + '" font-size="14" font-weight="700" fill="var(--good)">' + s.r30.toFixed(1) + '%</text>';
    }
    curve.innerHTML = g;
  }
  function key() { return ORDER.filter(function (n) { return on[n]; }).join("+") || "none"; }
  function render() {
    var k = key(), s = SCEN[k], moved = k !== "none";
    rows.forEach(function (b) { var o = on[b.dataset.lever]; b.classList.toggle("on", o); b.setAttribute("aria-pressed", o ? "true" : "false"); });
    document.getElementById("rk-nums").innerHTML = moved ? "<s>" + NOW.r30.toFixed(1) + "%</s><b>" + s.r30.toFixed(1) + "%</b>" : "<b>" + NOW.r30.toFixed(1) + "%</b>";
    document.getElementById("rk-line").innerHTML = moved && s.f30 >= 1
      ? "Your plan: <b>" + s.f30 + " fewer in 100</b>"
      : "Today. Tap a treatment to build the plan.";
    drawCurve(s, moved);
    runTo(s, moved);
  }
  /* The runner (the app's PlanWalker): 10-year ASCVD on the guideline categories, the same engine values
     as the curve. Positions: each category gets an equal share of the track, linear inside it, as in the app. */
  var RW_BANDS = [
    { label: "Low", range: "<3%", lo: 0, hi: 3, on: "#5DB57E", off: "#E4F1E8", ink: "#1E5A3A" },
    { label: "Borderline", range: "3\u2013<5%", lo: 3, hi: 5, on: "#E0B92E", off: "#FAF2DF", ink: "#6B5410" },
    { label: "Intermediate", range: "5\u2013<10%", lo: 5, hi: 10, on: "#F08A2E", off: "#FBE9DA", ink: "#7A3F0D" },
    { label: "High", range: "\u226510%", lo: 10, hi: 20, on: "#C2334D", off: "#F6E4E7", ink: "#6E0F20" }
  ];
  var RUNNER_SVG = '<svg class="runner" width="24" height="34" viewBox="0 0 24 34" aria-hidden="true"><g class="lean"><g stroke="COLOR" stroke-width="3.2" stroke-linecap="round" fill="none"><line class="limb arm-a" x1="12" y1="12" x2="12" y2="20"/><line class="limb arm-b" x1="12" y1="12" x2="12" y2="20"/><line x1="12" y1="11" x2="12" y2="21"/><line class="limb leg-a" x1="12" y1="21" x2="12" y2="32"/><line class="limb leg-b" x1="12" y1="21" x2="12" y2="32"/></g><circle cx="12" cy="5.5" r="4.2" fill="COLOR"/></g></svg>';
  var rwTrack = document.getElementById("rw-track"), rwStage = document.getElementById("rw-stage");
  RW_BANDS.forEach(function (b) { var d = document.createElement("div"); d.className = "rw-seg"; d.innerHTML = "<span>" + b.label + "</span>"; rwTrack.insertBefore(d, rwTrack.firstChild ? rwTrack.querySelector(".rw-span") : null); });
  var rwSegs = rwTrack.querySelectorAll(".rw-seg");
  function bandIdx(v) { for (var i = 0; i < RW_BANDS.length; i++) if (v < RW_BANDS[i].hi || i === RW_BANDS.length - 1) return i; }
  function rx(v) { var i = bandIdx(v), b = RW_BANDS[i], t = Math.max(0, Math.min(1, (v - b.lo) / (b.hi - b.lo))); return (i + t) / RW_BANDS.length * 100; }
  function tagShift(x) { return x > 78 ? "translateX(-92%)" : x < 22 ? "translateX(-8%)" : "translateX(-50%)"; }
  var rwLast = NOW.r10, rwFirst = true;
  function runTo(s, moved) {
    var v = moved ? s.r10 : NOW.r10, xNow = rx(NOW.r10), xLead = rx(v), better = moved && v < NOW.r10;
    var color = moved ? (better ? "var(--good)" : "var(--garnet)") : "var(--ink)";
    var byLabel = function (sc) { for (var i = 0; i < RW_BANDS.length; i++) if (RW_BANDS[i].label === sc.cat) return RW_BANDS[i]; return RW_BANDS[bandIdx(sc.r10)]; };
    var band = byLabel(moved ? s : NOW), fromBand = byLabel(NOW);
    var xs = moved ? [xLead, xNow] : [xLead], n = RW_BANDS.length;
    rwSegs.forEach(function (d, i) {
      var on = RW_BANDS[i] === band; d.classList.toggle("on", on); d.style.background = on ? band.on : RW_BANDS[i].off; d.style.color = on ? "#fff" : RW_BANDS[i].ink;
      // As in the app (labelSide): a band's name moves to the side of its segment with more room when a marker stands in it.
      var inside = xs.map(function (x) { return x / 100 * n - i; }).filter(function (t) { return t >= 0 && t <= 1; });
      var mean = inside.length ? inside.reduce(function (p, q) { return p + q; }, 0) / inside.length : -1;
      d.style.justifyContent = mean < 0 ? "center" : mean > 0.5 ? "flex-start" : "flex-end";
    });
    var chip = document.getElementById("rw-chip");
    chip.innerHTML = (moved && band !== fromBand ? '<span style="font-size:12px;font-weight:600;color:var(--muted)">' + fromBand.label + " \u2192</span>" : "") + "<i></i><b>" + band.label + "</b><small>" + band.range.replace("<", "&lt;") + "</small>";
    chip.style.background = band.off; chip.style.color = band.ink; chip.querySelector("i").style.background = band.on;
    var close = moved && Math.abs(xLead - xNow) < 26;
    rwStage.classList.toggle("two", close);
    var pill = document.getElementById("rw-pill"), pillNow = document.getElementById("rw-pill-now");
    pill.innerHTML = (moved ? (better ? "With plan" : "Scenario") : "Today") + " <b>" + v.toFixed(2) + "%</b>";
    pill.style.left = xLead + "%"; pill.style.background = color;
    pill.style.transform = moved && !close ? (xLead > xNow ? "translateX(-6%)" : "translateX(-94%)") : tagShift(xLead);
    pillNow.hidden = !moved; pillNow.style.left = xNow + "%";
    pillNow.style.top = close ? "30px" : ""; pillNow.style.transform = close ? tagShift(xNow) : (xNow >= xLead ? "translateX(-6%)" : "translateX(-94%)");
    pillNow.innerHTML = "Today <b>" + NOW.r10.toFixed(2) + "%</b>";
    document.getElementById("rw-ghost").hidden = !moved; document.getElementById("rw-ghost").style.left = xNow + "%";
    document.getElementById("rw-needle-now").hidden = !moved; document.getElementById("rw-needle-now").style.left = xNow + "%";
    var nd = document.getElementById("rw-needle"); nd.style.left = xLead + "%"; nd.style.background = color;
    var sp = document.getElementById("rw-span"); sp.style.left = Math.min(xNow, xLead) + "%"; sp.style.width = Math.abs(xNow - xLead) + "%"; sp.style.opacity = moved ? 1 : 0;
    var walker = document.getElementById("rw-walker"); walker.style.left = xLead + "%";
    var ran = !rwFirst && Math.abs(v - rwLast) >= 0.01, left = v > rwLast;
    var body = document.getElementById("rw-body"), fresh = body.cloneNode(false);
    fresh.className = "rw-body" + (ran ? " running" : "");
    fresh.innerHTML = RUNNER_SVG.replace(/COLOR/g, color).replace('class="runner"', 'class="runner' + (left ? " left" : "") + '"') + (ran && better && v < rwLast ? '<span class="sparkles" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></span>' : "");
    body.parentNode.replaceChild(fresh, body);
    document.getElementById("rw").setAttribute("aria-label", "10-year ASCVD risk today " + NOW.r10.toFixed(2) + "%" + (moved ? ", " + (better ? "with plan " : "scenario ") + v.toFixed(2) + "%" : "") + ", " + band.label);
    rwLast = v; rwFirst = false;
  }
  var auto = !reduced, autoTimer = null, autoIdx = 0;
  var SEQ = [{ statin: false, bp: false }, { statin: false, bp: true }, { statin: true, bp: true }, { statin: true, bp: true }];
  var autoNote = document.getElementById("autoplay");
  function stopAuto() { auto = false; if (autoTimer) clearInterval(autoTimer); autoTimer = null; autoNote.textContent = "Tap the options to compare plans."; }
  function tick() { autoIdx = (autoIdx + 1) % SEQ.length; on = { statin: SEQ[autoIdx].statin, bp: SEQ[autoIdx].bp }; render(); }
  rows.forEach(function (b) {
    b.addEventListener("click", function () { stopAuto(); on[b.dataset.lever] = !on[b.dataset.lever]; render(); });
  });
  onView(document.getElementById("rp"), function (v) {
    if (!auto) return;
    if (v && !autoTimer) autoTimer = setInterval(tick, 2600);
    else if (!v && autoTimer) { clearInterval(autoTimer); autoTimer = null; }
  }, 0.4);
  if (reduced) autoNote.textContent = "Tap the options to compare plans.";
  render();
  })();

  /* 4. Live demo: demo cases; each note is Risk Continuum engine output. */
  (function () {
    if (!document.getElementById("note-body")) return;
  var patients = [{"name": "Patient A", "meta": "34F · non-smoker · clean prevention visit", "labs": [["A1c", "5.2 %"], ["LDL-C", "88 mg/dL"], ["ApoB", "70 mg/dL"], ["BP", "108/68"], ["eGFR · UACR", "105 · 4"], ["BMI", "22.0"]], "flags": [], "pos": 10, "label": "Level 1 · No signals found", "sub": "Plaque unmeasured", "note": "[k]Risk Continuum™[/k]\n[k]PREVENT ASCVD:[/k] 10y 0.2% (Low), 30y 1.3% (Low) | Total CVD: 10y 0.3%, 30y 2.1% | Model: full (UACR + HbA1c). Calculated with assumed inputs: BP medication (assumed untreated); confirm before use.\nCKM 0\nRisk Continuum summary: Level 1\n\n[k]Management Considerations:[/k]\n- [k]Lipids:[/k] No lipid-lowering medication indicated. LDL-C 88.\n- [k]Plaque:[/k] CAC not indicated.\n- [k]Kidney:[/k] Stable.\n- [k]BP:[/k] Continue routine BP surveillance.\n- [k]Metabolic:[/k] No glycemic action. A1c 5.2%.\n- [k]Aspirin:[/k] Not indicated."}, {"name": "Patient B", "meta": "52F · gestational diabetes hx · labs rising since 2024", "labs": [["A1c", "6.1 % ↑"], ["LDL-C", "122 mg/dL ↑"], ["ApoB", "92 mg/dL"], ["TG", "168 mg/dL ↑"], ["BP", "128/78 ↑"], ["BMI", "31.6"]], "flags": [0, 1, 3, 5], "pos": 50, "label": "Level 3B · Actionable drivers", "sub": "Plaque unmeasured", "note": "[k]Risk Continuum™[/k]\n[k]PREVENT ASCVD:[/k] 10y 2.1% (Low), 30y 12.2% (Elevated) | Total CVD: 10y 3.4%, 30y 20.3% | Model: full (UACR + HbA1c). Calculated with assumed inputs: BP medication (assumed untreated); confirm before use.\nCKM 2 | CAC Not Measured\nRisk Continuum summary: Level 3B | Actionable drivers\n\n[k]Assessment (ICD-10):[/k]\n- Prediabetes (R73.03)\n- Obesity, BMI 31.6 (E66.9, Z68.31)\n- Elevated triglycerides (no ICD-10 code)\n\n[k]Management Considerations:[/k]\n- [k]Lipids:[/k] Moderate-intensity statin reasonable. LDL-C 122. If treatment is selected: LDL-C goal <100.\n- [k]Plaque:[/k] CAC not indicated.\n- [k]Kidney:[/k] Stable.\n- [k]BP:[/k] Continue routine BP surveillance.\n- [k]Metabolic:[/k] GLP-1 weight therapy: eligible. BMI 31.6; A1c 6.1%.\n- [k]Aspirin:[/k] Not indicated."}, {"name": "Patient C", "meta": "62F · treated hypertension · CAC 38 (82nd percentile)", "labs": [["A1c", "5.8 %"], ["LDL-C", "128 mg/dL"], ["ApoB", "95 mg/dL"], ["BP", "132/78 · treated"], ["Lp(a)", "82 nmol/L"], ["CAC", "38"]], "flags": [1, 4, 5], "pos": 70, "label": "Level 4 · Plaque present", "sub": "Plaque present (CAC 38)", "note": "[k]Risk Continuum™[/k]\n[k]PREVENT ASCVD:[/k] 10y 4.7% (Borderline) | Total CVD: 10y 8.3% | Model: full (UACR + HbA1c). Not used for lipid targets: plaque present (CAC 38)\nCKM 2 | CAC 38\nRisk Continuum summary: Level 4\n\n[k]Assessment (ICD-10):[/k]\n- Subclinical coronary atherosclerosis (CAC 38) (no ICD-10 code)\n- Primary hypertension (I10)\n- Prediabetes (R73.03)\n\n[k]Risk Drivers:[/k]\nCAC 38 (82nd percentile)\n\n[k]Context:[/k]\n- Lp(a) 82 nmol/L (intermediate)\n\n[k]Management Considerations:[/k]\n- [k]Lipids:[/k] High-intensity statin recommended. LDL-C 128; target <70.\n- [k]Plaque:[/k] Known plaque.\n- [k]Kidney:[/k] Stable.\n- [k]BP:[/k] Confirm BP; treat if persistent. Current BP 132/78 mmHg.\n- [k]Metabolic:[/k] GLP-1 weight therapy: eligible. BMI 29.5 with hypertension; A1c 5.8%.\n- [k]Aspirin:[/k] Not indicated.\n- [k]Data to clarify:[/k] hsCRP"}, {"name": "Patient D", "meta": "67M · on rosuvastatin 20 mg · CAC 420 · Lp(a) 210", "labs": [["LDL-C", "104 mg/dL on statin"], ["ApoB", "102 mg/dL"], ["Lp(a)", "210 nmol/L"], ["CAC", "420"], ["BP", "126/74 · treated"], ["A1c", "5.9 %"]], "flags": [0, 1, 2, 3], "pos": 90, "label": "Level 5 · Advanced plaque or disease", "sub": "CAC 420", "note": "[k]Risk Continuum™[/k]\n[k]PREVENT:[/k] Not applicable (CAC >=300 indicates severe subclinical cardiovascular disease; PREVENT is not reported in this context)\nCKM Stage 3 · Subclinical coronary atherosclerosis (CAC 420) | CAC 420\nRisk Continuum summary: Level 5\n\n[k]Assessment (ICD-10):[/k]\n- Severe subclinical coronary atherosclerosis (CAC 420) (no ICD-10 code)\n- Primary hypertension (I10)\n- Elevated lipoprotein(a) (E78.41)\n- Prediabetes (R73.03)\n- Elevated triglycerides (no ICD-10 code)\n\n[k]Risk Drivers:[/k]\nCAC 420 | ApoB 102 mg/dL | Lp(a) 210 nmol/L\n\n[k]Management Considerations:[/k]\n- [k]Lipids:[/k] Currently receiving rosuvastatin 20 mg. LDL-C 104; target <70. Review current lipid-lowering regimen and residual target gap. Consider additional nonstatin LDL-lowering therapy. Continue statin despite rising A1c; benefit outweighs the small diabetes risk.\n- [k]Plaque:[/k] Known plaque.\n- [k]Kidney:[/k] Stable.\n- [k]BP:[/k] Continue current BP regimen.\n- [k]Metabolic:[/k] GLP-1 weight therapy: eligible. BMI 29 with hypertension; A1c 5.9%.\n- [k]Aspirin:[/k] Low-dose aspirin may be considered if bleeding risk is low."}];
  var dTiles = document.querySelectorAll("#demo-cont .tile"), dWalker = document.getElementById("demo-walker");
  var dDefaults = Array.prototype.map.call(dTiles, function (t) { return [t.querySelector("b").textContent, t.querySelector("span").textContent]; });
  var pchips = document.querySelectorAll(".demo .pchip"), note = document.getElementById("note"), body = document.getElementById("note-body"), copy = document.getElementById("copy");
  var copyStatus = document.getElementById("copy-status"), copyTimer, noteTimer, copyEpoch = 0;
  function esc(s) { return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;"); }
  function show(i) {
    var p = patients[i];
    clearTimeout(copyTimer);
    clearTimeout(noteTimer);
    copyEpoch++;
    copy.disabled = true;
    copy.textContent = "Copy";
    copyStatus.textContent = "";
    // As in the app's continuum: a sublevel (e.g. 3B) brings its own name; otherwise the level keeps its standard name.
    var m = p.label.match(/Level (\d)([A-C]?)/), lvl = parseInt(m[1], 10) - 1, parts = p.label.split(" · ");
    dTiles.forEach(function (t, j) {
      var here = j === lvl, old = t.querySelector("small");
      t.classList.toggle("here", here);
      t.classList.toggle("future", j > lvl);
      t.querySelector("b").textContent = here ? parts[0] : dDefaults[j][0];
      t.querySelector("span").textContent = here && m[2] ? parts[1] : dDefaults[j][1];
      if (old) old.remove();
      if (here && p.sub) { var s = document.createElement("small"); s.textContent = p.sub; t.appendChild(s); }
    });
    dWalker.style.left = (lvl * 20) + "%";
    if (!reduced) { dWalker.classList.remove("hop"); void dWalker.offsetWidth; dWalker.classList.add("hop"); }
    document.getElementById("pt-name").textContent = p.name;
    document.getElementById("pt-meta").textContent = p.meta;
    document.getElementById("pt-labs").innerHTML = p.labs.map(function (kv, j) {
      return "<div><span>" + esc(kv[0]) + "</span><b" + (p.flags.indexOf(j) !== -1 ? ' class="flag"' : "") + ">" + esc(kv[1]) + "</b></div>";
    }).join("");
    note.classList.add("loading");
    noteTimer = setTimeout(function () {
      body.innerHTML = esc(p.note).replace(/\[k\]/g, '<span class="k">').replace(/\[\/k\]/g, "</span>");
      note.classList.remove("loading");
      copy.disabled = false;
    }, reduced ? 0 : 260);
    pchips.forEach(function (c, j) { c.classList.toggle("is-on", j === i); c.setAttribute("aria-selected", j === i ? "true" : "false"); });
    copy.dataset.text = p.note.replace(/\[\/?k\]/g, "");
  }
  pchips.forEach(function (c) { c.addEventListener("click", function () { show(parseInt(c.dataset.p, 10)); }); });
  copy.addEventListener("click", async function () {
    clearTimeout(copyTimer);
    var epoch = copyEpoch;
    copy.disabled = true;
    copyStatus.textContent = "";
    try {
      if (!navigator.clipboard || typeof navigator.clipboard.writeText !== "function") throw new Error("Clipboard unavailable");
      await navigator.clipboard.writeText(copy.dataset.text || "");
      if (epoch !== copyEpoch) return;
      copy.textContent = "Copied";
      copyStatus.textContent = "Sample note copied.";
      copyTimer = setTimeout(function () { copy.textContent = "Copy"; copyStatus.textContent = ""; }, 3000);
    } catch (_) {
      if (epoch !== copyEpoch) return;
      copy.textContent = "Copy";
      copyStatus.textContent = "Automatic copy is unavailable. The note is selected; use your browser's Copy command.";
      body.focus({ preventScroll: true });
      var selection = window.getSelection(), range = document.createRange();
      range.selectNodeContents(body);
      if (selection) { selection.removeAllRanges(); selection.addRange(range); }
    } finally {
      if (epoch === copyEpoch) copy.disabled = false;
    }
  });
  show(0);
  })();

})();

(function () {
  var root = document.getElementById("walkthrough");
  if (!root) return;
  var reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var STEP_MS = [5000, 6500, 6500, 9000, 10000];
  var steps = root.querySelectorAll(".wt-step"), panels = root.querySelectorAll(".wt-panel");
  var crumb = root.querySelector(".wt-crumb"), playBtn = root.querySelector(".wt-play");
  var names = ["Paste", "Apply", "Assess", "Review", "Try a plan"];
  var cur = 0, playing = !reduced, visible = false, started = false, t0 = 0, raf = 0;
  function show(i, animate) {
    cur = i;
    steps.forEach(function (s, k) { s.classList.toggle("on", k === i); s.classList.toggle("done", k < i); s.setAttribute("aria-selected", k === i); s.querySelector(".wt-bar i").style.width = "0"; });
    panels.forEach(function (p, k) { p.hidden = k !== i; p.classList.remove("play"); p.scrollTop = 0; });
    if (animate && !reduced) { void panels[i].offsetWidth; panels[i].classList.add("play"); }
    crumb.textContent = "Risk Continuum \u00b7 " + names[i];
    t0 = performance.now();
  }
  function tick(t) {
    raf = 0;
    if (!playing || !visible) return;
    var k = Math.min(1, (t - t0) / STEP_MS[cur]);
    steps[cur].querySelector(".wt-bar i").style.width = (k * 100) + "%";
    if (cur === 3) { var p = panels[cur], f = Math.max(0, Math.min(1, (k - 0.3) / 0.6)); p.scrollTop = f * (p.scrollHeight - p.clientHeight); }
    if (k >= 1) show((cur + 1) % steps.length, true);
    raf = requestAnimationFrame(tick);
  }
  function run() { if (!raf && playing && visible) { t0 = performance.now() - (parseFloat(steps[cur].querySelector(".wt-bar i").style.width) || 0) / 100 * STEP_MS[cur]; raf = requestAnimationFrame(tick); } }
  function setPlaying(p) {
    playing = p;
    playBtn.textContent = p ? "Pause" : "Play";
    playBtn.setAttribute("aria-label", (p ? "Pause" : "Play") + " walkthrough");
    run();
  }
  steps.forEach(function (s, k) { s.addEventListener("click", function () { started = true; show(k, true); setPlaying(false); }); });
  playBtn.addEventListener("click", function () { setPlaying(!playing); });
  root.querySelectorAll("[data-go]").forEach(function (b) { b.addEventListener("click", function () { started = true; show(+b.getAttribute("data-go"), true); }); });
  var comboEl = document.getElementById("wt-combos"), combo = comboEl ? JSON.parse(comboEl.textContent) : null;
  var simPanel = panels[panels.length - 1];
  function renderCombo() {
    var on = combo.order.filter(function (id) { return simPanel.querySelector('.wt-lever[data-id="' + id + '"]').classList.contains("pick"); });
    var r = combo.combos[on.join(",")];
    simPanel.querySelector(".wt-t10").textContent = r ? r.t10 : "—";
    simPanel.querySelector(".wt-t30").textContent = r ? r.t30 : "—";
    simPanel.querySelector(".wt-plan-line").textContent = r ? r.note : "Tap a lever to model a plan.";
  }
  if (combo) simPanel.querySelectorAll(".wt-lever").forEach(function (b) {
    b.addEventListener("click", function () {
      simPanel.classList.remove("play"); setPlaying(false);
      b.classList.toggle("pick"); b.setAttribute("aria-pressed", b.classList.contains("pick"));
      renderCombo();
    });
  });
  root.querySelector(".wt-copy").addEventListener("click", function (e) {
    var b = e.currentTarget;
    if (navigator.clipboard) navigator.clipboard.writeText(b.getAttribute("data-copy")).then(function () { b.textContent = "Copied"; setTimeout(function () { b.textContent = "Copy"; }, 1600); });
  });
  new IntersectionObserver(function (es) {
    visible = es[0].isIntersecting;
    if (visible && !started) { started = true; show(0, true); }
    run();
  }, { threshold: 0.35 }).observe(root.querySelector(".wt-win"));
  if (reduced) setPlaying(false);
})();

/* Patient view showcase. D: engine output for the demo patient; W: the app's own wording for each option. */
function pvViews(D, W) {
  var X0 = 36, X1 = 452, XM = 273, FLOOR = 200;
  var OPT = {}; W.options.forEach(function (o) { OPT[o.id] = o; });
  var ASCVD = W.options.filter(function (o) { return o.lane === "ascvd"; }).map(function (o) { return o.id; });
  var HF = W.options.filter(function (o) { return o.lane === "hf"; }).map(function (o) { return o.id; });
  var PERSON = '<circle cx="12" cy="5" r="4.2"/><path d="M7 11h10a3 3 0 0 1 3 3v8h-3v12h-4v-9h-2v9H7V22H4v-8a3 3 0 0 1 3-3z"/>';
  function sorted(set) { var a = []; set.forEach(function (v) { a.push(v); }); return a.sort(); }
  function plan(s) {
    var k = sorted(s.chosen).join("+") + "|" + sorted(s.extra).join("+");
    return D.plans[k] || null;
  }
  function curveMax(p) { return Math.max(10, Math.ceil((p * 1.25) / 5) * 5); }
  function curveY(p, m) { return 200 - (Math.min(Math.max(p, 0), m) / m) * 170; }
  function spread(ys) {
    var order = ys.map(function (y, i) { return { y: y, i: i }; }).sort(function (p, q) { return p.y - q.y; });
    for (var k = 1; k < order.length; k++) order[k].y = Math.max(order[k].y, order[k - 1].y + 38);
    var over = Math.max(0, order[order.length - 1].y - (FLOOR + 4)), out = [];
    order.forEach(function (o) { out[o.i] = o.y - over; });
    return out;
  }
  /* The app's "bend the curve" chart; yPlan / yPos are animated by the caller. */
  function curve(today, yPlan, yPos, labels, years) {
    var m = curveMax(today), yB = curveY(today, m);
    var line = function (y, bow) { return "M" + X0 + " " + FLOOR + " Q " + XM + " " + bow + " " + X1 + " " + y.toFixed(1); };
    var ends = [yB].concat(yPlan !== null ? [yPlan] : []).concat(yPos !== null ? [yPos] : []);
    var at = spread(ends.map(function (y) { return y + 9; }));
    var h = '<svg class="pv-curve" viewBox="0 0 668 236" aria-hidden="true">';
    h += '<defs><linearGradient id="pv-under" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#861327" stop-opacity=".09"/><stop offset="1" stop-color="#861327" stop-opacity="0"/></linearGradient></defs>';
    h += '<path d="' + line(yB, 194) + " L" + X1 + " " + FLOOR + ' Z" fill="url(#pv-under)"/>';
    if (yPlan !== null) h += '<path class="saved" d="' + line(yB, 194) + " L" + X1 + " " + yPlan.toFixed(1) + " Q " + XM + " 196 " + X0 + " " + FLOOR + ' Z"/>';
    if (yPos !== null) { var base = yPlan !== null ? yPlan : yB; h += '<path class="possible" d="' + line(base, yPlan !== null ? 196 : 194) + " L" + X1 + " " + yPos.toFixed(1) + " Q " + XM + " 198 " + X0 + " " + FLOOR + ' Z"/>'; }
    h += '<line class="axis" x1="' + X0 + '" y1="' + FLOOR + '" x2="' + X1 + '" y2="' + FLOOR + '"/>';
    h += '<text class="tick" x="' + X0 + '" y="226">Today</text><text class="tick" x="' + X1 + '" y="226" text-anchor="middle">' + years + ' years</text>';
    h += '<path class="path today draw" d="' + line(yB, 194) + '"/><circle class="dot today" cx="' + X1 + '" cy="' + yB.toFixed(1) + '" r="8"/>';
    h += '<text class="end today" x="' + (X1 + 16) + '" y="' + at[0].toFixed(1) + '">' + labels.today + '%<tspan dx="7" class="cap">today</tspan></text>';
    if (yPlan !== null) {
      h += '<path class="path plan draw" d="' + line(yPlan, 196) + '"/><circle class="dot plan" cx="' + X1 + '" cy="' + yPlan.toFixed(1) + '" r="8"/>';
      h += '<text class="end plan" x="' + (X1 + 16) + '" y="' + at[1].toFixed(1) + '">' + labels.plan + '%<tspan dx="7" class="cap">with plan</tspan></text>';
    }
    if (yPos !== null) {
      h += '<circle class="dot possible" cx="' + X1 + '" cy="' + yPos.toFixed(1) + '" r="6"/>';
      h += '<text class="end possible" x="' + (X1 + 16) + '" y="' + at[at.length - 1].toFixed(1) + '">' + labels.possible + '%<tspan dx="7" class="cap">possibly</tspan></text>';
    }
    return h + "</svg>";
  }
  /* Where the hero is headed for a state: every figure is the engine's. */
  function target(s) {
    var p = plan(s), long = s.years === 30, moved = p !== null;
    var today = long ? D.today.ascvd_30y : D.today.ascvd_10y;
    var lead = moved ? (long ? p.a30 : p.a10) : today;
    var possible = !long && p && p.possible !== null ? p.possible : null;
    return { long: long, moved: moved, today: today, lead: lead, possible: possible, rrr: moved ? (long ? p.rrr30 : p.rrr10) : null, p: p };
  }
  function heroText(s) {
    var t = target(s), base = Math.round(t.today), now = Math.round(t.lead), fewer = Math.max(0, base - now);
    var fewerLine = t.moved ? (fewer > 0 ? "About " + fewer + " fewer of 100" + (t.rrr ? " · " + t.rrr + "% lower" : "") : "About the same with this plan") : "Add an option to bend the curve";
    var names = ASCVD.filter(function (id) { return s.extra.has(id); }).map(function (id) { return OPT[id].name; });
    var possibleLine = t.possible !== null ? "Possibly <b>" + Math.round(t.possible) + "%</b> with " + names.join(" and ") + ". Not counted: the added effect isn&rsquo;t known." : "";
    var b10 = Math.round(D.today.ascvd_10y), b30 = Math.round(D.today.ascvd_30y), foot;
    if (t.long) {
      var n10 = t.moved ? Math.round(t.p.a10) : b10;
      foot = "<b>" + b10 + "%</b> over 10 years today" + (t.moved && n10 < b10 ? '; about <b class="pv-plan">' + n10 + "%</b> with this plan" : "") + ". " + D.thirty_note;
    } else {
      var n30 = t.moved ? Math.round(t.p.a30) : null;
      foot = "<b>" + b30 + "%</b> over 30 years with no changes (" + b30 + " of 100 people)." + (n30 !== null && n30 < b30 ? ' About <b class="pv-plan">' + n30 + "%</b> with this plan, if its benefit holds for 30 years." : " The 30-year figures are projections.");
    }
    return { base: base, now: now, moved: t.moved, fewer: fewerLine, possible: possibleLine, foot: foot,
      small: "Next " + s.years + " years, of 100 people with similar health information" + (t.long ? " (a projection)" : "") };
  }
  function scale(list) {
    return { min: Math.min.apply(null, [0].concat(list.map(function (e) { return e.lo; }))), max: Math.max.apply(null, [1].concat(list.map(function (e) { return e.hi; }))) };
  }
  var S10 = scale(ASCVD.map(function (id) { return OPT[id].ten; }));
  var S30 = scale(ASCVD.filter(function (id) { return OPT[id].thirty; }).map(function (id) { return OPT[id].thirty; }));
  var SHF = scale(HF.map(function (id) { return OPT[id].ten; }));
  function bar(e, sc) {
    var span = sc.max - sc.min || 1, at = function (x) { return ((Math.max(sc.min, Math.min(x, sc.max)) - sc.min) / span) * 100; };
    var h = '<div class="pv-range" aria-hidden="true">', unclear = e.lo <= 0;
    if (e.lo < 0) h += '<i class="pv-band harm" style="left:' + at(e.lo).toFixed(1) + "%;width:" + (at(0) - at(e.lo)).toFixed(1) + '%"></i>';
    h += '<i class="pv-band" style="left:' + at(Math.max(0, e.lo)).toFixed(1) + "%;width:" + (at(e.hi) - at(Math.max(0, e.lo))).toFixed(1) + '%"></i>';
    if (sc.min < 0) h += '<i class="pv-zero" style="left:' + at(0).toFixed(1) + '%"></i>';
    return h + '<i class="pv-pt' + (unclear ? " unclear" : "") + '" style="left:' + at(e.pt).toFixed(1) + '%"></i></div>';
  }
  function eff(e) {
    if (e.unclear || e.lo <= 0) return '<span class="pv-eff unclear">Benefit unclear</span>';
    return '<span class="pv-eff">About <b>' + e.fewer + "</b> fewer of 100" + (e.rel ? "<i>" + e.rel + "% lower</i>" : "") + "</span>";
  }
  function estimate(o, years, sc) {
    if (years === 30 && o.lane === "ascvd") {
      if (!o.thirty) return '<div class="pv-est"><span class="pv-eff unclear">No 30-year estimate</span><span class="pv-rtext">' + o.noThirtyLine + "</span></div>";
      return '<div class="pv-est"><span class="pv-yrs">Over 30 years (projection)</span>' + eff(o.thirty) + bar(o.thirty, S30) + '<span class="pv-rtext">' + o.thirty.range + '</span><span class="pv-long">' + o.thirty.tenLine + "</span></div>";
    }
    return '<div class="pv-est">' + eff(o.ten) + bar(o.ten, sc) + '<span class="pv-rtext">' + o.ten.range + "</span>" + (o.longLine ? '<span class="pv-long">' + o.longLine + "</span>" : "") + "</div>";
  }
  function row(o, rank, years, sc) {
    var linked = o.lane === "hf" && o.lever && ASCVD.some(function (id) { return OPT[id].lever === o.lever; });
    var ctl = linked
      ? '<span class="pv-linked" data-linked="' + o.lever + '">With blood pressure</span>'
      : '<button type="button" class="pv-add" data-opt="' + o.id + '" aria-pressed="false" aria-label="Add ' + o.name + '">Add</button>';
    return '<div class="pv-opt" data-row="' + o.id + '">' + (rank ? '<span class="pv-rank" aria-hidden="true">' + rank + "</span>" : "<span></span>") +
      '<div class="pv-otext"><div class="pv-oname"><b>' + o.name + '</b><span class="pv-ev ' + o.evidence + '">' + o.evidenceLabel + "</span></div>" +
      '<span class="pv-why"><b>Why</b>' + o.why + "</span></div>" + estimate(o, years, sc) + ctl + "</div>";
  }
  function rows(years) {
    var ids = years === 30 ? W.order30.filter(function (id) { return OPT[id].lane === "ascvd"; }) : ASCVD;
    return ids.map(function (id, i) { return row(OPT[id], i + 1, years, years === 30 ? S30 : S10); }).join("");
  }
  function hfRows() { return HF.map(function (id) { return row(OPT[id], 0, 10, SHF); }).join(""); }
  function grid() { var h = ""; for (var i = 0; i < 100; i++) h += '<svg viewBox="0 0 24 34" data-i="' + i + '">' + PERSON + "</svg>"; return h; }
  return { plan: plan, target: target, heroText: heroText, curve: curve, curveMax: curveMax, curveY: curveY, rows: rows, hfRows: hfRows, grid: grid, OPT: OPT, ASCVD: ASCVD };
}
if (typeof module !== "undefined") module.exports = pvViews;

if (typeof document !== "undefined") (function () {
  var root = document.getElementById("patient-view");
  if (!root) return;
  var D = JSON.parse(document.getElementById("pv-data").textContent);
  var W = JSON.parse(document.getElementById("pv-words").textContent);
  var V = pvViews(D, W);
  var reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var $ = function (sel) { return root.querySelector(sel); };
  var screen = $(".pv-screen"), device = $(".pv-device"), finger = $(".pv-finger"), sheet = $(".pv-sheet");
  var fromto = $(".pv-fromto"), bigNum = $(".pv-big"), wasNum = $(".pv-was"), fewerEl = $(".pv-fewer"), possEl = $(".pv-possible"), footEl = $(".pv-foot"), smallEl = $(".pv-hero .pv-small"), curveBox = $(".pv-curvebox");
  var rowsEl = $(".pv-rows.ascvd"), hfRowsEl = $(".pv-rows.hf"), hfNum = $(".pv-hfnum"), status = $(".pv-status");
  var steps = [].slice.call(root.querySelectorAll(".pv-step"));
  var S = { chosen: new Set(), extra: new Set(), hf: new Set(), years: D.horizon, qr: false };
  var shown = { num: Math.round(D.today.ascvd_10y), yPlan: null, yPos: null, years: D.horizon };

  function tween(from, to, ms, step, done) {
    if (reduced || !ms || from === to) { step(to); if (done) done(); return; }
    var t0 = performance.now();
    (function f(t) {
      var k = Math.min(1, (t - t0) / ms), e = 1 - Math.pow(1 - k, 3);
      step(from + (to - from) * e);
      if (k < 1) requestAnimationFrame(f); else if (done) done();
    })(t0);
  }
  var curveAnim = 0;
  function drawCurve(animate) {
    var t = V.target(S), m = V.curveMax(t.today);
    var toPlan = t.moved ? V.curveY(t.lead, m) : null, toPos = t.possible !== null ? V.curveY(t.possible, m) : null;
    var yB = V.curveY(t.today, m), labels = { today: Math.round(t.today), plan: Math.round(t.lead), possible: t.possible !== null ? Math.round(t.possible) : 0 };
    var fromPlan = shown.years === S.years && shown.yPlan !== null ? shown.yPlan : yB;
    var fromPos = shown.years === S.years && shown.yPos !== null ? shown.yPos : (toPlan !== null ? toPlan : yB);
    var id = ++curveAnim;
    shown.years = S.years;
    tween(0, 1, animate ? 750 : 0, function (k) {
      if (id !== curveAnim) return;
      var yp = toPlan === null ? null : fromPlan + (toPlan - fromPlan) * k;
      var ys = toPos === null ? null : fromPos + (toPos - fromPos) * k;
      curveBox.innerHTML = V.curve(t.today, yp, ys, labels, S.years);
      shown.yPlan = yp; shown.yPos = ys;
    });
  }
  var numAnim = 0;
  function render(animate) {
    var h = V.heroText(S), id = ++numAnim;
    smallEl.textContent = h.small;
    wasNum.textContent = h.base + "%";
    fromto.classList.toggle("moved", h.moved);
    var from = shown.num;
    tween(from, h.now, animate ? 800 : 0, function (v) { if (id === numAnim) bigNum.textContent = Math.round(v); });
    shown.num = h.now;
    fromto.setAttribute("aria-label", h.moved ? h.base + "% today, about " + h.now + "% with this plan" : h.base + "% today");
    fewerEl.textContent = h.fewer; fewerEl.classList.toggle("muted", !h.moved);
    possEl.innerHTML = h.possible; footEl.innerHTML = h.foot;
    root.querySelectorAll(".pv-horizon button").forEach(function (b) { b.setAttribute("aria-pressed", String(+b.dataset.y === S.years)); });
    root.querySelectorAll(".pv-add").forEach(function (b) {
      var id = b.dataset.opt, o = V.OPT[id];
      var on = o.lane === "hf" ? S.hf.has(id) : o.counted ? S.chosen.has(o.lever) : S.extra.has(id);
      b.setAttribute("aria-pressed", String(on)); b.textContent = on ? "Added" : "Add";
      b.setAttribute("aria-label", (on ? "Remove " : "Add ") + o.name);
      b.closest(".pv-opt").classList.toggle("on", on);
    });
    root.querySelectorAll("[data-linked]").forEach(function (el) { var on = S.chosen.has(el.dataset.linked); el.textContent = on ? "Included" : "With blood pressure"; el.closest(".pv-opt").classList.toggle("on", on); });
    var sg = V.OPT.sglt2, hfT = Math.round(D.today.hf_10y);
    if (sg) {
      var hfA = Math.round(D.today.hf_10y - sg.ten.pt), on = S.hf.has("sglt2");
      hfNum.innerHTML = (on ? "<s>" + hfT + "%</s>" : "") + "<b>" + (on ? hfA : hfT) + "%</b>" + (on ? "<em>About " + (hfT - hfA) + " fewer of 100" + (sg.ten.rel ? " · " + sg.ten.rel + "% lower" : "") + "</em>" : "");
    }
    drawCurve(animate);
  }
  function setYears(y, animate) {
    if (S.years === y) return;
    S.years = y;
    var first = {};
    rowsEl.querySelectorAll(".pv-opt").forEach(function (r) { first[r.dataset.row] = r.getBoundingClientRect().top; });
    rowsEl.innerHTML = V.rows(y);
    $(".pv-sec.ascvd .pv-sec-head > span").textContent = y === 30 ? "Highest yield first, over 30 years where there is an estimate. Each on its own, per 100 people." : "Highest yield first. Each estimated on its own, per 100 people over 10 years.";
    if (animate && !reduced) rowsEl.querySelectorAll(".pv-opt").forEach(function (r) {
      var dy = (first[r.dataset.row] || 0) - r.getBoundingClientRect().top;
      r.animate([{ transform: "translateY(" + dy + "px)", opacity: .6 }, { transform: "none", opacity: 1 }], { duration: 650, easing: "cubic-bezier(.2,.8,.2,1)" });
    });
    render(animate);
  }
  function toggle(id, animate) {
    var o = V.OPT[id];
    var set = o.lane === "hf" ? S.hf : o.counted ? S.chosen : S.extra, key = o.counted ? o.lever : id;
    if (set.has(key)) set.delete(key); else set.add(key);
    render(animate);
  }
  function setQr(on) { sheet.inert = !on;
    S.qr = on; sheet.classList.toggle("show", on); sheet.setAttribute("aria-hidden", String(!on));
  }

  /* A visible fingertip taps what the demo taps. */
  function tapAt(el, then) {
    if (reduced || !el) { if (then) then(); return; }
    var sr = screen.getBoundingClientRect(), er = el.getBoundingClientRect();
    if (screen.contains(el) && (er.top < sr.top + 40 || er.bottom > sr.bottom - 40)) screen.scrollBy({ top: er.top - sr.top - sr.height / 2 + er.height / 2, behavior: "smooth" });
    var wait = setTimeout(function () {
      var d = device.getBoundingClientRect(), r = el.getBoundingClientRect();
      finger.style.left = (r.left - d.left + r.width / 2) + "px"; finger.style.top = (r.top - d.top + r.height / 2) + "px";
      finger.classList.add("show");
    }, 420);
    timers.push(wait);
    timers.push(setTimeout(function () {
      finger.classList.remove("press"); void finger.offsetWidth; finger.classList.add("press");
      el.classList.add("tap"); setTimeout(function () { el.classList.remove("tap"); }, 450);
      if (then) then();
    }, 1150));
  }
  function scrollTo(el) { if (el) screen.scrollTo({ top: Math.max(0, el.offsetTop - 14), behavior: reduced ? "auto" : "smooth" }); }
  function lit(ids) { rowsEl.querySelectorAll(".pv-opt").forEach(function (r) { r.classList.toggle("lit", ids.indexOf(r.dataset.row) >= 0); }); }
  function addBtn(id) { return root.querySelector('.pv-add[data-opt="' + id + '"]'); }

  /* Each step's end state, so a click on the rail lands there directly. */
  function stateFor(i) {
    return {
      chosen: i >= 1 ? ["intensify"] : [], extra: i >= 2 ? ["diet"] : [], hf: i >= 2 ? ["sglt2", "bp_hf"] : [],
      years: i === 3 ? 30 : 10, qr: i === 4,
    };
  }
  function apply(st, animate) {
    setQr(false);
    S.chosen = new Set(st.chosen); S.extra = new Set(st.extra); S.hf = new Set(st.hf);
    if (S.years !== st.years) setYears(st.years, animate); else render(animate);
    lit([]);
    if (st.qr) setQr(true);
  }
  var PLAY = [
    { ms: 5200, run: function (go) { apply(stateFor(0), true); scrollTo(screen.firstElementChild); go(1400, function () { lit(["intensify", "diet"]); }); } },
    { ms: 6200, run: function (go) { apply(stateFor(0), false); lit([]);
        go(300, function () { scrollTo($(".pv-sec.ascvd")); });
        go(900, function () { tapAt(addBtn("intensify"), function () { toggle("intensify", true); }); });
        go(3000, function () { scrollTo(screen.firstElementChild); finger.classList.remove("show"); }); } },
    { ms: 9000, run: function (go) { apply(stateFor(1), false);
        go(300, function () { scrollTo($(".pv-sec.ascvd")); lit(["diet"]); });
        go(1200, function () { tapAt(addBtn("diet"), function () { toggle("diet", true); }); });
        go(3300, function () { lit([]); scrollTo($(".pv-sec.hf")); });
        go(4300, function () { tapAt(addBtn("sglt2"), function () { toggle("sglt2", true); }); });
        go(5600, function () { tapAt(addBtn("bp_hf"), function () { toggle("bp_hf", true); }); });
        go(7300, function () { finger.classList.remove("show"); scrollTo(screen.firstElementChild); }); } },
    { ms: 6400, run: function (go) { apply(stateFor(2), false); scrollTo(screen.firstElementChild);
        go(900, function () { tapAt($('.pv-horizon button[data-y="30"]'), function () { setYears(30, true); }); });
        go(3200, function () { finger.classList.remove("show"); scrollTo($(".pv-sec.ascvd")); }); } },
    { ms: 6000, run: function (go) { apply(stateFor(2), false); scrollTo(screen.firstElementChild);
        go(700, function () { tapAt($(".pv-send"), function () { setQr(true); finger.classList.remove("show"); }); }); } },
  ];
  var timers = [], cur = -1, playing = false, driving = false;
  function clear() { timers.forEach(clearTimeout); timers = []; }
  function mark(i) {
    steps.forEach(function (s, j) {
      s.classList.toggle("on", j === i); s.classList.toggle("done", j < i); s.setAttribute("aria-current", j === i ? "step" : "false");
      var bar = s.querySelector(".pv-bar i"); bar.style.transition = "none"; bar.style.width = j < i ? "100%" : "0";
    });
  }
  function runStep(i, auto) {
    clear(); cur = i; mark(i);
    var st = PLAY[i], go = function (ms, fn) { timers.push(setTimeout(fn, ms)); };
    st.run(go);
    if (auto) {
      var bar = steps[i].querySelector(".pv-bar i"); void bar.offsetWidth;
      bar.style.transition = "width " + st.ms + "ms linear"; bar.style.width = "100%";
      go(st.ms, function () { runStep((i + 1) % PLAY.length, true); });
    }
  }
  function play() { if (reduced || driving) return; playing = true; runStep(cur < 0 ? 0 : cur, true); }
  function pause() { playing = false; clear(); finger.classList.remove("show"); }
  function takeOver() {
    if (driving) return;
    driving = true; pause(); mark(cur); device.classList.add("flat");
    status.innerHTML = 'You&rsquo;re driving: every tap uses the engine&rsquo;s numbers. <button type="button" class="pv-replay">Replay the demo</button>';
  }
  status.addEventListener("click", function (e) {
    if (!e.target.closest(".pv-replay")) return;
    driving = false; device.classList.remove("flat"); status.textContent = "Playing a demo. Tap any option to take over.";
    cur = 0; play();
  });
  steps.forEach(function (s, i) {
    s.addEventListener("click", function () {
      if (reduced || driving) { pause(); cur = i; mark(i); apply(stateFor(i), !reduced); if (i === 3 || i === 2) scrollTo($(".pv-sec.ascvd")); return; }
      runStep(i, true);
    });
  });
  screen.addEventListener("click", function (e) {
    var add = e.target.closest(".pv-add"), yr = e.target.closest(".pv-horizon button"), send = e.target.closest(".pv-send");
    if (!e.isTrusted || !(add || yr || send)) return;
    takeOver();
    if (add) toggle(add.dataset.opt, true);
    if (yr) setYears(+yr.dataset.y, true);
    if (send) { apply(stateFor(4), true); }
  });
  sheet.addEventListener("click", function (e) {
    if (!e.isTrusted) return;
    if (e.target.closest(".pv-close") || e.target === sheet) { takeOver(); setQr(false); }
  });
  root.addEventListener("keydown", function (e) { if (e.key === "Escape" && S.qr) { takeOver(); setQr(false); } });

  rowsEl.innerHTML = V.rows(S.years); hfRowsEl.innerHTML = V.hfRows();
  render(false);
  if (reduced) { cur = 1; mark(1); apply(stateFor(1), false); status.textContent = "Tap a step, or any option, to explore."; return; }
  new IntersectionObserver(function (es) {
    es.forEach(function (en) { if (en.isIntersecting) { if (!playing && !driving) play(); } else if (playing) pause(); });
  }, { threshold: 0.3 }).observe($(".pv-stage"));
})();


(function () {
  var reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  /* Hero: one visit, orchestrated once, then the visitor takes over. All figures from #hero-data. */
  (function () {
    var el = document.getElementById("hero-data"), stage = document.getElementById("hx-stage");
    if (!el || !stage) return;
    // The plain-language summary is for visitors without JavaScript; the live demo says it here.
    var nos = document.querySelector(".hx-noscript"); if (nos) nos.hidden = true;
    var D = JSON.parse(el.textContent), S = D.states, NS = "http://www.w3.org/2000/svg";
    var mk = function (tag, attrs, parent, text) {
      var e = document.createElementNS(NS, tag);
      for (var k in attrs) e.setAttribute(k, attrs[k]);
      if (text != null) e.textContent = text;
      if (parent) parent.appendChild(e);
      return e;
    };
    var n = function (v) { return (+v).toFixed(1); };
    var timers = [], auto = true;
    var later = function (ms, fn) { timers.push(setTimeout(fn, reduced ? 0 : ms)); };
    var stop = function () { timers.forEach(clearTimeout); timers = []; };

    /* What you get: facts read from the chart, then the guideline steps with their citations. */
    var facts = document.getElementById("hx-facts"), steps = document.getElementById("hx-steps");
    ["BP " + D.facts.bp, "UACR " + D.facts.uacr + " mg/g", "LDL-C " + D.facts.ldl + " mg/dL", "eGFR " + D.facts.egfr].forEach(function (t) {
      var li = document.createElement("li"); li.textContent = t; facts.appendChild(li);
    });
    D.steps.forEach(function (st) {
      var li = document.createElement("li");
      li.innerHTML = "<i aria-hidden=\"true\"></i><b></b><span><em></em></span>";
      li.querySelector("b").textContent = st.headline;
      li.querySelector("em").textContent = st.cite;
      li.querySelector("span").appendChild(document.createTextNode(", " + st.grade));
      steps.appendChild(li);
    });

    /* The curve: today's path and the plan's, age today to age +30. */
    var svg = document.getElementById("hx-curve");
    var G = { x0: 56, x1: 590, base: 372, top: 76 }; G.xm = G.x0 + (G.x1 - G.x0) / 3;
    var y = function (r) { return G.base - (G.base - G.top) * r / S.none.r30; };
    var seg = function (y1, y2) {
      var a1 = G.x0 + (G.xm - G.x0) * .4, a2 = G.x0 + (G.xm - G.x0) * .72, c = y1 + (G.base - y1) * .35, a3 = 2 * G.xm - a2, c3 = 2 * y1 - c, a4 = G.x1 - (G.x1 - G.xm) * .33, c4 = y2 + (y1 - y2) * .45;
      return { f: "M" + G.x0 + " " + G.base + " C " + n(a1) + " " + G.base + ", " + n(a2) + " " + n(c) + ", " + n(G.xm) + " " + n(y1) + " C " + n(a3) + " " + n(c3) + ", " + n(a4) + " " + n(c4) + ", " + G.x1 + " " + n(y2),
               r: "C " + n(a4) + " " + n(c4) + ", " + n(a3) + " " + n(c3) + ", " + n(G.xm) + " " + n(y1) + " C " + n(a2) + " " + n(c) + ", " + n(a1) + " " + G.base + ", " + G.x0 + " " + G.base };
    };
    var defs = mk("defs", {}, svg), lg = mk("linearGradient", { id: "hx-gapfill", x1: 0, y1: 0, x2: 0, y2: 1 }, defs);
    mk("stop", { offset: 0, "stop-color": "#1E7148", "stop-opacity": ".34" }, lg); mk("stop", { offset: 1, "stop-color": "#1E7148", "stop-opacity": ".06" }, lg);
    mk("text", { class: "ax", x: G.x0, y: 30 }, svg, "Chance of a heart attack or stroke");
    mk("line", { class: "grid", x1: G.x0, y1: G.top, x2: G.x1, y2: G.top }, svg);
    mk("line", { class: "axis", x1: G.x0, y1: G.base, x2: G.x1, y2: G.base }, svg);
    mk("text", { class: "tick", x: G.x0, y: G.base + 30 }, svg, "Age " + D.age + ", today");
    mk("text", { class: "tick mid", x: n(G.xm), y: G.base + 30, "text-anchor": "middle" }, svg, "Age " + (D.age + 10));
    mk("text", { class: "tick", x: G.x1, y: G.base + 30, "text-anchor": "end" }, svg, "Age " + (D.age + 30));
    var T = { y1: y(S.none.r10), y2: y(S.none.r30) }, today = seg(T.y1, T.y2).f;
    var gap = mk("path", { class: "gap", d: "", opacity: 0 }, svg);
    var tp = mk("path", { class: "today", d: today }, svg);
    var pp = mk("path", { class: "plan", d: today, opacity: 0 }, svg);
    var tl = mk("g", { opacity: 0 }, svg);
    mk("circle", { cx: G.x1, cy: n(T.y2), r: 9, fill: "#861327" }, tl);
    mk("text", { class: "val r", x: G.x1 + 20, y: n(T.y2 + 15) }, tl, S.none.now100 + "%");
    mk("text", { class: "lbl r", x: G.x1 + 22, y: n(T.y2 + 38) }, tl, "today’s path");
    var pd = mk("circle", { cx: G.x1, cy: n(T.y2), r: 11, fill: "#1E7148", opacity: 0 }, svg);
    var pl = mk("g", { opacity: 0 }, svg);
    var pv = mk("text", { class: "val g", x: G.x1 + 20, y: 15 }, pl, "");
    mk("text", { class: "lbl g", x: G.x1 + 22, y: 38 }, pl, "with the plan");
    // The runner: the app's walking figure, riding the plan's end point down.
    var run = mk("g", { class: "hx-run", opacity: 0 }, svg), body = mk("g", { class: "body" }, run);
    var fig = mk("g", { transform: "scale(2.3)" }, body), lines = mk("g", { stroke: "#1E7148", "stroke-width": 3.2, "stroke-linecap": "round", fill: "none" }, fig);
    [["limb arm-a", 12, 12, 12, 20], ["limb arm-b", 12, 12, 12, 20], ["", 12, 11, 12, 21], ["limb leg-a", 12, 21, 12, 32], ["limb leg-b", 12, 21, 12, 32]].forEach(function (l) {
      mk("line", { class: l[0], x1: l[1], y1: l[2], x2: l[3], y2: l[4] }, lines);
    });
    mk("circle", { class: "head", cx: 12, cy: 5, r: 4.4, fill: "#1E7148" }, fig);
    var spark = mk("g", { class: "hx-spark" }, svg);
    [[-34, -26, "#1E7148"], [32, -30, "#E0B92E"], [0, -44, "#1E7148"], [-42, 4, "#E0B92E"], [44, 2, "#1E7148"], [-18, -40, "#E0B92E"], [20, -12, "#E0B92E"]].forEach(function (d) {
      var c = mk("circle", { cx: 0, cy: 0, r: 5, fill: d[2] }, spark); c.style.setProperty("--dx", d[0] + "px"); c.style.setProperty("--dy", d[1] + "px");
    });

    /* What he sees: 100 people like him. */
    var ppl = document.getElementById("hx-people"), people = [];
    for (var i = 0; i < 100; i++) {
      var cx = 15 + (i % 10) * 30, cy = 6 + Math.floor(i / 10) * 33;
      var g = mk("g", { class: "p" }, ppl);
      mk("circle", { cx: cx, cy: cy + 5, r: 5 }, g);
      mk("path", { d: "M" + (cx - 8) + " " + (cy + 27) + " v-8 a8 8 0 0 1 16 0 v8 z" }, g);
      people.push(g);
    }

    /* State: which options are on, and where the plan curve sits. */
    var on = { bp: false, statin: false }, cur = { y1: T.y1, y2: T.y2, v: S.none.now100 }, anim = null, lastKey = "none";
    var keyOf = function () { return on.bp && on.statin ? "both" : on.bp ? "bp" : on.statin ? "statin" : "none"; };
    var chips = document.getElementById("hx-chips"), chipEls = {};
    D.options.forEach(function (o) {
      var b = document.createElement("button");
      b.type = "button"; b.className = "hx-chip"; b.setAttribute("aria-pressed", "false");
      b.innerHTML = "<span class=\"box\" aria-hidden=\"true\"></span><span></span><small></small>";
      b.children[1].textContent = o.clinician;
      b.children[2].textContent = "−" + S[o.id].fewer + " in 100";
      b.addEventListener("click", function () { if (auto) { auto = false; stop(); reveal(); } toggle(o.id); });
      chips.appendChild(b); chipEls[o.id] = b;
    });
    var win = document.getElementById("hx-win"), count = document.getElementById("hx-count"), ten = document.getElementById("hx-ten");
    var catName = function (c) { c = String(c || ""); return c.charAt(0).toUpperCase() + c.slice(1); };
    var catPill = function (st) { return "<span class=\"cat " + st.cat10 + "\"><i></i>" + catName(st.cat10) + " " + st.r10.toFixed(1) + "%</span>"; };
    var paint = function (st, key) {
      people.forEach(function (p, idx) {
        p.classList.toggle("saved", idx < st.fewer);
        p.classList.toggle("risk", idx >= st.fewer && idx < st.now100);
      });
      ppl.setAttribute("aria-label", key === "none"
        ? st.now100 + " of 100 people like him have a heart attack or stroke over 30 years on today's path."
        : st.plan100 + " of 100 with the plan, " + st.fewer + " fewer than today's " + st.now100 + ".");
      count.innerHTML = key === "none"
        ? "<b class=\"r\">" + st.now100 + "</b> in 100 have a heart attack or stroke on today&rsquo;s path."
        : "<b class=\"g\">" + st.fewer + "</b> fewer. <b class=\"r\">" + st.plan100 + "</b> in 100 with the plan, down from " + st.now100 + ".";
      if (key === "none") { win.innerHTML = "<span class=\"idle\">Tap an option to see what it changes for him.</span>"; win.classList.remove("pop"); }
      else {
        win.innerHTML = "<span class=\"big\"></span><span class=\"rng\"></span>";
        win.querySelector(".big").textContent = "About " + st.fewer + " fewer in 100";
        win.querySelector(".rng").textContent = "people like him over 30 years (" + st.fewer_lo + " to " + st.fewer_hi + ")";
        win.classList.remove("pop"); void win.offsetWidth; win.classList.add("pop");
      }
      stage.classList.toggle("won", key === "both");
      ten.innerHTML = "<span class=\"lead\">10-year risk</span> " + catPill(S.none) + (key === "none" ? "" : " <span class=\"arrow\">\u2192</span> " + catPill(st));
      svg.setAttribute("aria-label", "Age " + D.age + " to " + (D.age + 30) + ": " + st.now100 + "% on today's path" + (key === "none" ? "." : ", " + st.plan100 + "% with the plan."));
    };
    var go = function (key) {
      var st = S[key], to = { y1: y(st.r10), y2: y(st.r30), v: st.plan100 }, from = { y1: cur.y1, y2: cur.y2, v: cur.v }, better = st.plan100 < S[lastKey].plan100;
      var vis = key !== "none";
      [pp, pd, pl, gap, run].forEach(function (e) { e.style.transition = "opacity .4s ease"; e.setAttribute("opacity", vis || e === pp ? 1 : 0); });
      if (!vis) pp.setAttribute("opacity", 0);
      run.classList.remove("running", "cheer"); void run.getBBox();
      if (vis && !reduced) run.classList.add("running");
      if (anim) cancelAnimationFrame(anim);
      var t0 = performance.now(), dur = reduced ? 1 : 900;
      (function f(t) {
        var k = Math.min(1, (t - t0) / dur), e = k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
        cur.y1 = from.y1 + (to.y1 - from.y1) * e; cur.y2 = from.y2 + (to.y2 - from.y2) * e; cur.v = from.v + (to.v - from.v) * e;
        var p = seg(cur.y1, cur.y2);
        pp.setAttribute("d", p.f); gap.setAttribute("d", today + " L" + G.x1 + " " + n(cur.y2) + " " + p.r + " Z");
        pd.setAttribute("cy", n(cur.y2)); pl.setAttribute("transform", "translate(0 " + n(Math.max(cur.y2, T.y2 + 84)) + ")");
        pv.textContent = Math.round(cur.v) + "%";
        run.setAttribute("transform", "translate(" + (G.x1 - 74) + " " + n(cur.y2 - 84) + ")");
        if (k < 1) anim = requestAnimationFrame(f);
        else {
          anim = null;
          if (vis && better && !reduced) {
            spark.setAttribute("transform", "translate(" + G.x1 + " " + n(cur.y2) + ")");
            spark.classList.remove("go"); void spark.getBBox(); spark.classList.add("go");
          }
          if (key === "both") run.classList.add("cheer");
        }
      })(t0);
      paint(st, key); lastKey = key;
    };
    var toggle = function (id) {
      on[id] = !on[id]; chipEls[id].setAttribute("aria-pressed", on[id] ? "true" : "false");
      chipEls[id].classList.remove("tap"); void chipEls[id].offsetWidth; chipEls[id].classList.add("tap");
      go(keyOf());
    };

    /* The orchestration: read the chart, apply the guidelines, draw today, build the plan. */
    var len = tp.getTotalLength();
    var reset = function () {
      stop(); auto = true; on.bp = on.statin = false;
      Object.keys(chipEls).forEach(function (id) { chipEls[id].setAttribute("aria-pressed", "false"); });
      [].forEach.call(facts.children, function (li) { li.classList.remove("hx-on"); });
      [].forEach.call(steps.children, function (li) { li.classList.remove("hx-on", "lit"); });
      people.forEach(function (p) { p.classList.remove("risk", "saved"); });
      tp.style.transition = "none"; tp.style.strokeDasharray = len; tp.style.strokeDashoffset = reduced ? 0 : len;
      tl.setAttribute("opacity", reduced ? 1 : 0);
      cur = { y1: T.y1, y2: T.y2, v: S.none.now100 }; lastKey = "none";
      [pp, pd, pl, gap, run].forEach(function (e) { e.setAttribute("opacity", 0); });
      win.innerHTML = ""; count.innerHTML = ""; ten.innerHTML = ""; stage.classList.remove("won");
    };
    // A visitor who takes over mid-sequence gets the baseline at once: facts, steps, today's curve and people.
    var reveal = function () {
      [].forEach.call(facts.children, function (li) { li.classList.add("hx-on"); });
      [].forEach.call(steps.children, function (li) { li.classList.add("hx-on"); li.classList.remove("lit"); });
      tp.style.transition = "none"; tp.style.strokeDashoffset = 0;
      tl.setAttribute("opacity", 1);
      people.forEach(function (p, idx) { if (idx < S.none.now100) p.classList.add("risk"); });
      if (lastKey === "none" && !on.bp && !on.statin) paint(S.none, "none");
    };
    var play = function () {
      reset();
      [].forEach.call(facts.children, function (li, k) { later(250 + k * 110, function () { li.classList.add("hx-on"); }); });
      [].forEach.call(steps.children, function (li, k) {
        later(800 + k * 230, function () { li.classList.add("hx-on", "lit"); });
        later(1500 + k * 230, function () { li.classList.remove("lit"); });
      });
      later(1500, function () {
        void tp.getBoundingClientRect(); tp.style.transition = "stroke-dashoffset 1.2s cubic-bezier(.4,0,.2,1)"; tp.style.strokeDashoffset = 0;
        people.forEach(function (p, idx) { if (idx < S.none.now100) later(idx * 26, function () { p.classList.add("risk"); }); });
      });
      later(2500, function () { tl.style.transition = "opacity .5s ease"; tl.setAttribute("opacity", 1); paint(S.none, "none"); });
      later(3600, function () { if (auto) toggle("bp"); });
      later(5400, function () { if (auto) toggle("statin"); });
    };
    document.getElementById("hx-replay").addEventListener("click", play);
    play();
  })();

  /* Checks: tags slide in on view. */
  var ckp = document.getElementById("ck-panel");
  if (ckp) { if (reduced) ckp.classList.add("in"); else new IntersectionObserver(function (es, ob) { if (es[0].isIntersecting) { ckp.classList.add("in"); ob.disconnect(); } }, { threshold: 0.5 }).observe(ckp); }
  /* Stats count up the first time they come into view; the HTML already holds the final values. */
  document.querySelectorAll(".stat-num").forEach(function (el) {
    var m = el.textContent.match(/^(\d+)(.*)$/);
    if (!m || reduced) return;
    var to = +m[1], rest = m[2];
    new IntersectionObserver(function (es, ob) {
      if (!es[0].isIntersecting) return; ob.disconnect();
      var s = performance.now();
      (function f(t) { var k = Math.min(1, (t - s) / 1300), e = 1 - Math.pow(1 - k, 3); el.textContent = Math.round(to * e) + rest; if (k < 1) requestAnimationFrame(f); })(s);
    }, { threshold: 0.6 }).observe(el);
  });
})();

/* One clinical picture: the ring follows the capability being read. */
(function () {
  var ring = document.querySelector(".eco-ring"); if (!ring) return;
  var items = document.querySelectorAll(".eco-list li"), nodes = ring.querySelectorAll("g[data-n]");
  function light(i) { nodes.forEach(function (n, k) { n.classList.toggle("on", k === i); }); }
  items.forEach(function (li, i) {
    li.addEventListener("mouseenter", function () { light(i); });
    li.addEventListener("focusin", function () { light(i); });
  });
  var eco = new IntersectionObserver(function (es) {
    es.forEach(function (e) { if (e.isIntersecting) light([].indexOf.call(items, e.target)); });
  }, { rootMargin: "-45% 0px -45% 0px" });
  items.forEach(function (li) { eco.observe(li); });
  light(0);
})();

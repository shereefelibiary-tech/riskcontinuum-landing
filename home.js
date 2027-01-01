/* Homepage only. Every figure below is read from #hero-data and #story-data (engine output); nothing clinical is computed here. */
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  var reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var hero = document.querySelector(".hz"), nav = document.querySelector(".nav");
  if (!hero) return;
  document.documentElement.classList.add("js");
  var D = JSON.parse($("hero-data").textContent), T = JSON.parse($("story-data").textContent), S = D.states;
  var keyOf = function (on) { return on.bp && on.statin ? "both" : on.bp ? "bp" : on.statin ? "statin" : "none"; };
  var ease = function (k) { return 1 - Math.pow(1 - k, 3); };
  var clamp = function (v) { return Math.max(0, Math.min(1, v)); };
  function seen(el, cb, margin) { new IntersectionObserver(function (e) { cb(e[e.length - 1].isIntersecting); }, { rootMargin: margin || "0px" }).observe(el); }
  function fit(canvas) {
    var r = canvas.getBoundingClientRect(), d = Math.min(2, window.devicePixelRatio || 1);
    canvas.width = Math.round(r.width * d); canvas.height = Math.round(r.height * d);
    var c = canvas.getContext("2d"); c.setTransform(d, 0, 0, d, 0, 0);
    return { c: c, w: r.width, h: r.height, d: d, r: r };
  }
  function optionButtons(box, on, cb) {
    D.options.forEach(function (o) {
      var b = document.createElement("button");
      b.type = "button"; b.dataset.id = o.id; b.innerHTML = '<i aria-hidden="true"></i>'; b.appendChild(document.createTextNode(o.clinician));
      b.addEventListener("click", function () { on[o.id] = !on[o.id]; cb(true); });
      box.appendChild(b);
    });
  }
  function press(box, on) { box.querySelectorAll("button").forEach(function (b) { b.setAttribute("aria-pressed", String(!!on[b.dataset.id])); }); }

  // The bar is part of the garnet field until the page scrolls past it.
  seen(hero, function (v) { nav.classList.toggle("on-sky", v); }, "-90px 0px 0px 0px");

  /* ---- Opening: one line per patient, then one patient whose line bends. ---- */
  (function () {
    var cv = $("hz-lines"), room = $("hz-room"), num = $("hz-num"), chips = $("hz-chips");
    var A0 = 38, A1 = 88, TOP = 35, rows = T.panel.filter(function (p) { return p[1]; });
    var G, base, glow = [], on = { bp: false, statin: false }, cur = { r10: S.none.r10, r30: S.none.r30 }, t0 = 0, raf = 0, vis = false, timers = [], tw = null;
    function X(a) { return G.x0 + (G.x1 - G.x0) * (a - A0) / (A1 - A0); }
    function Y(r) { return G.y0 - (G.y0 - G.y1) * r / TOP; }
    // Same shape as the app's curve: flat today, through the 10-year estimate, to the 30-year one.
    function curve(age, r10, r30) {
      var x0 = X(age), xm = X(age + 10), y0 = Y(0), y1 = Y(r10), a1 = x0 + (xm - x0) * .4, a2 = x0 + (xm - x0) * .72, c = y1 + (y0 - y1) * .35;
      var s = [[x0, y0, a1, y0, a2, c, xm, y1]];
      if (r30) { var x2 = X(age + 30), y2 = Y(r30); s.push([xm, y1, 2 * xm - a2, 2 * y1 - c, x2 - (x2 - xm) * .33, y2 + (y1 - y2) * .45, x2, y2]); }
      return s;
    }
    function trace(c, s) { c.beginPath(); c.moveTo(s[0][0], s[0][1]); s.forEach(function (b) { c.bezierCurveTo(b[2], b[3], b[4], b[5], b[6], b[7]); }); }
    function at(s, k) {
      var n = s.length, i = Math.min(n - 1, Math.floor(k * n)), t = k * n - i, u = 1 - t, b = s[i];
      return [u * u * u * b[0] + 3 * u * u * t * b[2] + 3 * u * t * t * b[4] + t * t * t * b[6], u * u * u * b[1] + 3 * u * u * t * b[3] + 3 * u * t * t * b[5] + t * t * t * b[7]];
    }
    function layout() {
      G = fit(cv);
      var wrap = room.getBoundingClientRect(), small = G.w <= 720, rb = wrap.bottom - G.r.top;
      G.small = small; G.x0 = small ? 14 : G.w * .2; G.x1 = G.w - (small ? 78 : Math.max(150, G.w * .11)); G.y0 = rb - (small ? 30 : 34); G.y1 = small ? wrap.top - G.r.top + 18 : 46;
      base = document.createElement("canvas"); base.width = cv.width; base.height = cv.height;
      var c = base.getContext("2d"); c.setTransform(G.d, 0, 0, G.d, 0, 0);
      var g = c.createLinearGradient(G.x0, 0, G.x1, 0);
      g.addColorStop(0, "rgba(243,185,194,.05)"); g.addColorStop(.45, "rgba(243,185,194,.17)"); g.addColorStop(1, "rgba(255,206,213,.5)");
      c.lineWidth = small ? .8 : 1; c.strokeStyle = g;
      glow = rows.filter(function (p) { return p[2]; }).map(function (p) { return curve(p[0], p[1], p[2]); });
      rows.forEach(function (p) {
        var s = curve(p[0], p[1], p[2]), e = s[s.length - 1];
        trace(c, s); c.stroke();
        c.fillStyle = "rgba(255,206,213,.55)"; c.beginPath(); c.arc(e[6], e[7], small ? 1.3 : 1.8, 0, 7); c.fill();
      });
      c.strokeStyle = "rgba(255,255,255,.28)"; c.beginPath(); c.moveTo(G.x0, G.y0); c.lineTo(G.x1, G.y0); c.stroke();
      c.fillStyle = "rgba(255,255,255,.72)"; c.font = "500 " + (small ? 12 : 14) + "px 'Instrument Sans', sans-serif"; c.textAlign = "center";
      [40, 50, 60, 70, 80].forEach(function (a) { c.fillText((a === 40 ? "Age " : "") + a, X(a), G.y0 + (small ? 18 : 22)); });
    }
    function label(c, r, txt, small, col, y) {
      var x = X(D.age + 30) + (G.small ? 10 : 18);
      c.textAlign = "left"; c.fillStyle = col; c.font = "500 " + (G.small ? 25 : 42) + "px Jost, sans-serif"; c.fillText(txt, x, y);
      c.font = "600 " + (G.small ? 11.5 : 15) + "px 'Instrument Sans', sans-serif"; c.fillText(small, x + 1, y + (G.small ? 15 : 20));
    }
    function draw(now) {
      var c = G.c, el = reduced ? 1e6 : now - t0, sweep = clamp(el / 2400), me = ease(clamp((el - 1900) / 1300)), key = keyOf(on);
      c.clearRect(0, 0, G.w, G.h);
      var edge = G.x0 + (G.x1 + 20 - G.x0) * (1 - Math.pow(1 - sweep, 2));
      c.save(); c.beginPath(); c.rect(0, 0, edge, G.h); c.clip(); c.globalAlpha = 1 - .42 * me; c.drawImage(base, 0, 0, G.w, G.h); c.restore();
      if (!reduced && sweep === 1) for (var i = 0; i < (G.small ? 9 : 20); i++) {   // light moving along the lines
        var s = glow[(i * 37) % glow.length], k = ((el / (5200 + i * 310)) + i * .137) % 1, pt = at(s, k);
        c.globalAlpha = Math.sin(k * Math.PI) * .85; c.fillStyle = "#FFE3E7"; c.beginPath(); c.arc(pt[0], pt[1], 2, 0, 7); c.fill();
      }
      c.globalAlpha = 1;
      if (!me) return;
      var today = curve(D.age, S.none.r10, S.none.r30), plan = curve(D.age, cur.r10, cur.r30), moved = S.none.r30 - cur.r30 > .05, ex = today[1][6];
      c.save(); c.beginPath(); c.rect(0, 0, X(D.age) + (ex + 14 - X(D.age)) * me, G.h); c.clip();
      if (moved) {
        trace(c, today); c.lineTo(ex, plan[1][7]);
        [plan[1], plan[0]].forEach(function (b) { c.bezierCurveTo(b[4], b[5], b[2], b[3], b[0], b[1]); });
        var f = c.createLinearGradient(0, today[1][7], 0, G.y0); f.addColorStop(0, "rgba(127,221,166,.62)"); f.addColorStop(1, "rgba(127,221,166,.1)"); c.fillStyle = f; c.fill();
      }
      c.lineCap = "round"; c.lineWidth = G.small ? 3.5 : 5; c.strokeStyle = "#fff"; c.shadowColor = "rgba(255,190,200,.9)"; c.shadowBlur = 18; trace(c, today); c.stroke();
      if (moved) { c.strokeStyle = "#7FDDA6"; c.shadowColor = "rgba(127,221,166,.9)"; trace(c, plan); c.stroke(); }
      c.restore();
      if (me > .97) {
        c.fillStyle = "#fff"; c.beginPath(); c.arc(ex, today[1][7], G.small ? 6 : 9, 0, 7); c.fill();
        label(c, S.none.r30, S.none.now100 + "%", "today", "#fff", today[1][7] + (G.small ? 6 : 10));
        if (moved) {
          c.fillStyle = "#7FDDA6"; c.beginPath(); c.arc(ex, plan[1][7], G.small ? 6 : 9, 0, 7); c.fill();
          if (!tw || key !== "none") label(c, cur.r30, Math.round(cur.r30) + "%", "with plan", "#7FDDA6", Math.max(plan[1][7] + (G.small ? 6 : 10), today[1][7] + (G.small ? 46 : 78)));
        }
      }
    }
    function loop(now) {
      raf = 0;
      if (tw) { var k = ease(clamp((now - tw.t) / 1100)); cur.r10 = tw.a + (tw.c - tw.a) * k; cur.r30 = tw.b + (tw.d - tw.b) * k; if (k === 1) tw = null; }
      draw(now);
      if (vis && (!reduced || tw)) raf = requestAnimationFrame(loop);
    }
    function wake() { if (!raf) raf = requestAnimationFrame(loop); }
    function set(user) {
      if (user) stop();
      var st = S[keyOf(on)], key = keyOf(on);
      press(chips, on);
      num.innerHTML = key === "none" ? '<b class="now">' + S.none.now100 + "%</b>" : "<s>" + S.none.now100 + '%</s> <b class="aim">' + st.plan100 + "%</b>";
      tw = { t: performance.now() - (reduced ? 2000 : 0), a: cur.r10, b: cur.r30, c: st.r10, d: st.r30 }; wake();
    }
    function stop() { timers.forEach(clearTimeout); timers = []; if (performance.now() - t0 < 3200) t0 = performance.now() - 3200; }
    function play() {
      stop(); on.bp = on.statin = false; cur = { r10: S.none.r10, r30: S.none.r30 }; set(); t0 = performance.now();
      var go = function (ms, id) { timers.push(setTimeout(function () { on[id] = true; set(); }, reduced ? 0 : ms)); };
      go(4000, "statin"); go(5600, "bp");
    }
    optionButtons(chips, on, set);
    $("hz-replay").addEventListener("click", play);
    layout(); play();
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { layout(); wake(); });
    var width = window.innerWidth;
    new ResizeObserver(function () { layout(); wake(); }).observe(hero);
    seen(cv, function (v) { vis = v; if (v) wake(); });
  })();

  /* ---- The chart, read line by line. Rows are the same engine rows as George's board below. ---- */
  (function () {
    var sec = $("read"), box = $("read-lines"), list = $("read-list"), n = $("read-n"), C = T.chart, lines = [], rows = {}, last = -1, lh = 26, at = 0;
    C.lines.forEach(function (t) { var s = document.createElement("span"); s.textContent = t.replace(/^\t/, "  "); box.appendChild(s); lines.push(s); });
    document.querySelectorAll("#ev-p3 .ev-list > li").forEach(function (li) {
      var c = li.cloneNode(true), name = c.querySelector("h3").textContent;
      if (!C.reads.some(function (r) { return r[1] === name; })) return;
      c.classList.remove("in"); rows[name] = c; c.querySelectorAll("p").forEach(function (p) { p.innerHTML = p.innerHTML.replace(/LDL-C \d+/g, "<span style=\"white-space:nowrap\">$&</span>"); });
    });
    C.reads.slice().sort(function (x, y) { return x[0] - y[0]; }).forEach(function (q) { if (!rows[q[1]].parentNode) list.appendChild(rows[q[1]]); }); // in the order the chart gives them, so the list fills from the top
    var small = function () { return window.innerWidth <= 720; };
    function fly(from, to, text) {
      var a = from.getBoundingClientRect(), b = to.getBoundingClientRect(), f = document.createElement("div");
      if (!f.animate || small() || reduced) return;
      f.className = "read-fly"; f.textContent = text.trim().replace(/\t/g, "  "); f.style.left = a.left + "px"; f.style.top = a.top + "px"; document.body.appendChild(f);
      f.animate([{ transform: "none", opacity: 1 }, { transform: "translate(" + (b.left - a.left) + "px," + (b.top - a.top + 6) + "px) scale(.86)", opacity: .15 }], { duration: 620, easing: "cubic-bezier(.3,.7,.2,1)" }).onfinish = function () { f.remove(); };
    }
    // Plays by itself once in view: the first result lands at 0.35 s, then one about every 0.9 s, however far apart their lines are. The slider moves through the same time, both ways.
    var beam = sec.querySelector(".read-beam"), N = lines.length, keys = [[0, 0]], t = 350, half = 0;
    C.reads.map(function (q) { return q[0]; }).sort(function (x, y) { return x - y; }).forEach(function (k) { if (k > keys[keys.length - 1][1]) { keys.push([t, k]); t += 900; } });
    if (keys[keys.length - 1][1] < N - 1) keys.push([t, N - 1]);
    var END = keys[keys.length - 1][0];
    function size() { lh = lines[0].offsetHeight; half = Math.min((N - 1) / 2, box.parentNode.clientHeight / 2 / lh - 1); }
    function place(at) { var p = clamp((at - half) / (N - 1 - 2 * half)) * (N - 1 - 2 * half) + half; box.style.transform = "translateY(" + (-p * lh).toFixed(1) + "px)"; beam.style.transform = "translateY(" + ((at - p) * lh).toFixed(1) + "px)"; }
    var go = $("read-go"), bar = $("read-bar"), el = 0, prev = 0, raf = 0, begun = false, held = false, vis = false;
    function read(i, live) {
      lines.forEach(function (s, k) { s.classList.toggle("seen", k <= i); });
      C.reads.forEach(function (q) {
        var row = rows[q[1]], on = q[0] <= i, fresh = on && q[0] > last;
        lines[q[0]].classList.toggle("hit", on);
        if (fresh && live) { fly(lines[q[0]], row, C.lines[q[0]]); row.classList.remove("now"); void row.offsetWidth; row.classList.add("now"); }
        row.classList.toggle("in", C.reads.some(function (x) { return x[1] === q[1] && x[0] <= i; }));   // an event can rest on two lines
      });
      n.textContent = i + 1; last = i;
    }
    function draw(live) {
      for (var k = 1; k < keys.length - 1 && el > keys[k][0]; k++);
      var a = keys[k - 1], b = keys[k]; at = a[1] + (b[1] - a[1]) * clamp((el - a[0]) / (b[0] - a[0]));
      place(at); var i = Math.floor(at + .001); if (i !== last) read(i, live);
      bar.value = Math.round(el); bar.style.setProperty("--p", el / END * 100 + "%"); bar.setAttribute("aria-valuetext", i + 1 + " of " + N + " lines read, " + list.querySelectorAll(".in").length + " of " + list.children.length + " results");
    }
    function frame(now) { raf = 0; el = Math.min(END, el + Math.min(50, now - prev)); prev = now; draw(true); sync(); }
    function sync() {   // one place decides whether it is moving and what the button offers
      var on = begun && !held && el < END, w = el >= END ? "Replay" : on ? "Pause" : "Play";
      if (go.textContent !== w) { go.textContent = w; go.className = "read-go " + w.toLowerCase(); }
      if (on && vis) { if (!raf) { prev = performance.now(); raf = requestAnimationFrame(frame); } } else { cancelAnimationFrame(raf); raf = 0; }
    }
    bar.max = END; if (reduced) { begun = true; el = END; }
    size(); draw(); sync(); window.addEventListener("resize", function () { size(); place(at); });
    go.addEventListener("click", function () { if (el >= END) { el = 0; held = false; draw(); } else held = begun && !held; begun = true; sync(); });
    bar.addEventListener("input", function () { begun = held = true; el = +bar.value; draw(); sync(); });
    seen(sec.querySelector(".read-grid"), function (v) { vis = v; sync(); });   // waits when scrolled away, so nothing plays unseen
    seen(list.children[Math.min(3, list.children.length - 1)], function (v) { if (v && !begun) { begun = true; size(); sync(); } });   // starts once the results are on screen, not just the chart
  })();

  /* ---- The conversation: the same patient as 100 people. ---- */
  (function () {
    var svg = $("tog-people"), chips = $("tog-chips"), num = $("tog-num"), on = { bp: false, statin: false }, h = "", played = false, timers = [];
    for (var i = 0; i < 100; i++) { var x = 15 + (i % 10) * 30, y = 6 + Math.floor(i / 10) * 33; h += '<g style="transition-delay:' + (i % 25) * 22 + 'ms"><circle cx="' + x + '" cy="' + (y + 5) + '" r="5"/><path d="M' + (x - 8) + " " + (y + 27) + ' v-8 a8 8 0 0 1 16 0 v8 z"/></g>'; }
    svg.innerHTML = h;
    function set(user) {
      if (user) timers.forEach(clearTimeout);
      var key = keyOf(on), st = S[key];
      press(chips, on);
      [].forEach.call(svg.children, function (g, k) { g.setAttribute("class", k >= S.none.now100 ? "" : k >= st.plan100 ? "saved" : "risk"); });
      num.innerHTML = key === "none" ? S.none.now100 + "% <small>today</small>" : S.none.now100 + "% <small>to</small> <i>" + st.plan100 + "%</i>";
      svg.setAttribute("aria-label", key === "none" ? S.none.now100 + "% risk today" : "Risk goes from " + S.none.now100 + "% to " + st.plan100 + "% with the plan");
    }
    optionButtons(chips, on, set); set();
    seen(svg, function (v) { if (!v || played) return; played = true; ["statin", "bp"].forEach(function (id, k) { timers.push(setTimeout(function () { on[id] = true; set(); }, reduced ? 0 : 900 + k * 1500)); }); }, "-20% 0px -20% 0px");
  })();

  /* ---- The film: one visit inside a made-up EHR. CSS animates; the progress bar is the clock, so a pause stops everything. ---- */
  (function () {
    var box = $("film-box"), stage = $("film-stage"), bars = $("film-bars"), play = $("film-play"), E = T.ehr;
    var script = [].map.call($("film-script").children, function (li) { return { t: +li.dataset.t, w: li.dataset.w, h: li.children[0].textContent, s: li.children[1] ? li.children[1].textContent : "" }; });
    var END = script.length - 1, CLOCK = 3, PANEL = 10, SORT = 11;
    var esc = function (x) { return String(x).replace(/[&<>]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]; }); };
    var d = function (ms) { return ' style="--d:' + ms + '"'; }, pct = function (v) { return Math.round(v) + "%"; };
    var day = function (iso) { return new Date(iso + "T12:00").toLocaleDateString("en-US", { month: "short", year: "numeric" }); };
    var parts = E.summary.split(" · "), num = function (t) { return t.replace(/^.*\s/, ""); };
    var rows = [], uacr = "";
    JSON.parse($("trend-data").textContent).series.forEach(function (q) { q.points.forEach(function (p) { rows.push([p.date, (q.label + "                 ").slice(0, 18) + (p.value + " " + q.unit + "                  ").slice(0, 18) + p.date]); }); if (q.key === "uacr") uacr = q.points[q.points.length - 1].value + " " + q.unit; });
    rows.sort(function (a, b) { return a[0] < b[0] ? 1 : -1; });
    var text = rows.map(function (r) { return "<span>" + esc(r[1]) + "</span>"; }).join("");
    var cursor = function (ms) { return '<svg class="fcur"' + d(ms) + ' viewBox="0 0 24 28"><path d="M2 2v21l5.6-5 3.6 8.4 4-1.8-3.6-8.1H19z"/></svg>'; };
    var logo = function (ms) { return '<svg class="logo" viewBox="0 0 900 300"' + d(ms || 0) + '><use href="#rc-logo"/></svg>'; };
    var mark = '<svg class="fmark" viewBox="240 62 420 90"><g fill="#861327" transform="translate(-44.2 -46) scale(.675)"><circle class="p"' + d(900) + ' cx="372" cy="191" r="19"/><circle class="p"' + d(1050) + ' cx="507" cy="186" r="35"/><circle class="p"' + d(1200) + ' cx="669" cy="180" r="51"/><circle class="p"' + d(1350) + ' cx="851" cy="172" r="65"/><circle class="p"' + d(1500) + ' cx="1050" cy="161" r="80"/></g></svg>';
    var orders = E.draft.filter(function (q) { return q[1] === "screening" || q[1] === "tests"; }).slice(0, 4);
    var X = function (y) { return 20 + y * 19.3; }, Y = function (v) { return 290 - v * 7.4; };
    var curve = function (i, cls, ms) { var a = E.r10[i], b = E.r30[i]; return '<path class="' + cls + '"' + d(ms) + ' pathLength="1" d="M' + X(0) + " " + Y(0) + " Q" + X(5.5) + " " + Y(a * .42) + " " + X(10) + " " + Y(a) + " T" + X(30) + " " + Y(b) + '"/>'; };
    var row = function (ms, q, a) { return '<li class="u"' + d(ms) + "><b>" + q + "</b><span>" + a + "</span></li>"; }, list = function (x, n) { return x.slice(0, n).map(esc).join(" &middot; "); };
    var html = [
      logo(200) + '<p class="fbig u"' + d(1100) + ">Prevention, <em>inside the chart.</em></p>",
      '<ul class="fday"><li class="fh"><span>Patient</span><span>10-year risk of<br>heart attack or stroke</span></li>' + T.day.map(function (r, i) { return '<li class="' + (r[0].indexOf("Luis") ? "" : "pick") + '"' + d(4600) + "><small>" + ["8:40", "9:00", "9:20", "9:40"][i] + "</small><b>" + esc(r[0]) + " <i>" + r[1] + '</i></b><span class="r"' + d(1500 + i * 420) + ">CKM stage " + r[2] + '</span><strong class="r ' + r[4] + '"' + d(1650 + i * 420) + ">" + r[3] + "</strong></li>"; }).join("") + "</ul>" + cursor(3300),
      '<div class="ftext dim">' + text + '</div><div class="fpane">' + mark + '<p class="u"' + d(1900) + ">Risk Continuum</p></div>",
      '<div class="fread"><div class="ftext"><div>' + text + '</div></div><p class="fclock"><b>0.0</b> seconds</p></div>',
      '<ul class="fwait">' + row(200, "Heart attack or stroke", "<strong>" + num(parts[1]) + "</strong> in 10 years <strong>" + num(parts[2]) + "</strong> in 30 years") + row(1700, "CKM stage", "<strong>" + num(parts[0]) + "</strong>") + row(3000, "What is driving it", list(E.drivers, 4)) + row(4500, "Diagnosis considerations", list(E.diagnoses, 4)) + row(6000, "Plan considerations", E.lines.slice(0, 3).map(function (l) { return esc(l[1]); }).join(" &middot; ")) + "</ul>",
      '<div class="fcurve"><svg viewBox="0 0 620 330"><line x1="20" x2="600" y1="290" y2="290"/><text x="20" y="322">Today</text><text x="600" y="322" text-anchor="end">30 years</text>' + curve(0, "a", 200) + curve(1, "b", 2900) + '</svg><div class="fto"><b class="f"' + d(1400) + ">" + pct(E.r30[0]) + '</b><b class="f"' + d(4100) + ">" + pct(E.r30[1]) + '</b><span>Heart attack or stroke, 30 years. Modeled.</span><div class="fchips"><i class="u"' + d(2400) + '>Statin</i><i class="u"' + d(2800) + ">Systolic BP to 120</i></div></div></div>",
      '<div class="ftake"><p class="f"' + d(1500) + "><s>" + pct(E.r10[0]) + "</s> <b>" + pct(E.r10[1]) + '</b></p><span class="u"' + d(2100) + '>Heart attack or stroke, 10 years, with a statin and systolic BP at 120. Modeled.</span></div><div class="fphone"><img src="/assets/home/patient-phone.webp" alt="" decoding="async"></div>',
      '<ul class="ford">' + orders.map(function (o, i) { return '<li class="r"' + d(400 + i * 480) + "><span>" + esc(o[0]) + '</span><em class="f"' + d(1000 + i * 480) + ">Ready</em></li>"; }).join("") + '</ul><div class="fsignrow f"' + d(2500) + '><span class="fsign p"' + d(4900) + ">Review and sign</span>" + cursor(3000) + "</div>",
      '<div class="frep">' + T.ct.replace(/^([^:]*): /, "$1.|").split(/\||(?<=\.) /).map(function (x) { return '<p class="' + (/calcification/.test(x) ? "hit" : "") + '"' + d(2100) + ">" + esc(x) + "</p>"; }).join("") + '<small class="u"' + d(3300) + ">Read on this device. Kept on this device.</small><u" + d(500) + "></u></div>",
      '<div class="fnew"><p class="u"' + d(1900) + ">New results in: <b>UACR " + esc(uacr) + '</b></p><div class="fswap"><div class="old"><b>' + num(E.before.summary.split(" · ")[1]) + "</b><span>Heart attack or stroke, 10 years. " + day(E.before.on) + '</span></div><div class="f"' + d(3300) + "><b>" + num(parts[1]) + "</b><span>Heart attack or stroke, 10 years. " + day(E.on) + "</span></div></div></div>",
      "<canvas></canvas>", "<canvas></canvas>",
      logo(200) + '<p class="fbig u"' + d(1000) + ">Prevention as it <em>should be.</em></p>"];
    var win = document.createElement("div"); win.className = "fapp";
    win.innerHTML = '<header><i></i><i></i><i></i><span class="ft-day">Schedule</span><span class="ft-pt"><b>Luis Herrera</b> 52</span><span class="ft-rep">Imaging report</span></header><nav><i></i><i></i><i></i><i></i><i></i></nav>'; stage.appendChild(win);
    html.forEach(function (h, i) { var n = document.createElement("div"); n.className = "fs fs" + i + (script[i].w && script[i].w !== "dark" ? " in" : ""); n.innerHTML = h; stage.appendChild(n); });
    var cap = document.createElement("div"); cap.className = "fcap"; stage.appendChild(cap);
    var scenes = stage.querySelectorAll(".fs"), cur = 0, started = false, held = reduced, vis = false, raf = 0;
    script.forEach(function (s, i) { var b = document.createElement("button"); b.type = "button"; b.setAttribute("aria-label", s.h); b.innerHTML = "<span><i></i></span>"; b.style.setProperty("--t", s.t + "ms"); b.addEventListener("click", function () { if (!reduced) { held = false; box.classList.remove("still"); } started = true; show(i); sync(); }); bars.appendChild(b); });
    function dots() { // one patient, then everyone
      cancelAnimationFrame(raf); var G = fit(scenes[PANEL].firstChild), P = T.panel, N = P.length, C = ["#9E8288", "#74CD98", "#F0CC6E", "#F29142", "#FF5C72"], el = reduced ? 1e6 : 0, last = performance.now();
      (function f(now) {
        if (cur !== PANEL) return; if (reduced || box.classList.contains("play")) el += Math.min(50, now - last); last = now;
        var H = G.h - (G.w < 600 ? 110 : 120), k = clamp((el - 700) / 4200), e = k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2, z = Math.exp(Math.log(22) * (1 - e)), u = Math.min(H * .94, G.w * .96) / 2 / Math.sqrt(N), w = Math.min(2, G.w * .96 / (2 * u * Math.sqrt(N)));
        G.c.clearRect(0, 0, G.w, G.h);
        for (var i = 0; i < N; i++) { var a = i * 2.39996, r = u * Math.sqrt(i) * z, x = G.w / 2 + Math.cos(a) * r * w, y = 12 + H / 2 + Math.sin(a) * r, q = u * .56 * Math.pow(z, .82); if (x < -q || x > G.w + q || y < -q || y > G.h + q) continue; G.c.fillStyle = C[P[i][3]]; G.c.beginPath(); G.c.arc(x, y, q, 0, 7); G.c.fill(); }
        if (k < 1) raf = requestAnimationFrame(f);
      })(last);
    }
    function sorted() { // the same patients, moved into their 10-year risk category
      cancelAnimationFrame(raf); var G = fit(scenes[SORT].firstChild), P = T.panel, N = P.length, small = G.w < 600, H = G.h - (small ? 110 : 120), el = reduced ? 1e6 : 0, last = performance.now();
      var K = [[0, "No estimate", "#B79AA0"], [1, "Low", "#74CD98"], [2, "Borderline", "#F0CC6E"], [3, "Intermediate", "#F29142"], [4, "High", "#FF5C72"]], m = K.map(function (k) { return P.map(function (p, i) { return p[3] === k[0] ? i : -1; }).filter(function (i) { return i >= 0; }); });
      var u = Math.min(H * .94, G.w * .96) / 2 / Math.sqrt(N), w = Math.min(2, G.w * .96 / (2 * u * Math.sqrt(N))), L = G.w * (small ? .015 : .07), cw = (G.w - 2 * L) / K.length, top = small ? 108 : 150, most = Math.max.apply(null, m.map(function (x) { return x.length; })), per = Math.max(4, Math.round(Math.sqrt(most * cw * .84 / (H - top)))), pitch = Math.min(cw * .84 / per, (H - top) / Math.ceil(most / per));
      (function f(now) {
        if (cur !== SORT) return; if (reduced || box.classList.contains("play")) el += Math.min(50, now - last); last = now; G.c.clearRect(0, 0, G.w, G.h); G.c.textAlign = "center"; G.c.globalAlpha = clamp((el - 1400) / 600); G.c.fillStyle = "#F7DDE1"; G.c.font = (small ? "500 15px" : "500 22px") + " 'Instrument Sans', sans-serif"; G.c.fillText("Patients by 10-year risk of heart attack or stroke", G.w / 2, small ? 34 : 46); G.c.globalAlpha = 1;
        K.forEach(function (k, c) {
          var cx = L + cw * (c + .5);
          m[c].forEach(function (i, j) { var a = i * 2.39996, r = u * Math.sqrt(i), x0 = G.w / 2 + Math.cos(a) * r * w, y0 = 12 + H / 2 + Math.sin(a) * r, x1 = cx + (j % per - (per - 1) / 2) * pitch, y1 = H - Math.floor(j / per) * pitch - pitch / 2, t = clamp((el - 500 - c * 260 - (j % 60) * 7) / 1500), q = t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; G.c.fillStyle = k[2]; G.c.beginPath(); G.c.arc(x0 + (x1 - x0) * q, y0 + (y1 - y0) * q, u * .56 + (pitch * .38 - u * .56) * q, 0, 7); G.c.fill(); });
          G.c.globalAlpha = clamp((el - 2200 - c * 260) / 600); var ty = H - Math.ceil(m[c].length / per) * pitch - 16; G.c.fillStyle = "#fff"; G.c.font = "500 " + (small ? 34 : 54) + "px Jost, sans-serif"; G.c.fillText(m[c].length, cx, ty - (small ? 20 : 28)); G.c.fillStyle = k[2]; G.c.font = (small ? "12.5px" : "19px") + " 'Instrument Sans', sans-serif"; G.c.fillText(k[1], cx, ty); G.c.globalAlpha = 1;
        });
        if (el < 4200) requestAnimationFrame(f);
      })(last);
    }
    function clock() { // the measured time, at real speed: about 0.3 s to read, 0.6 s to assess
      var b = stage.querySelector(".fclock b"), el = reduced ? 1e6 : -700, last = performance.now();
      (function f(now) { if (cur !== CLOCK) return; if (reduced || box.classList.contains("play")) el += Math.min(50, now - last); last = now; b.textContent = (clamp(el / 900) * .9).toFixed(1); if (el < 900) requestAnimationFrame(f); })(last);
    }
    function show(i) {
      cur = i; scenes.forEach(function (n) { n.classList.remove("on"); }); stage.dataset.w = script[i].w; void stage.offsetWidth; scenes[i].classList.add("on");
      cap.hidden = !script[i].s; cap.innerHTML = '<i>' + ("0" + i).slice(-2) + "</i><div><b>" + esc(script[i].h) + "</b><span>" + esc(script[i].s) + "</span></div>" + logo();
      [].forEach.call(bars.children, function (b, k) { b.className = k < i ? "past" : ""; }); void bars.offsetWidth; bars.children[i].className = "cur";
      [].forEach.call(bars.children, function (b, k) { if (k === i) b.setAttribute("aria-current", "true"); else b.removeAttribute("aria-current"); });
      if (i === CLOCK) clock(); if (i === PANEL) dots(); if (i === SORT) sorted();
    }
    function sync() { var on = vis && !held; box.classList.toggle("play", on); play.setAttribute("aria-label", reduced ? "Next scene" : held ? "Play the film" : "Pause the film"); }
    bars.addEventListener("animationend", function (e) { if (e.animationName !== "f-bar") return; if (cur < END) show(cur + 1); else { held = true; sync(); } });
    play.addEventListener("click", function () { if (reduced) { show((cur + 1) % script.length); return; } box.classList.remove("still"); held = !held; if (!held && (cur === END || !started)) { started = true; show(0); } sync(); });
    show(0); seen(stage, function (v) { vis = v; if (v && !started && !held) { started = true; box.classList.remove("still"); show(0); } sync(); }, "-25% 0px -25% 0px");
  })();

  /* ---- The whole panel: one dot per patient, sorted by what the engine already said. ---- */
  (function () {
    var cv = $("pan-dots"), cols = $("pan-cols"), tabs = $("pan-tabs"), P = T.panel, N = P.length, G, raf = 0, t0 = 0, from = [], to = [], view = 0, started = false;
    var RED = [255, 92, 114], ORANGE = [242, 145, 66], GOLD = [240, 204, 110], GREEN = [116, 205, 152], GREY = [158, 130, 136], ROSE = [243, 185, 194];
    var STEP = [["No change now", GREEN, 0], ["Worth considering", GOLD, 1], ["A step to review", RED, 2]];
    var V = [
      { t: "Everyone", f: 3, one: true, g: [["Low", GREEN, 1], ["Borderline", GOLD, 2], ["Intermediate", ORANGE, 3], ["High", RED, 4], ["", GREY, 0]] },
      { t: "Heart attack and stroke", f: 3, g: [["Low", GREEN, 1], ["Borderline", GOLD, 2], ["Intermediate", ORANGE, 3], ["High", RED, 4], ["Not estimated", GREY, 0]] },
      { t: "Cholesterol", f: 4, g: STEP }, { t: "Blood pressure", f: 5, g: STEP }, { t: "Kidneys", f: 6, g: STEP }];
    $("pan-cap").textContent = N + " made-up patients, each one assessed by Risk Continuum. Each dot is one patient, and each number counts them. Color shows 10-year risk of a heart attack or stroke, or the step Risk Continuum would raise.";
    function place(v) {
      var out = new Array(N), d = V[v], i;
      if (d.one) {
        var R = Math.min(G.h / 2 - 12, G.w / 2 - 12), k = R / Math.sqrt(N);
        for (i = 0; i < N; i++) { var a = i * 2.39996, r = k * Math.sqrt(i + .5), g = d.g.filter(function (q) { return q[2] === P[i][3]; })[0]; out[i] = [G.w / 2 + Math.cos(a) * r * Math.min(1.9, (G.w - 24) / (2 * R)), G.h / 2 + Math.sin(a) * r, Math.max(2.4, k * .5), g[1]]; }
        return out;
      }
      var cw = G.w / d.g.length, groups = d.g.map(function (q) { var m = []; P.forEach(function (p, j) { if (p[d.f] === q[2]) m.push(j); }); return m.sort(function (x, y) { return P[y][1] - P[x][1]; }); });
      var most = Math.max.apply(null, groups.map(function (m) { return m.length; })), pitch = Math.min(19, Math.sqrt((cw - 14) * (G.h - 10) / most) * .97), per = Math.max(3, Math.floor((cw - 14) / pitch));
      while (Math.ceil(most / per) * pitch > G.h - 6) { pitch *= .97; per = Math.floor((cw - 14) / pitch); }
      groups.forEach(function (m, c) { m.forEach(function (j, k) { var n = Math.min(per, m.length), col = k % per; out[j] = [cw * c + cw / 2 + (col - (n - 1) / 2) * pitch, G.h - pitch / 2 - 2 - Math.floor(k / per) * pitch, pitch * .36, d.g[c][1]]; }); });
      return out;
    }
    function frame(now) {
      raf = 0; var c = G.c, el = reduced ? 1e6 : now - t0, busy = false; c.clearRect(0, 0, G.w, G.h);
      for (var i = 0; i < N; i++) {
        var k = clamp((el - (i % 97) * 5) / 1000), e = k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2, a = from[i], b = to[i]; if (k < 1) busy = true;
        c.fillStyle = "rgb(" + [0, 1, 2].map(function (q) { return Math.round(a[3][q] + (b[3][q] - a[3][q]) * e); }) + ")";
        c.beginPath(); c.arc(a[0] + (b[0] - a[0]) * e, a[1] + (b[1] - a[1]) * e, a[2] + (b[2] - a[2]) * e, 0, 7); c.fill();
      }
      if (busy) raf = requestAnimationFrame(frame); else from = to;
    }
    function show(v, now) {
      view = v; var d = V[v]; from = now || !to.length ? place(v) : to; to = place(v); t0 = performance.now();
      tabs.querySelectorAll("button").forEach(function (b, k) { b.setAttribute("aria-pressed", String(k === v)); });
      cols.textContent = ""; var said = [];
      d.g.forEach(function (q) { var n = P.filter(function (p) { return p[d.f] === q[2]; }).length; if (!d.one) { var li = document.createElement("li"), b = document.createElement("b"); b.textContent = n; li.appendChild(b); li.appendChild(document.createTextNode(q[0])); cols.appendChild(li); } said.push(n + " " + (q[0] || "not estimated").toLowerCase()); });
      cv.setAttribute("aria-label", d.t + ": " + said.join(", ")); if (!raf) raf = requestAnimationFrame(frame);
    }
    V.forEach(function (d, k) { var b = document.createElement("button"); b.type = "button"; b.textContent = d.t; b.addEventListener("click", function () { started = true; show(k); }); tabs.appendChild(b); });
    G = fit(cv); show(0, true);
    var w = G.w; new ResizeObserver(function () { if (cv.clientWidth === w) return; w = cv.clientWidth; G = fit(cv); show(view, true); }).observe(cv);
    seen(cv, function (v) { if (v && !started) { started = true; setTimeout(function () { if (view === 0) show(1); }, reduced ? 0 : 1400); } }, "-30% 0px -30% 0px");
  })();
})();

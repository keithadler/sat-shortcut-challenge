/* The shortcut challenge — charts and page behaviour.
   No dependencies. Every value comes from window.CHALLENGE_DATA, which docs/build_data.py
   generates from the measurement files in results/ and challenge-runs/. */
(function () {
  "use strict";

  var D = window.CHALLENGE_DATA;
  var SVGNS = "http://www.w3.org/2000/svg";

  /* ── theme ─────────────────────────────────────────── */
  var root = document.documentElement;
  var stored = null;
  try { stored = localStorage.getItem("theme"); } catch (e) { /* private mode */ }
  if (stored) root.setAttribute("data-theme", stored);

  function currentTheme() {
    return root.getAttribute("data-theme") ||
      (window.matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark");
  }
  function paintToggle() {
    var icon = document.querySelector("[data-theme-icon]");
    if (icon) icon.textContent = currentTheme() === "light" ? "☾" : "☀";
  }
  var toggle = document.getElementById("theme");
  if (toggle) {
    toggle.addEventListener("click", function () {
      var next = currentTheme() === "light" ? "dark" : "light";
      root.setAttribute("data-theme", next);
      try { localStorage.setItem("theme", next); } catch (e) { /* ignore */ }
      paintToggle();
      drawAll();
    });
  }
  paintToggle();

  /* ── helpers ───────────────────────────────────────── */
  function el(name, attrs, text) {
    var n = document.createElementNS(SVGNS, name);
    for (var k in attrs) if (attrs[k] !== null && attrs[k] !== undefined) n.setAttribute(k, attrs[k]);
    if (text !== undefined) n.textContent = text;
    return n;
  }
  function css(name) {
    return getComputedStyle(root).getPropertyValue(name).trim();
  }
  function fmt(n) {
    if (n >= 1000) return Math.round(n / 1000) + "," + String(Math.round(n) % 1000).padStart(3, "0");
    if (n >= 100) return String(Math.round(n));
    if (n >= 10) return n.toFixed(1).replace(/\.0$/, "");
    if (n >= 1) return n.toFixed(2).replace(/0$/, "").replace(/\.$/, "");
    return n.toFixed(2);
  }
  function secs(s) {
    if (s >= 1) return fmt(s) + " s";
    var ms = s * 1000;                       // the shortcuts are often well under a millisecond
    if (ms >= 10) return Math.round(ms) + " ms";
    if (ms >= 1) return ms.toFixed(1) + " ms";
    return ms.toFixed(2) + " ms";
  }

  /* ── tooltip ───────────────────────────────────────── */
  var tip = document.createElement("div");
  tip.className = "tip";
  document.body.appendChild(tip);
  function showTip(evt, html) {
    tip.innerHTML = html;
    tip.classList.add("on");
    var pad = 14, w = tip.offsetWidth, h = tip.offsetHeight;
    var x = evt.clientX + pad, y = evt.clientY + pad;
    if (x + w > window.innerWidth - 8) x = evt.clientX - w - pad;
    if (y + h > window.innerHeight - 8) y = evt.clientY - h - pad;
    tip.style.left = x + "px";
    tip.style.top = y + "px";
  }
  function hideTip() { tip.classList.remove("on"); }
  function bindTip(node, html) {
    node.addEventListener("mousemove", function (e) { showTip(e, html); });
    node.addEventListener("mouseleave", hideTip);
    node.addEventListener("focus", function () { showTip({ clientX: node.getBoundingClientRect().x, clientY: node.getBoundingClientRect().y }, html); });
    node.addEventListener("blur", hideTip);
  }

  /* ── log scale axis ────────────────────────────────── */
  function logTicks(min, max) {
    var out = [], e = Math.floor(Math.log10(min));
    for (; Math.pow(10, e) <= max * 1.0001; e++) {
      var base = Math.pow(10, e);
      if (base >= min * 0.999) out.push(base);
      [2, 5].forEach(function (m) {
        if (base * m >= min * 0.999 && base * m <= max * 1.0001) out.push(base * m);
      });
    }
    return out;
  }
  function tickLabel(v) {
    if (v >= 1000000) return (v / 1000000) + "M";
    if (v >= 1000) return (v / 1000) + "k";
    if (v >= 1) return String(v);
    return String(v);
  }

  /* ── chart 1: speedup against instance size ────────── */
  // Two palettes: the dark one is tuned for a dark panel, the light one darkened so that
  // every series keeps its contrast on white (the yellow especially).
  var PALETTES = {
    dark: {
      "Tseitin XOR": "#4cc2ff", "Pigeonhole": "#b08cf5", "Mutilated chessboard": "#45d49a",
      "Multiplier equivalence": "#f5884d", "Adder equivalence": "#f2d45c",
      "Hamiltonian cycle": "#ff7ba6", "XOR plus clauses": "#8fb6ff", "Random 3-SAT": "#9aa7b8"
    },
    light: {
      "Tseitin XOR": "#0b78c4", "Pigeonhole": "#6d41c8", "Mutilated chessboard": "#0f8a5f",
      "Multiplier equivalence": "#d4620f", "Adder equivalence": "#9a7700",
      "Hamiltonian cycle": "#c63070", "XOR plus clauses": "#3f63c8", "Random 3-SAT": "#5d6b7d"
    }
  };
  var FAMILY_COLORS = PALETTES.dark;

  function drawScatter() {
    var host = document.getElementById("chart-scatter");
    if (!host) return;
    host.innerHTML = "";
    FAMILY_COLORS = PALETTES[currentTheme()] || PALETTES.dark;

    var rows = D.tier1.filter(function (r) {
      return r.specialised_ms && r.kissat_ms;
    }).map(function (r) {
      return {
        name: r.instance,
        family: r.family,
        size: r.clauses,
        ratio: r.kissat_ms / r.specialised_ms,
        bound: r.kissat_timeout,
        spec: r.specialised_ms,
        kissat: r.kissat_ms,
        limit: r.limit_s,
        method: r.method
      };
    });

    var W = 920, H = 470, L = 66, R = 26, T = 22, B = 56;
    var iw = W - L - R, ih = H - T - B;
    var svg = el("svg", { viewBox: "0 0 " + W + " " + H, role: "presentation" });

    var xMin = 60, xMax = 160000;      // clauses
    var yMin = 0.1, yMax = 40000;      // speedup factor
    var lx = function (v) { return L + (Math.log10(v) - Math.log10(xMin)) / (Math.log10(xMax) - Math.log10(xMin)) * iw; };
    var ly = function (v) { return T + ih - (Math.log10(v) - Math.log10(yMin)) / (Math.log10(yMax) - Math.log10(yMin)) * ih; };

    // grid + axes
    logTicks(yMin, yMax).forEach(function (v) {
      svg.appendChild(el("line", { x1: L, x2: L + iw, y1: ly(v), y2: ly(v), class: "ax-grid" }));
      svg.appendChild(el("text", { x: L - 10, y: ly(v) + 4, class: "ax-text", "text-anchor": "end" }, tickLabel(v) + "×"));
    });
    logTicks(xMin, xMax).forEach(function (v) {
      svg.appendChild(el("line", { x1: lx(v), x2: lx(v), y1: T, y2: T + ih, class: "ax-grid" }));
      svg.appendChild(el("text", { x: lx(v), y: T + ih + 20, class: "ax-text", "text-anchor": "middle" }, tickLabel(v)));
    });
    svg.appendChild(el("line", { x1: L, x2: L + iw, y1: T + ih, y2: T + ih, class: "ax-line" }));
    svg.appendChild(el("line", { x1: L, x2: L, y1: T, y2: T + ih, class: "ax-line" }));
    svg.appendChild(el("text", { x: L + iw / 2, y: H - 10, class: "ax-label", "text-anchor": "middle" }, "clauses in the instance"));
    svg.appendChild(el("text", { x: 16, y: T + ih / 2, class: "ax-label", "text-anchor": "middle",
      transform: "rotate(-90 16 " + (T + ih / 2) + ")" }, "shortcut speedup over Kissat"));

    // parity line at 1x
    svg.appendChild(el("line", { x1: L, x2: L + iw, y1: ly(1), y2: ly(1), class: "parity" }));
    svg.appendChild(el("text", { x: L + iw - 6, y: ly(1) - 9, class: "parity-text", "text-anchor": "end" }, "no gain — same speed as Kissat"));

    rows.forEach(function (r) {
      var color = FAMILY_COLORS[r.family] || css("--ink-3");
      var x = lx(Math.min(Math.max(r.size, xMin), xMax));
      var y = ly(Math.min(Math.max(r.ratio, yMin), yMax));
      var g = el("g", {});
      if (r.bound) {
        g.appendChild(el("path", {
          d: "M" + x + " " + (y - 9) + " l0 -13 m-4 5 l4 -5 l4 5",
          stroke: color, fill: "none", "stroke-width": 1.4, "stroke-linecap": "round", opacity: .85
        }));
      }
      var dot = el("circle", {
        cx: x, cy: y, r: 5.5, class: "pt",
        fill: r.bound ? "none" : color,
        stroke: color, "stroke-width": r.bound ? 2 : 1.2,
        "fill-opacity": .85, tabindex: "0"
      });
      bindTip(dot,
        "<b>" + r.name + "</b>" +
        "<div class='row'><span>speedup</span><em>" + fmt(r.ratio) + "×" + (r.bound ? " (at least)" : "") + "</em></div>" +
        "<div class='row'><span>shortcut</span><em>" + secs(r.spec / 1000) + "</em></div>" +
        "<div class='row'><span>Kissat</span><em>" + (r.bound ? "> " + r.limit + " s" : secs(r.kissat / 1000)) + "</em></div>" +
        "<div class='row'><span>clauses</span><em>" + r.size.toLocaleString("en") + "</em></div>" +
        (r.method ? "<div class='row'><span>method</span><em>" + r.method + "</em></div>" : ""));
      g.appendChild(dot);
      svg.appendChild(g);
    });

    host.appendChild(svg);

    var legend = document.getElementById("legend-families");
    if (legend) {
      legend.innerHTML = "";
      var seen = {};
      rows.forEach(function (r) { seen[r.family] = true; });
      Object.keys(FAMILY_COLORS).filter(function (f) { return seen[f]; }).forEach(function (f) {
        var s = document.createElement("span");
        s.innerHTML = "<i style='background:" + FAMILY_COLORS[f] + "'></i>" + f;
        legend.appendChild(s);
      });
    }
  }

  /* ── chart 2: Tier 3 ───────────────────────────────── */
  function drawTier3() {
    var host = document.getElementById("chart-tier3");
    if (!host) return;
    host.innerHTML = "";

    var W = 760, H = 250, L = 56, R = 108, T = 16, B = 42;
    var iw = W - L - R, ih = H - T - B;
    var svg = el("svg", { viewBox: "0 0 " + W + " " + H, role: "presentation" });

    var ns = [300, 350, 400, 450, 500];
    var yMin = 0.05, yMax = 400;
    var lx = function (n) { return L + (ns.indexOf(n) + 0.5) / ns.length * iw; };
    var ly = function (v) { return T + ih - (Math.log10(v) - Math.log10(yMin)) / (Math.log10(yMax) - Math.log10(yMin)) * ih; };

    logTicks(yMin, yMax).forEach(function (v) {
      if (![0.1, 1, 10, 100].includes(v)) return;
      svg.appendChild(el("line", { x1: L, x2: L + iw, y1: ly(v), y2: ly(v), class: "ax-grid" }));
      svg.appendChild(el("text", { x: L - 9, y: ly(v) + 4, class: "ax-text", "text-anchor": "end" }, tickLabel(v) + "s"));
    });
    ns.forEach(function (n) {
      svg.appendChild(el("text", { x: lx(n), y: T + ih + 19, class: "ax-text", "text-anchor": "middle" }, "n=" + n));
    });
    svg.appendChild(el("line", { x1: L, x2: L + iw, y1: T + ih, y2: T + ih, class: "ax-line" }));

    // the 300 s limit
    svg.appendChild(el("line", { x1: L, x2: L + iw, y1: ly(300), y2: ly(300), class: "parity" }));
    svg.appendChild(el("text", { x: L + 4, y: ly(300) - 7, class: "parity-text", "text-anchor": "start" }, "300 s limit"));

    var jitter = {};
    D.tier3.forEach(function (r) {
      jitter[r.n] = (jitter[r.n] || 0) + 1;
      var off = (jitter[r.n] - 3) * 11;
      var x = lx(r.n) + off;
      var solved = r.kissat_solved;
      var color = !solved ? css("--warn") : (r.answer === "UNSAT" ? css("--cadical") : css("--ok"));
      var y = ly(solved ? Math.max(r.kissat_s, yMin) : 300);
      var dot = el("circle", {
        cx: x, cy: y, r: 5, class: "pt", fill: solved ? color : "none",
        stroke: color, "stroke-width": solved ? 1 : 2, "fill-opacity": .85, tabindex: "0"
      });
      bindTip(dot,
        "<b>" + r.instance + "</b>" +
        "<div class='row'><span>Kissat</span><em>" + (solved ? r.answer + " in " + secs(r.kissat_s) : "unsolved in 300 s") + "</em></div>" +
        (r.march_cu_s ? "<div class='row'><span>march_cu</span><em>UNSAT in " + secs(r.march_cu_s) + "</em></div>" : "") +
        (r.probsat ? "<div class='row'><span>probSAT</span><em>" + r.probsat.median_ms.toFixed(1) + " ms</em></div>" : ""));
      svg.appendChild(dot);

      if (r.march_cu_s) {
        var m = el("circle", { cx: x, cy: ly(r.march_cu_s), r: 3.4, fill: css("--kissat"), class: "pt", tabindex: "0" });
        bindTip(m, "<b>" + r.instance + "</b><div class='row'><span>march_cu -p</span><em>UNSAT in " + secs(r.march_cu_s) + "</em></div>");
        svg.appendChild(m);
      }
    });

    var key = [
      ["SAT (Kissat)", css("--ok"), true],
      ["UNSAT (Kissat)", css("--cadical"), true],
      ["unsolved", css("--warn"), false],
      ["march_cu -p", css("--kissat"), true]
    ];
    key.forEach(function (k, i) {
      var y = T + 10 + i * 19;
      svg.appendChild(el("circle", { cx: L + iw + 16, cy: y - 4, r: 4.5, fill: k[2] ? k[1] : "none", stroke: k[1], "stroke-width": k[2] ? 1 : 2 }));
      svg.appendChild(el("text", { x: L + iw + 26, y: y, class: "ax-text", "text-anchor": "start" }, k[0]));
    });

    host.appendChild(svg);
  }

  /* ── chart 3: Tier 4 ───────────────────────────────── */
  function drawTier4() {
    var host = document.getElementById("chart-tier4");
    if (!host) return;
    host.innerHTML = "";

    var W = 760, H = 250, L = 56, R = 108, T = 16, B = 42;
    var iw = W - L - R, ih = H - T - B;
    var svg = el("svg", { viewBox: "0 0 " + W + " " + H, role: "presentation" });

    var rounds = [13, 14, 15, 16, 17, 18, 19, 20];
    var yMin = 0.05, yMax = 400;
    var lx = function (r) { return L + (rounds.indexOf(r) + 0.5) / rounds.length * iw; };
    var ly = function (v) { return T + ih - (Math.log10(v) - Math.log10(yMin)) / (Math.log10(yMax) - Math.log10(yMin)) * ih; };

    [0.1, 1, 10, 100].forEach(function (v) {
      svg.appendChild(el("line", { x1: L, x2: L + iw, y1: ly(v), y2: ly(v), class: "ax-grid" }));
      svg.appendChild(el("text", { x: L - 9, y: ly(v) + 4, class: "ax-text", "text-anchor": "end" }, tickLabel(v) + "s"));
    });
    rounds.forEach(function (r) {
      svg.appendChild(el("text", { x: lx(r), y: T + ih + 19, class: "ax-text", "text-anchor": "middle" }, r));
    });
    svg.appendChild(el("text", { x: L + iw / 2, y: H - 6, class: "ax-label", "text-anchor": "middle" }, "SHA-256 rounds"));
    svg.appendChild(el("line", { x1: L, x2: L + iw, y1: T + ih, y2: T + ih, class: "ax-line" }));
    svg.appendChild(el("line", { x1: L, x2: L + iw, y1: ly(300), y2: ly(300), class: "parity" }));
    svg.appendChild(el("text", { x: L + 4, y: ly(300) - 7, class: "parity-text", "text-anchor": "start" }, "300 s limit"));

    // the wall: nothing solved at 19 or 20
    var wallX = (lx(18) + lx(19)) / 2;
    svg.appendChild(el("rect", { x: wallX, y: T, width: L + iw - wallX, height: ih, fill: css("--warn"), opacity: .07 }));
    svg.appendChild(el("text", { x: (wallX + L + iw) / 2, y: T + 18, class: "ax-text", "text-anchor": "middle", fill: css("--warn") }, "open"));

    var seen = {};
    D.tier4.forEach(function (r) {
      var k = r.rounds + ":" + r.free_bits;
      seen[k] = (seen[k] || 0) + 1;
      var x = lx(r.rounds) + (seen[k] - 2) * 9;
      var solved = r.kissat_solved;
      var color = r.free_bits === 512 ? css("--spec") : css("--ok");
      var y = ly(solved ? Math.max(r.kissat_s, yMin) : 300);
      var dot = el("circle", {
        cx: x, cy: y, r: 5, class: "pt", fill: solved ? color : "none",
        stroke: solved ? color : css("--warn"), "stroke-width": solved ? 1 : 2, "fill-opacity": .85, tabindex: "0"
      });
      bindTip(dot,
        "<b>" + r.instance + "</b>" +
        "<div class='row'><span>rounds</span><em>" + r.rounds + "</em></div>" +
        "<div class='row'><span>unknown bits</span><em>" + r.free_bits + "</em></div>" +
        "<div class='row'><span>Kissat</span><em>" + (solved ? "SAT in " + secs(r.kissat_s) : "unsolved in 300 s") + "</em></div>" +
        (r.hash_verified ? "<div class='row'><span>model</span><em>hash verified</em></div>" : ""));
      svg.appendChild(dot);
    });

    [["512 bits free", css("--spec")], ["64 bits free", css("--ok")], ["unsolved", css("--warn")]].forEach(function (k, i) {
      var y = T + 10 + i * 19;
      var hollow = k[0] === "unsolved";
      svg.appendChild(el("circle", { cx: L + iw + 16, cy: y - 4, r: 4.5, fill: hollow ? "none" : k[1], stroke: k[1], "stroke-width": hollow ? 2 : 1 }));
      svg.appendChild(el("text", { x: L + iw + 26, y: y, class: "ax-text", "text-anchor": "start" }, k[0]));
    });

    host.appendChild(svg);
  }

  /* ── numbers in the copy ───────────────────────────── */
  function fillStats() {
    var s = D.summary;
    var total = Object.keys(D.instance_counts).reduce(function (a, k) { return a + D.instance_counts[k]; }, 0);
    var certs = s.timed_frobenius_certified + s.timed_jksat_certified;

    var host = document.getElementById("hero-stats");
    if (host) {
      host.innerHTML = "";
      [["instances, all public", total],
       ["tiers, hardest last", 4],
       ["certificates checked", certs],
       ["solvers have answered", 2]].forEach(function (p) {
        var d = document.createElement("div");
        d.innerHTML = "<dt>" + p[0] + "</dt><dd>" + p[1] + "</dd>";
        host.appendChild(d);
      });
    }

    var maxRatio = D.tier1.reduce(function (m, r) {
      return (r.specialised_ms && r.kissat_ms) ? Math.max(m, r.kissat_ms / r.specialised_ms) : m;
    }, 0);
    var set = {
      "t3-solved": s.tier3_kissat_solved,
      "t4-solved": s.tier4_kissat_solved,
      "max-ratio": Math.round(maxRatio / 1000) + ",000×"
    };
    Object.keys(set).forEach(function (k) {
      var n = document.querySelector('[data-stat="' + k + '"]');
      if (n) n.textContent = set[k];
    });
  }

  /* ── nav highlight ─────────────────────────────────── */
  function nav() {
    var links = Array.prototype.slice.call(document.querySelectorAll(".topbar nav a"));
    var targets = links.map(function (a) { return document.querySelector(a.getAttribute("href")); });
    if (!("IntersectionObserver" in window)) return;
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (!e.isIntersecting) return;
        links.forEach(function (a, i) { a.classList.toggle("on", targets[i] === e.target); });
      });
    }, { rootMargin: "-45% 0px -50% 0px" });
    targets.forEach(function (t) { if (t) io.observe(t); });
  }

  /* ── go ────────────────────────────────────────────── */
  function drawAll() { drawScatter(); drawTier3(); drawTier4(); }

  if (!D) {
    console.error("data.js did not load; run: python3 docs/build_data.py");
    return;
  }
  fillStats();
  drawAll();
  nav();
  var mq = window.matchMedia("(prefers-color-scheme: light)");
  (mq.addEventListener ? mq.addEventListener.bind(mq, "change") : mq.addListener.bind(mq))(function () { paintToggle(); drawAll(); });
})();

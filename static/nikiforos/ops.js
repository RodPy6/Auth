/* nikiforos.vip, logo look: the typing «> nikiforos.vip» terminal, keyboard clicks,
   and the revolver click when the app wheel turns. Loaded after nikiforos.js.
   All sounds are made in the browser (Web Audio): there are no sound files. */
(function () {
  "use strict";
  var reduced = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---------- sound: browsers allow it only after the visitor touches the page ---------- */
  var audio = null;
  function unlock() {
    try {
      if (!audio) { var A = window.AudioContext || window.webkitAudioContext; if (A) audio = new A(); }
      if (audio && audio.state === "suspended") audio.resume();
    } catch (e) {}
  }
  ["pointerdown", "keydown", "touchstart"].forEach(function (ev) {
    addEventListener(ev, unlock, { capture: true, passive: true });
  });
  function running() { return audio && audio.state === "running"; }
  function noise(len, power) {
    var b = audio.createBuffer(1, Math.ceil(audio.sampleRate * len), audio.sampleRate), d = b.getChannelData(0);
    for (var i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / d.length, power);
    var src = audio.createBufferSource(); src.buffer = b; return src;
  }

  // a keyboard key: a short burst of noise through a filter ("back" and "space" sound a bit different)
  function keyClick(kind) {
    if (!running()) return;
    var t = audio.currentTime, len = kind === "space" ? 0.05 : 0.03;
    var src = noise(len, 3), f = audio.createBiquadFilter(), g = audio.createGain();
    f.type = "bandpass"; f.Q.value = 1.4;
    f.frequency.value = (kind === "space" ? 900 : kind === "back" ? 1500 : 2100) + Math.random() * 700;
    g.gain.setValueAtTime(kind === "space" ? 0.22 : 0.16, t); g.gain.exponentialRampToValueAtTime(0.001, t + len);
    src.connect(f); f.connect(g); g.connect(audio.destination); src.start(t);
  }

  // a revolver cylinder locking into place: soft tick of the pawl, then a sharp snap with a short steel ring
  function ratchet(t, strength) {
    var out = audio.createGain(); out.gain.value = 0.55 * strength; out.connect(audio.destination);
    var pre = noise(0.012, 4), bp = audio.createBiquadFilter(), pg = audio.createGain();
    bp.type = "bandpass"; bp.frequency.value = 1400; bp.Q.value = 2; pg.gain.value = 0.25;
    pre.connect(bp); bp.connect(pg); pg.connect(out); pre.start(t - 0.028);
    var snap = noise(0.009, 4), hp = audio.createBiquadFilter();
    hp.type = "highpass"; hp.frequency.value = 2800;
    snap.connect(hp); hp.connect(out); snap.start(t);
    [[2630, 0.18, 0.07], [4170, 0.12, 0.05], [6390, 0.07, 0.035], [1180, 0.10, 0.045]].forEach(function (p) {
      var o = audio.createOscillator(), g = audio.createGain();
      o.type = "sine"; o.frequency.value = p[0] * (0.985 + Math.random() * 0.03);
      g.gain.setValueAtTime(p[1], t); g.gain.exponentialRampToValueAtTime(0.0008, t + p[2]);
      o.connect(g); g.connect(out); o.start(t); o.stop(t + p[2] + 0.02);
    });
  }
  var lastRatchet = 0;
  function revolver(n) {
    if (!audio) return;
    if (!running()) { audio.resume().then(function () { revolver(n); }, function () {}); return; }
    n = Math.min(n, 6);
    var now = Math.max(audio.currentTime + 0.035, lastRatchet + 0.045), span = Math.min(0.42, 0.11 * n);
    for (var i = 0; i < n; i++) {
      var k = n === 1 ? 0 : i / (n - 1);
      lastRatchet = now + span * (1 - Math.pow(1 - k, 1.7));
      ratchet(lastRatchet, i === n - 1 ? 1 : 0.75);
    }
  }
  // the app wheel (nikiforos.js) fires this each time a new app reaches the middle
  document.addEventListener("nik:wheel-tick", function (e) {
    var n = Math.abs((e.detail && e.detail.steps) || 1);
    if (n) revolver(n);
  });

  /* ---------- the typing terminal ---------- */
  document.querySelectorAll("[data-term]").forEach(function (term) {
    var target = term.getAttribute("data-term") || "nikiforos.vip";
    var input = term.querySelector(".term__input"), mirror = term.querySelector(".term__mirror"),
        cursor = term.querySelector(".term__cursor");
    if (!input || !mirror) return;
    var typeTimer = 0, idleTimer = 0, last = input.value;

    function show(v) { input.value = v; mirror.textContent = v || "​"; last = v; }
    function typing(on) { if (cursor) cursor.classList.toggle("is-typing", on); }
    function stop() { clearTimeout(typeTimer); clearTimeout(idleTimer); typing(false); }
    // after 5 s of quiet: backspace whatever is wrong, then type the rest back, one key at a time
    function armIdle() { clearTimeout(idleTimer); idleTimer = setTimeout(auto, 5000); }
    function auto() {
      if (input.value === target) { typing(false); return; }
      typing(true);
      (function step() {
        var cur = input.value;
        if (cur !== target.slice(0, cur.length)) {
          show(cur.slice(0, -1)); keyClick("back");
          typeTimer = setTimeout(step, 40 + Math.random() * 35);
        } else if (cur.length < target.length) {
          var ch = target.charAt(cur.length);
          show(cur + ch); keyClick(ch === "." ? "space" : "key");
          typeTimer = setTimeout(step, 70 + Math.random() * 110 + (ch === "." ? 260 : Math.random() < 0.12 ? 240 : 0));
        } else {
          typing(false);
        }
      })();
    }

    input.addEventListener("focus", function () { stop(); if (cursor) cursor.classList.add("is-hidden"); armIdle(); });
    input.addEventListener("blur", function () { if (cursor) cursor.classList.remove("is-hidden"); armIdle(); });
    input.addEventListener("input", function () {
      var v = input.value;
      stop();
      keyClick(v.length < last.length ? "back" : v.slice(-1) === " " ? "space" : "key");
      show(v); armIdle();
    });
    input.addEventListener("keydown", function (e) {
      if (e.key === "Enter" || e.key === "Escape") { e.preventDefault(); input.blur(); }
    });

    // when the page opens, the name types itself in (people who prefer less motion just see it)
    if (!reduced) { show(""); typeTimer = setTimeout(auto, 650); }
    else show(target);
  });
})();

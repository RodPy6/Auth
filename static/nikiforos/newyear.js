/* New Year theme only (base.html loads this when theme == "newyear").
   - writes the coming year in gold and counts down to 1 January, 00:00, on the visitor's own clock
   - a click anywhere sends up a firework to that spot
   - at midnight the countdown turns into the greeting and fireworks fill the screen for one minute
   The canvas sits above the page but never takes clicks, so everything under it keeps working. */
(function () {
  "use strict";
  var box = document.getElementById("ny"); if (!box) return;
  var yearEl = box.querySelector("[data-ny-year]"), clockEl = box.querySelector("[data-ny-clock]");
  var en = (document.documentElement.lang || "el").slice(0, 2) === "en";
  var calm = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;

  // the year being celebrated: from July on it is next year, before that the one that just started
  var now = new Date();
  var year = now.getMonth() >= 6 ? now.getFullYear() + 1 : now.getFullYear();
  var midnight = new Date(year, 0, 1, 0, 0, 0, 0).getTime();
  var SHOW = 60000;                                   // how long the midnight fireworks last
  yearEl.textContent = year;

  /* ---------------- fireworks ---------------- */
  var cv = document.getElementById("ny-sky"), cx = cv.getContext("2d");
  var W = 0, H = 0, dpr = 1, rockets = [], sparks = [], running = false, last = 0;
  var GOLD = ["#ffe9b0", "#f3cf7a", "#d9b464", "#fff6dc", "#ffffff"];
  var PARTY = GOLD.concat(["#ff7a7a", "#7ad7ff", "#c59bff", "#8dffb5", "#ffb15e", "#ff8fd1"]);

  function size() {
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    W = innerWidth; H = innerHeight;
    cv.width = W * dpr; cv.height = H * dpr; cx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  function pick(a) { return a[(Math.random() * a.length) | 0]; }

  // a rocket climbs from the bottom edge to (x, y), then bursts
  function launch(x, y, colours, big) {
    var x0 = x + (Math.random() - .5) * 120, T = .55 + Math.random() * .25;
    rockets.push({ x: x0, y: H + 10, x0: x0, tx: x, ty: y, t: 0, T: T, colours: colours, big: big });
    start();
  }
  function burst(x, y, colours, big) {
    var n = big ? 110 : 70, c = pick(colours), c2 = Math.random() < .5 ? pick(colours) : c;
    var speed = (big ? 300 : 230) * (.8 + Math.random() * .5), ring = Math.random() < .25;
    if (sparks.length > 2600) n = 30;                 // never let a busy sky slow the page down
    for (var i = 0; i < n; i++) {
      var a = Math.random() * Math.PI * 2, v = ring ? speed * .9 : speed * Math.pow(Math.random(), .45);
      sparks.push({ x: x, y: y, vx: Math.cos(a) * v, vy: Math.sin(a) * v, life: 0,
                    ttl: .9 + Math.random() * .9, c: i % 3 ? c : c2, r: 1 + Math.random() * 1.6 });
    }
  }
  function frame(ts) {
    var dt = Math.min((ts - last) / 1000 || 0, .05); last = ts;
    cx.clearRect(0, 0, W, H);
    cx.globalCompositeOperation = "lighter";
    var i, r, s;
    for (i = rockets.length - 1; i >= 0; i--) {
      r = rockets[i]; r.t += dt;
      var k = Math.min(r.t / r.T, 1), e = 1 - (1 - k) * (1 - k);        // slows as it reaches the top
      r.x = r.x0 + (r.tx - r.x0) * e; r.y = (H + 10) + (r.ty - (H + 10)) * e;
      cx.globalAlpha = .9; cx.fillStyle = "#fff3cf";
      cx.beginPath(); cx.arc(r.x, r.y, 2, 0, 6.3); cx.fill();
      cx.globalAlpha = .35; cx.beginPath(); cx.arc(r.x, r.y + 9, 1.5, 0, 6.3); cx.fill();
      if (k >= 1) { rockets.splice(i, 1); burst(r.tx, r.ty, r.colours, r.big); }
    }
    for (i = sparks.length - 1; i >= 0; i--) {
      s = sparks[i]; s.life += dt;
      if (s.life >= s.ttl) { sparks.splice(i, 1); continue; }
      s.vx *= 1 - 1.6 * dt; s.vy = s.vy * (1 - 1.6 * dt) + 150 * dt;   // air drag, then gravity
      s.x += s.vx * dt; s.y += s.vy * dt;
      var left = 1 - s.life / s.ttl;
      cx.globalAlpha = left * (left < .35 && Math.random() < .3 ? .3 : 1);   // flicker as they die
      cx.fillStyle = s.c;
      cx.beginPath(); cx.arc(s.x, s.y, s.r * (.5 + left * .7), 0, 6.3); cx.fill();
    }
    cx.globalAlpha = 1;
    if (rockets.length || sparks.length || partyUntil > Date.now()) requestAnimationFrame(frame);
    else { running = false; cx.clearRect(0, 0, W, H); }
  }
  function start() { if (!running) { running = true; last = performance.now(); requestAnimationFrame(frame); } }

  size(); addEventListener("resize", size);

  // a click anywhere: one firework where you clicked (typing in a field stays quiet)
  document.addEventListener("pointerdown", function (e) {
    if (calm || (e.button && e.button !== 0)) return;
    if (e.target.closest && e.target.closest("input, textarea, select")) return;
    launch(e.clientX, e.clientY, partyUntil > Date.now() ? PARTY : GOLD, false);
  }, { passive: true });

  /* ---------------- midnight: one minute of fireworks everywhere ---------------- */
  var partyUntil = 0, partyTimer = null;
  function party(ms) {
    if (calm || partyTimer) return;
    partyUntil = Date.now() + ms;
    document.body.classList.add("ny-party");
    start();
    partyTimer = setInterval(function () {
      if (Date.now() >= partyUntil) {
        clearInterval(partyTimer); partyTimer = null; document.body.classList.remove("ny-party"); return;
      }
      if (document.hidden) return;
      var n = 1 + ((Math.random() * 3) | 0);
      for (var i = 0; i < n; i++) launch(W * (.06 + Math.random() * .88), H * (.08 + Math.random() * .5), PARTY, Math.random() < .5);
    }, 170);
  }

  /* ---------------- countdown ---------------- */
  function two(n) { return (n < 10 ? "0" : "") + n; }
  function tick() {
    var left = midnight - Date.now();
    if (left <= 0) {
      box.classList.add("ny--arrived");
      clockEl.textContent = en ? "Happy New Year!" : "Καλή χρονιά!";
      if (-left < SHOW) party(SHOW + left);            // also if the page is opened during that first minute
      return false;
    }
    var s = Math.ceil(left / 1000), d = Math.floor(s / 86400);
    var h = Math.floor(s % 86400 / 3600), m = Math.floor(s % 3600 / 60);
    var days = d ? d + " " + (en ? (d === 1 ? "day" : "days") : (d === 1 ? "μέρα" : "μέρες")) + "  " : "";
    clockEl.textContent = days + two(h) + ":" + two(m) + ":" + two(s % 60);
    return true;
  }
  if (tick()) var timer = setInterval(function () { if (!tick()) clearInterval(timer); }, 250);
  box.hidden = false;
})();

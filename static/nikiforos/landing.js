/* Landing page: things move as you scroll.
   For every [data-scroll-row] this writes two CSS numbers that landing.css turns into movement:
     --p  0 → 1 while the row comes into the screen (eased)
     --d -1 → 1 while the row crosses the screen
   and --s on <body>: how many pixels the page has scrolled (hero photo, background lights).
   The numbers glide towards their targets instead of jumping, so the motion stays smooth
   with a mouse wheel too. Visitors who asked their device for less motion get a still page. */
(function () {
  "use strict";
  var still = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;

  // the "scroll down" pill: a tap glides to the story; it hides once the visitor has started scrolling
  var cue = document.querySelector("[data-scroll-cue]");
  if (cue) {
    var mark = function () { document.body.classList.toggle("is-scrolled", scrollY > 90); };
    addEventListener("scroll", mark, { passive: true }); mark();
    cue.addEventListener("click", function (e) {
      var to = document.getElementById("story"); if (!to) return;
      e.preventDefault();
      scrollTo({ top: to.getBoundingClientRect().top + scrollY - 20, behavior: still ? "auto" : "smooth" });
    });
  }
  // a diagram opens large on click (or Enter / Space): the drawing itself moves into the dialog and back,
  // so there is one copy and its lines keep running
  var box = document.getElementById("dgbox"), home = null;
  if (box && box.showModal) {
    var body = box.querySelector("[data-dgbox-body]");
    var open = function (card) {
      var svg = card.querySelector("svg.dg"); if (!svg || box.open) return;
      home = card; card.style.minHeight = card.offsetHeight + "px";      // the page keeps its shape while it is away
      body.appendChild(svg); box.showModal(); body.scrollLeft = 0; body.scrollTop = 0;
    };
    var back = function () { var svg = body.querySelector("svg.dg"); if (svg && home) { home.insertBefore(svg, home.firstChild); home.style.minHeight = ""; home.focus({ preventScroll: true }); } home = null; };
    [].forEach.call(document.querySelectorAll("[data-dg]"), function (card) {
      card.addEventListener("click", function () { open(card); });
      card.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); open(card); } });
    });
    box.addEventListener("close", back);
    box.addEventListener("click", function (e) { if (e.target === box || (e.target.closest && e.target.closest("[data-dgbox-close]"))) box.close(); });
  }

  // the developer's photo opens large on click
  var pbox = document.getElementById("photobox"), pbtn = document.querySelector("[data-photo]");
  if (pbox && pbox.showModal && pbtn) {
    pbtn.addEventListener("click", function () { if (!pbox.open) pbox.showModal(); });
    pbox.addEventListener("click", function (e) { if (e.target === pbox || (e.target.closest && e.target.closest("[data-photobox-close]"))) pbox.close(); });
    pbox.addEventListener("close", function () { pbtn.focus({ preventScroll: true }); });
  }

  if (still) return;
  var rows = [].slice.call(document.querySelectorAll("[data-scroll-row]"));
  if (!rows.length) return;

  var items = rows.map(function (el) { return { el: el, top: 0, h: 0, p: 0, d: -1, tp: 0, td: -1 }; });
  var vh = innerHeight, s = scrollY, ts = s, ticking = false;

  // where each row sits on the page; rows themselves never move (only what is inside them), so this stays true
  function measure() {
    vh = innerHeight;
    var y = scrollY;
    items.forEach(function (it) { var r = it.el.getBoundingClientRect(); it.top = r.top + y; it.h = r.height; });
  }
  function clamp(v, a, b) { return v < a ? a : v > b ? b : v; }
  function ease(t) { return 1 - Math.pow(1 - t, 3); }

  function targets() {
    ts = scrollY;
    items.forEach(function (it) {
      var seen = ts + vh - it.top;                                   // pixels of the row above the bottom edge
      it.tp = ease(clamp(seen / Math.min(vh * .62, it.h + vh * .25), 0, 1));
      it.td = clamp((ts + vh / 2 - (it.top + it.h / 2)) / (vh / 2 + it.h / 2), -1, 1);
    });
  }
  function frame() {
    var moving = false, k = .14;
    s += (ts - s) * k; if (Math.abs(ts - s) > .3) moving = true; else s = ts;
    document.body.style.setProperty("--s", s.toFixed(1));
    items.forEach(function (it) {
      it.p += (it.tp - it.p) * k; it.d += (it.td - it.d) * k;
      if (Math.abs(it.tp - it.p) > .001 || Math.abs(it.td - it.d) > .001) moving = true;
      else { it.p = it.tp; it.d = it.td; }
      it.el.style.setProperty("--p", it.p.toFixed(4));
      it.el.style.setProperty("--d", it.d.toFixed(4));
    });
    if (moving) requestAnimationFrame(frame); else ticking = false;
  }
  function kick() { targets(); if (!ticking) { ticking = true; requestAnimationFrame(frame); } }

  measure(); targets();
  // rows already on screen when the page opens start in place instead of flying in late
  items.forEach(function (it) { if (it.top < scrollY + vh * .2) { it.p = it.tp; it.d = it.td; } });
  document.documentElement.classList.add("js-scroll");
  kick();

  addEventListener("scroll", kick, { passive: true });
  addEventListener("resize", function () { measure(); kick(); });
  addEventListener("load", function () { measure(); kick(); });
  // pictures load late and change the page's height
  if (window.ResizeObserver) new ResizeObserver(function () { measure(); kick(); }).observe(document.body);
})();

/* nikiforos.vip — shared behaviour: language flags, flash-message toasts, password reveal, tabs, animated modals, endless app wheel. */

/* Greek -> English for strings made in JavaScript. base.html fills window.nikI18n from nikiforos_i18n.py
   (an empty table in Greek, so T() returns the Greek as written). */
window.T = function (text) {
  var d = window.nikI18n || {};
  return Object.prototype.hasOwnProperty.call(d, text) ? d[text] : text;
};

(function () {
  "use strict";
  var root = document.documentElement;
  var reduced = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---------- toasts: server flash() messages + window.nikToast() for fetch results ---------- */
  var toasts = document.getElementById("toasts");
  var ICONS = {
    error: '<svg class="toast__icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7.5v5.5"/><path d="M12 16.5h.01"/></svg>',
    success: '<svg class="toast__icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="m8 12.5 2.6 2.6L16 9.5"/></svg>',
    info: '<svg class="toast__icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 11v5.5"/><path d="M12 7.5h.01"/></svg>'
  };
  function dismiss(el) {
    if (!el || el.classList.contains("is-leaving")) return;
    el.classList.add("is-leaving");
    setTimeout(function () { el.remove(); }, reduced ? 0 : 300);
  }
  function wire(el) {
    var btn = el.querySelector(".toast__close");
    if (btn) btn.addEventListener("click", function () { dismiss(el); });
    // success/info leave after 5 s, errors after 9 s; the timer pauses while the pointer or focus is on it
    var left = el.classList.contains("toast--error") ? 9000 : 5000, started = Date.now(), timer;
    function run() { started = Date.now(); timer = setTimeout(function () { dismiss(el); }, left); }
    function pause() { clearTimeout(timer); left = Math.max(1500, left - (Date.now() - started)); }
    el.addEventListener("mouseenter", pause); el.addEventListener("mouseleave", run);
    el.addEventListener("focusin", pause); el.addEventListener("focusout", run);
    run();
  }
  if (toasts) toasts.querySelectorAll(".toast").forEach(wire);
  window.nikToast = function (message, category) {
    if (!toasts) return;
    category = category === "success" || category === "error" ? category : "info";
    var el = document.createElement("div");
    el.className = "toast toast--" + category;
    el.innerHTML = ICONS[category] + '<span class="toast__msg"></span>' +
      '<button type="button" class="icon-btn toast__close" aria-label="' + T("Κλείσιμο") + '"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg></button>';
    el.querySelector(".toast__msg").textContent = message;
    toasts.appendChild(el);
    wire(el);
  };

  /* messages handed over by a page that already fetched them (the 403 invitation page after a
     correct password): show them here, once */
  try {
    var pending = JSON.parse(sessionStorage.getItem("nikPendingToasts") || "[]");
    sessionStorage.removeItem("nikPendingToasts");
    pending.forEach(function (t) { window.nikToast(t.message, t.category); });
  } catch (err) {}

  /* ---------- language flags: the clicked flag ripples like cloth, then the page reloads in that language.
     The new page's active flag settles with a smaller wave. ---------- */
  var WAVE_KEY = "nikLangWave";
  document.querySelectorAll("[data-lang-flag]").forEach(function (flag) {
    flag.addEventListener("click", function (e) {
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.button > 0) return;    // new tab etc.: just follow the link
      if (flag.classList.contains("is-active")) {                          // already this language: wave for fun, stay
        e.preventDefault();
        flag.classList.remove("is-waving"); void flag.offsetWidth; flag.classList.add("is-waving");
        return;
      }
      if (reduced) return;
      e.preventDefault();
      var href = flag.href;
      flag.parentNode.classList.add("is-switching");
      flag.classList.add("is-waving", "is-chosen");
      try { sessionStorage.setItem(WAVE_KEY, flag.getAttribute("data-lang-flag")); } catch (err) {}
      setTimeout(function () { location.href = href; }, 620);                // the wave keeps going while the next page loads
    });
    flag.addEventListener("animationend", function (e) {
      if (e.target === flag) flag.classList.remove("is-waving", "is-settling");
    });
  });
  try {
    var waved = sessionStorage.getItem(WAVE_KEY);
    if (waved) {
      sessionStorage.removeItem(WAVE_KEY);
      var landed = document.querySelector('[data-lang-flag="' + waved + '"].is-active');
      if (landed && !reduced) requestAnimationFrame(function () { landed.classList.add("is-settling"); });
    }
  } catch (err) {}

  /* ---------- show / hide password ---------- */
  document.querySelectorAll("[data-reveal]").forEach(function (btn) {
    var input = document.getElementById(btn.getAttribute("data-reveal"));
    if (!input) return;
    btn.addEventListener("click", function () {
      var show = input.type === "password";
      input.type = show ? "text" : "password";
      btn.setAttribute("aria-pressed", String(show));
      btn.setAttribute("aria-label", T(show ? "Απόκρυψη κωδικού" : "Εμφάνιση κωδικού"));
      btn.classList.toggle("is-on", show);
    });
  });

  /* ---------- tabs (log in / sign up / recover) ---------- */
  document.querySelectorAll("[role=tablist]").forEach(function (list) {
    var tabs = Array.prototype.slice.call(list.querySelectorAll("[role=tab]"));
    function select(tab, focus) {
      tabs.forEach(function (t) {
        var on = t === tab;
        t.setAttribute("aria-selected", String(on));
        t.tabIndex = on ? 0 : -1;
        var panel = document.getElementById(t.getAttribute("aria-controls"));
        if (panel) panel.hidden = !on;
      });
      if (focus) tab.focus();
      var hash = tab.getAttribute("data-hash");
      if (hash && history.replaceState) history.replaceState(null, "", "#" + hash);
    }
    tabs.forEach(function (tab, i) {
      tab.addEventListener("click", function () { select(tab, false); });
      tab.addEventListener("keydown", function (e) {
        var d = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
        if (d) { e.preventDefault(); select(tabs[(i + d + tabs.length) % tabs.length], true); }
      });
    });
    var fromHash = tabs.filter(function (t) { return t.getAttribute("data-hash") === location.hash.slice(1); })[0];
    if (fromHash) select(fromHash, false);
  });

  /* ---------- buttons show they are working after submit ---------- */
  document.querySelectorAll("form[data-busy]").forEach(function (form) {
    form.addEventListener("submit", function () {
      var b = form.querySelector("button[type=submit]");
      if (b) setTimeout(function () { b.disabled = true; }, 0);
    });
  });

  /* ---------- modals: open and close with an animation (a bottom sheet on phones) ---------- */
  var phone = window.matchMedia ? matchMedia("(max-width: 600px)") : { matches: false };
  function finishClose(d) {
    d.classList.remove("is-closing");
    d.style.transform = ""; d.style.transition = "";
    if (d.open) d.close();
    d.dispatchEvent(new CustomEvent("nik:closed"));
  }
  var nikModal = {
    open: function (d) {
      if (!d || d.open) return;
      d.classList.remove("is-closing");
      d.style.transform = "";
      if (d.showModal) d.showModal(); else d.setAttribute("open", "");
      d.dispatchEvent(new CustomEvent("nik:open"));
      var first = d.hasAttribute("data-views") ? null : d.querySelector("[autofocus]");
      if (!first) first = d.querySelector("[data-modal-close], [data-close-prefs]");
      if (first) first.focus({ preventScroll: true });
    },
    close: function (d) {
      if (!d || !d.open || d.classList.contains("is-closing")) return;
      if (reduced) { finishClose(d); return; }
      d.classList.add("is-closing");
      var done = false;
      function end(e) { if (e && e.target !== d) return; if (done) return; done = true; finishClose(d); }
      d.addEventListener("animationend", end);
      setTimeout(function () { end(); }, 420);   // safety net if animationend never fires
    }
  };
  window.nikModal = nikModal;

  document.querySelectorAll("dialog.modal").forEach(function (d) {
    d.addEventListener("cancel", function (e) {                                             // Esc: back one step, then close
      e.preventDefault();
      if (d._nikBack && d._nikBack()) return;
      nikModal.close(d);
    });
    d.addEventListener("click", function (e) {                                              // click outside the box
      if (e.target !== d) return;
      var r = d.getBoundingClientRect();
      if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) nikModal.close(d);
    });

    // phones: drag the sheet down by its handle or header to close it
    var startY = 0, dy = 0, lastY = 0, lastT = 0, v = 0, dragging = false, pid = null;
    d.addEventListener("pointerdown", function (e) {
      if (!phone.matches || e.button !== 0) return;
      if (!e.target.closest(".modal__grab, .modal__head") || e.target.closest("button, a, input, textarea, select")) return;
      dragging = true; pid = e.pointerId; startY = lastY = e.clientY; lastT = performance.now(); dy = 0; v = 0;
      d.style.transition = "none";
      try { d.setPointerCapture(pid); } catch (err) {}
    });
    d.addEventListener("pointermove", function (e) {
      if (!dragging || e.pointerId !== pid) return;
      var now = performance.now();
      v = (e.clientY - lastY) / Math.max(8, now - lastT);
      lastY = e.clientY; lastT = now;
      dy = Math.max(0, e.clientY - startY);
      d.style.transform = "translateY(" + dy + "px)";
    });
    function release() {
      if (!dragging) return;
      dragging = false;
      if (dy > Math.min(140, d.offsetHeight * 0.3) || v > 0.6) { nikModal.close(d); return; }
      d.style.transition = "transform .28s cubic-bezier(.2, .85, .25, 1)";
      d.style.transform = "";
    }
    d.addEventListener("pointerup", release);
    d.addEventListener("pointercancel", release);
  });

  /* ---------- steps inside one modal: sub-pages slide in from the right, with a back arrow ---------- */
  document.querySelectorAll("dialog[data-views]").forEach(function (d) {
    var box = d.querySelector(".views"), track = d.querySelector(".views__track");
    var views = Array.prototype.slice.call(d.querySelectorAll(".view"));
    var title = d.querySelector("[data-view-title]"), back = d.querySelector("[data-view-back]");
    var current = 0;
    // the sub-pages move with transforms only; never let the browser scroll the strip sideways (e.g. on focus)
    box.addEventListener("scroll", function () { if (box.scrollLeft) box.scrollLeft = 0; }, { passive: true });
    function fit() { box.style.height = views[current].offsetHeight + "px"; }
    function show(i, animate, focus) {
      current = i;
      if (!animate) { track.style.transition = "none"; box.style.transition = "none"; }
      track.style.transform = "translateX(" + (-100 * i) + "%)";
      views.forEach(function (v, j) { v.inert = j !== i; v.setAttribute("aria-hidden", String(j !== i)); });
      fit();
      if (title) {
        title.classList.add("is-swapping");
        setTimeout(function () { title.textContent = views[i].dataset.title || ""; title.classList.remove("is-swapping"); }, animate && !reduced ? 140 : 0);
      }
      if (back) back.hidden = i === 0;
      if (!animate) { box.offsetHeight; track.style.transition = ""; box.style.transition = ""; }
      if (focus) setTimeout(function () {
        var f = views[i].querySelector("[data-autofocus]") || views[i].querySelector("input:not([hidden]), textarea") || (i === 0 ? views[i].querySelector(".action") : back);
        if (f) f.focus();
      }, animate && !reduced ? 330 : 0);
    }
    function go(name) {
      var i = views.findIndex(function (v) { return v.dataset.view === name; });
      if (i >= 0) show(i, true, true);
    }
    d._nikBack = function () { if (current === 0) return false; show(0, true, true); return true; };
    d.querySelectorAll("[data-view-go]").forEach(function (b) { b.addEventListener("click", function () { go(b.getAttribute("data-view-go")); }); });
    d.querySelectorAll("[data-view-back]").forEach(function (b) { b.addEventListener("click", function () { d._nikBack(); }); });
    d.addEventListener("nik:open", function () { show(0, false, false); });
    d.addEventListener("nik:closed", function () { show(0, false, false); d.querySelectorAll("form").forEach(function (f) { f.reset(); }); });
    addEventListener("resize", function () { if (d.open) fit(); });
    if (window.ResizeObserver) new ResizeObserver(function () { if (d.open) fit(); }).observe(views[0]);
  });

  document.querySelectorAll("[data-modal-open]").forEach(function (b) {
    b.addEventListener("click", function () { nikModal.open(document.getElementById(b.getAttribute("data-modal-open"))); });
  });
  document.querySelectorAll("[data-modal-close]").forEach(function (b) {
    b.addEventListener("click", function () { nikModal.close(b.closest("dialog")); });
  });

  /* ---------- long lists inside modals fade at the bottom until you reach the end ---------- */
  document.querySelectorAll("[data-fade-list]").forEach(function (list) {
    function paint() { list.classList.toggle("is-end", list.scrollTop + list.clientHeight >= list.scrollHeight - 4); }
    list.addEventListener("scroll", paint, { passive: true });
    addEventListener("resize", paint);
    var d = list.closest("dialog");
    if (d && window.MutationObserver) new MutationObserver(paint).observe(d, { attributes: true, attributeFilter: ["open"] });
    paint();
  });

  /* ---------- app shelf: an endless, slightly curved wheel ---------- */
  document.querySelectorAll("[data-shelf]").forEach(function (track) {
    var originals = Array.prototype.slice.call(track.children);
    var n0 = originals.length;
    if (n0 < 2) return;                      // one app: a plain, still tile

    // repeat the apps so the wheel always has enough tiles to look endless
    originals.forEach(function (li, i) { li.dataset.orig = i; });
    var items = originals.slice();
    while (items.length < 7) {
      originals.forEach(function (li, i) {
        var c = li.cloneNode(true);
        c.dataset.orig = i;
        c.classList.add("is-clone");
        c.removeAttribute("id");
        c.querySelectorAll("[id]").forEach(function (el) { el.removeAttribute("id"); });
        c.querySelectorAll("[aria-describedby]").forEach(function (el) { el.removeAttribute("aria-describedby"); });
        c.querySelectorAll("a, button").forEach(function (el) { el.tabIndex = -1; });
        track.appendChild(c); items.push(c);
      });
    }
    var N = items.length;
    var shelf = track.closest(".shelf");
    if (shelf) shelf.classList.add("has-wheel");
    track.classList.add("is-wheel");

    var SP = 182, R = 760;                   // tile spacing (px) and wheel radius (px): bigger R = flatter curve
    var pos = 0, target = 0, vel = 0, raf = 0, dragging = false, moved = false, wheelTimer = 0;
    var lastCenter = 0;                      // which copy sits in the middle; each change fires "nik:wheel-tick" (ops.js plays a click)
    function wrap(o) { o = ((o % N) + N) % N; return o > N / 2 ? o - N : o; }
    function mod(a, m) { return ((a % m) + m) % m; }

    function layout() {
      var half = track.clientWidth / 2;
      var fadeStart = Math.max(40, half - 120), fadeEnd = half + 60;
      items.forEach(function (li, i) {
        var o = wrap(i - pos);
        var t = (o * SP) / R;                         // angle on the wheel
        var x = R * Math.sin(t), z = R * (1 - Math.cos(t)), y = o * o * 5;
        var d = Math.abs(x);
        var op = d <= fadeStart ? 1 : Math.max(0, 1 - (d - fadeStart) / (fadeEnd - fadeStart));
        li.style.transform = "translate3d(" + x.toFixed(1) + "px," + y.toFixed(1) + "px," + (-z).toFixed(1) + "px) rotateY(" + (t * 57.2958).toFixed(2) + "deg)";
        li.style.opacity = op.toFixed(3);
        li.style.visibility = op < 0.02 ? "hidden" : "visible";
        li.style.zIndex = String(200 - Math.round(Math.abs(o) * 10));
        li.classList.toggle("is-center", Math.abs(o) < 0.5);
      });
      var c = Math.round(pos);
      if (c !== lastCenter) {
        track.dispatchEvent(new CustomEvent("nik:wheel-tick", { bubbles: true, detail: { steps: c - lastCenter } }));
        lastCenter = c;
      }
    }
    function settle() {                               // keep the numbers small
      target = mod(Math.round(target), N); pos = target; lastCenter = Math.round(pos); layout();
    }
    function tick() {
      raf = 0;
      if (dragging) return;
      if (vel !== 0) {                                 // momentum after a flick
        pos += vel; vel *= 0.93;
        if (Math.abs(vel) < 0.012) { vel = 0; target = Math.round(pos); }
      } else {
        var diff = target - pos;
        if (Math.abs(diff) < 0.0015) { settle(); return; }
        pos += diff * 0.16;
      }
      layout();
      raf = requestAnimationFrame(tick);
    }
    function run() { if (!raf) raf = requestAnimationFrame(tick); }
    function go(steps) {
      vel = 0; target = Math.round(target) + steps;
      if (reduced) { settle(); return; }
      run();
    }
    function nearest(orig) {                          // closest copy of an app
      var best = null;
      items.forEach(function (li, i) {
        if (+li.dataset.orig !== orig) return;
        var o = wrap(i - target);
        if (best === null || Math.abs(o) < Math.abs(best)) best = o;
      });
      return Math.round(best || 0);
    }

    // mouse wheel / trackpad
    track.addEventListener("wheel", function (e) {
      var d = Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : e.deltaY;
      if (!d) return;
      e.preventDefault();
      if (e.deltaMode === 1) d *= 32;
      vel = 0; pos += d / SP * 0.8; target = pos; layout();
      clearTimeout(wheelTimer);
      wheelTimer = setTimeout(function () { target = Math.round(pos); if (reduced) settle(); else run(); }, 110);
    }, { passive: false });

    // drag / swipe with momentum
    var startX = 0, startPos = 0, lastX = 0, lastT = 0, pid = null;
    track.addEventListener("pointerdown", function (e) {
      if (e.button !== 0) return;
      dragging = true; moved = false; pid = e.pointerId;
      startX = lastX = e.clientX; startPos = pos; lastT = performance.now(); vel = 0;
    });
    track.addEventListener("pointermove", function (e) {
      if (!dragging || e.pointerId !== pid) return;
      var dx = e.clientX - startX;
      if (!moved && Math.abs(dx) > 5) {
        moved = true; track.classList.add("is-dragging");
        try { track.setPointerCapture(pid); } catch (err) {}
      }
      if (!moved) return;
      var now = performance.now(), dt = Math.max(8, now - lastT);
      vel = -((e.clientX - lastX) / SP) * (16 / dt);
      lastX = e.clientX; lastT = now;
      pos = startPos - dx / SP; target = pos; layout();
    });
    function release() {
      if (!dragging) return;
      dragging = false; track.classList.remove("is-dragging");
      if (reduced || Math.abs(vel) < 0.02) { vel = 0; target = Math.round(pos); }
      if (reduced) settle(); else run();
    }
    track.addEventListener("pointerup", release);
    track.addEventListener("pointercancel", release);
    track.addEventListener("lostpointercapture", release);

    // a click after a drag does nothing; a click on a side tile spins it to the middle
    track.addEventListener("click", function (e) {
      if (moved) { e.preventDefault(); e.stopPropagation(); moved = false; return; }
      var li = e.target.closest(".shelf__item"); if (!li) return;
      var o = wrap(items.indexOf(li) - target);
      if (Math.abs(o) >= 0.5) { e.preventDefault(); go(Math.round(o)); }
    }, true);

    // keyboard: Tab brings a tile to the middle, arrows spin the wheel
    track.addEventListener("focusin", function (e) {
      var li = e.target.closest(".shelf__item"); if (!li) return;
      var o = nearest(+li.dataset.orig);
      if (o) go(o);
    });
    track.addEventListener("keydown", function (e) {
      var d = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
      if (!d) return;
      e.preventDefault();
      go(d);                                           // spin, then focus the tile that lands in the middle
      var li = items[mod(Math.round(target), N)];
      li.style.visibility = "visible";
      var link = li.querySelector("a");
      if (link) link.focus({ preventScroll: true });
    });
    if (shelf) {
      var prev = shelf.querySelector("[data-wheel-prev]"), nxt = shelf.querySelector("[data-wheel-next]");
      if (prev) prev.addEventListener("click", function () { go(-1); });
      if (nxt) nxt.addEventListener("click", function () { go(1); });
    }
    // the wheel moves with transforms only; never let the browser scroll the row (e.g. when a tile gets focus)
    track.addEventListener("scroll", function () { if (track.scrollLeft) track.scrollLeft = 0; }, { passive: true });
    addEventListener("resize", layout);
    track.scrollLeft = 0;
    layout();
  });
})();

/* Home page polish (nikiforos_home.html):
   - the caption under the wheel always describes the app in the middle, with a button to open it
   - the background lights and the big artwork lean a little towards the pointer (or drift on phones)
   The wheel itself is still driven by nikiforos.js; this only watches which tile is in the middle. */
(function () {
  "use strict";
  var info = document.getElementById("app-info"), track = document.querySelector("[data-shelf]");
  if (info && track) {
    var nameEl = info.querySelector("[data-info-name]"), hostEl = info.querySelector("[data-info-host]"),
        descEl = info.querySelector("[data-info-desc]"), go = info.querySelector("[data-info-go]"), soon = info.querySelector("[data-info-soon]");
    var shown = null, swap = null;
    var show = function (li) {
      if (!li || li === shown) return;
      shown = li;
      info.classList.add("is-changing");                      // a short fade while the words change
      clearTimeout(swap);
      swap = setTimeout(function () {
        nameEl.textContent = li.dataset.appName || ""; hostEl.textContent = li.dataset.appHost || ""; descEl.textContent = li.dataset.appDesc || "";
        var url = li.dataset.appUrl;
        if (url) { go.setAttribute("href", url); go.hidden = false; soon.hidden = true; }
        else { go.removeAttribute("href"); go.hidden = true; soon.hidden = false; }
        info.classList.remove("is-changing");
      }, 140);
    };
    var centre = function () { show(track.querySelector(".shelf__item.is-center") || track.querySelector(".shelf__item")); };
    if (window.MutationObserver) new MutationObserver(centre).observe(track, { subtree: true, attributes: true, attributeFilter: ["class"] });
    centre();

    /* The app window: every app opens here first, from a tap on the tile in the middle or from the caption's
       «Άνοιγμα» (a tile at the side only rolls to the middle, as before). The app itself opens from the
       window's launch button. Without JavaScript the tiles and «Άνοιγμα» are plain links to the apps. */
    var box = document.getElementById("app-logo-modal");
    var openArt = function (li) {
      if (!box || !li) return false;
      var fig = box.querySelector(".applogo__art"); fig.hidden = !li.dataset.appArt;
      // a logo that isn't square (data-app-art-ratio="3 / 2") keeps its own shape
      var ratio = li.dataset.appArtRatio || "1"; fig.style.aspectRatio = ratio.replace("/", " / ");
      fig.style.setProperty("--r", ratio.split("/").reduce(function (a, b) { return parseFloat(a) / parseFloat(b); }));
      if (li.dataset.appArt) box.querySelector("[data-applogo-img]").src = li.dataset.appArt;
      box.querySelector("[data-applogo-img]").alt = li.dataset.appName || "";
      box.querySelector("[data-applogo-name]").textContent = li.dataset.appName || "";
      box.querySelector("[data-applogo-host]").textContent = li.dataset.appHost || "";
      box.querySelector("[data-applogo-desc]").textContent = li.dataset.appDesc || "";
      box.querySelector("[data-applogo-soon]").hidden = !!li.dataset.appUrl;
      // the launch button: the app's address; while the song plays it opens in a new tab like the tiles do
      var go = box.querySelector("[data-applogo-go]"), wait = box.querySelector("[data-applogo-wait]"), tileLink = li.querySelector("a[href]");
      if (li.dataset.appUrl) {
        go.href = li.dataset.appUrl; go.hidden = false; wait.hidden = true;
        if (tileLink && tileLink.target) { go.target = tileLink.target; go.rel = "noopener"; } else { go.removeAttribute("target"); go.removeAttribute("rel"); }
      } else { go.removeAttribute("href"); go.hidden = true; wait.hidden = false; }
      // apps that send the visitor's data elsewhere: the launch button waits for the box to be ticked
      var cons = box.querySelector("[data-applogo-consent]"), tick = cons.querySelector("input");
      var lock = function () { var off = !!li.dataset.appConsent && !tick.checked; go.classList.toggle("is-locked", off); go.setAttribute("aria-disabled", off ? "true" : "false"); };
      cons.hidden = !li.dataset.appConsent; tick.checked = false;
      cons.querySelector("[data-applogo-consent-text]").textContent = li.dataset.appConsent || "";
      tick.onchange = lock; lock();
      if (window.nikModal) nikModal.open(box); else box.showModal();
      return true;
    };
    if (box) box.querySelector("[data-applogo-go]").addEventListener("click", function (e) { if (this.classList.contains("is-locked")) { e.preventDefault(); var c = box.querySelector("[data-applogo-consent]"); c.classList.remove("is-nudged"); void c.offsetWidth; c.classList.add("is-nudged"); } });
    // the caption's «Άνοιγμα»: the window of the app in the middle
    go.addEventListener("click", function (e) { if (shown && openArt(shown)) e.preventDefault(); });
    // a tap on a tile: the wheel has already handled taps on side tiles (they roll to the middle and their
    // click is cancelled), so a click that reaches here is on the tile in the middle: open its window
    track.addEventListener("click", function (e) {
      if (e.defaultPrevented) return;
      var li = e.target.closest && e.target.closest(".shelf__item");
      if (li && openArt(li)) e.preventDefault();
    });
    track.addEventListener("keydown", function (e) {
      var li = e.target.closest && e.target.closest(".shelf__item");
      if ((e.key === "Enter" || e.key === " ") && li && openArt(li)) e.preventDefault();
    });
  }

  /* ---------- account modal: change password / username without leaving it ----------
     Forms marked data-inline are sent in the background (same route, same fields). Flask answers with a
     flash + redirect as always; here the page it lands on is read instead of shown:
       an error flash        -> it appears under the fields and you stay where you are
       back on this page     -> done: the modal closes, the success message shows, your name is refreshed
       anywhere else         -> the browser goes there (e.g. signed out)
     Two passwords that differ never leave the browser. */
  [].forEach.call(document.querySelectorAll("form[data-inline]"), function (form) {
    var errEl = form.querySelector("[data-form-error]"), matchEl = form.querySelector("[data-form-match]");
    var btn = form.querySelector("button[type=submit]");
    var p1 = form.querySelector("[name=password]"), p2 = form.querySelector("[name=password_check]");
    function say(msg) {
      if (!errEl) return;
      errEl.textContent = msg || ""; errEl.hidden = !msg;
      if (msg) { form.classList.remove("is-shake"); void form.offsetWidth; form.classList.add("is-shake"); }
      refit();
    }
    // the modal sizes itself to the page it shows (nikiforos.js does that on "resize"): tell it the form grew or shrank
    function refit() { try { window.dispatchEvent(new Event("resize")); } catch (e) {} }
    function differ() { return p1 && p2 && p2.value && p1.value !== p2.value; }
    function live() {
      if (!p1 || !p2) return;
      var was = matchEl ? matchEl.hidden : true;
      if (matchEl) matchEl.hidden = !(p2.value && p1.value === p2.value);
      if (matchEl && was !== matchEl.hidden) refit();
      p2.classList.toggle("is-wrong", !!differ());
      if (!differ() && errEl && errEl.textContent === form.dataset.msgMismatch) say("");
    }
    [].forEach.call(form.querySelectorAll("input"), function (i) { i.addEventListener("input", function () { if (p1) live(); if (errEl && !errEl.hidden && !differ()) say(""); }); });   // typing again clears the last message
    var modal = form.closest("dialog");
    if (modal) modal.addEventListener("nik:closed", function () { say(""); if (matchEl) matchEl.hidden = true; if (p2) p2.classList.remove("is-wrong"); });

    form.addEventListener("submit", function (e) {
      if (!window.fetch || !window.DOMParser) return;                 // very old browser: the plain form post
      e.preventDefault();
      if (form.classList.contains("is-sending")) return;
      if (differ()) { say(form.dataset.msgMismatch); p2.focus(); setTimeout(function () { if (btn) btn.disabled = false; }, 10); return; }
      say(""); form.classList.add("is-sending");
      fetch(form.action, { method: "POST", body: new FormData(form), credentials: "same-origin" })
        .then(function (r) { return r.text().then(function (html) { return { url: r.url, html: html }; }); })
        .then(function (res) {
          var page = new DOMParser().parseFromString(res.html, "text/html");
          var text = function (el) { return ((el.querySelector(".toast__msg") || el).textContent || "").trim(); };
          var errors = [].map.call(page.querySelectorAll(".toast--error"), text).filter(Boolean);
          if (errors.length) { say(errors.join(" ")); var first = form.querySelector("input:not([hidden])"); if (first) first.focus(); return; }
          var landed = document.createElement("a"); landed.href = res.url;
          if (landed.pathname !== location.pathname) { location.href = res.url; return; }   // not back here: follow it
          [].forEach.call(page.querySelectorAll(".toast"), function (t) {
            if (window.nikToast) window.nikToast(text(t), t.classList.contains("toast--success") ? "success" : "info");
          });
          // a new username shows everywhere it is written on this page
          [".who", ".home__hello"].forEach(function (q) { var now = document.querySelector(q), next = page.querySelector(q); if (now && next) now.innerHTML = next.innerHTML; });
          var nu = document.getElementById("new-username"), nn = page.getElementById("new-username"); if (nu && nn) nu.placeholder = nn.placeholder;
          form.reset(); live();
          if (modal && window.nikModal) window.nikModal.close(modal);
        })
        .catch(function () { form.submit(); })                          // no network answer: fall back to the plain post
        .then(function () { form.classList.remove("is-sending"); setTimeout(function () { if (btn) btn.disabled = false; }, 10); });
    });
  });

  // the admin button: the helmet nods and its night-vision tube snaps down, then the page opens.
  // New-tab clicks (Ctrl/⌘/middle click, or while the song plays) open at once and just play the animation.
  var admin = document.querySelector(".admin-link");
  if (admin) {
    var calm = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
    admin.addEventListener("click", function (e) {
      if (calm || admin.classList.contains("is-go")) return;
      admin.classList.add("is-go");
      var newTab = e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || admin.target === "_blank";
      if (newTab) { setTimeout(function () { admin.classList.remove("is-go"); }, 900); return; }
      e.preventDefault();
      var href = admin.href;
      setTimeout(function () { location.href = href; }, 460);
    });
    addEventListener("pageshow", function () { admin.classList.remove("is-go"); });   // coming back with the Back button
  }

  // lights and artwork lean towards the pointer; glides, never jumps
  if (window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  if (!(window.matchMedia && matchMedia("(hover: hover) and (pointer: fine)").matches)) { document.documentElement.classList.add("home-drift"); return; }
  var tx = 0, ty = 0, x = 0, y = 0, on = false, root = document.body;
  function frame() {
    x += (tx - x) * .07; y += (ty - y) * .07;
    root.style.setProperty("--mx", x.toFixed(4)); root.style.setProperty("--my", y.toFixed(4));
    if (Math.abs(tx - x) > .001 || Math.abs(ty - y) > .001) requestAnimationFrame(frame); else on = false;
  }
  addEventListener("pointermove", function (e) {
    tx = e.clientX / innerWidth * 2 - 1; ty = e.clientY / innerHeight * 2 - 1;
    if (!on) { on = true; requestAnimationFrame(frame); }
  }, { passive: true });
})();


/* The home page cards ("for you"): the pill that points down to them, and the cards arriving as they come
   into view. Without JavaScript the cards are simply there and the pill stays hidden. */
(function () {
  "use strict";
  var feed = document.getElementById("homefeed"), cue = document.querySelector("[data-feed-cue]");
  if (!feed) return;
  var calm = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
  var cards = [].slice.call(feed.querySelectorAll(".feed-card"));

  // cards below the fold wait out of sight and slide in when the visitor gets to them
  if ("IntersectionObserver" in window && !calm) {
    var below = cards.filter(function (c) { return c.getBoundingClientRect().top > innerHeight - 40; });
    below.forEach(function (c) { c.classList.add("is-waiting"); });
    var io = new IntersectionObserver(function (items) {
      items.forEach(function (it) { if (it.isIntersecting) { it.target.classList.remove("is-waiting"); it.target.classList.add("is-arriving"); io.unobserve(it.target); } });
    }, { rootMargin: "0px 0px -6% 0px", threshold: .08 });
    below.forEach(function (c) { io.observe(c); });
  }

  // the pill: shown while the last card is still under the bottom edge and the visitor hasn't scrolled yet
  if (!cue) return;
  function more() { var c = document.querySelectorAll("#homefeed .feed-card"), last = c[c.length - 1]; return !!last && last.getBoundingClientRect().bottom > innerHeight + 8; }
  var shown = false;
  function check() {
    var want = more() && scrollY < 60;
    if (want === shown) return; shown = want;
    if (want) { cue.hidden = false; requestAnimationFrame(function () { cue.classList.add("is-on"); }); }
    else { cue.classList.remove("is-on"); setTimeout(function () { if (!shown) cue.hidden = true; }, 400); }
  }
  setTimeout(check, 1400);                       // after the page has arrived
  addEventListener("scroll", check, { passive: true });
  addEventListener("resize", check);
  cue.addEventListener("click", function (e) {
    e.preventDefault();
    var y = (document.getElementById("homefeed") || feed).getBoundingClientRect().top + scrollY - 16;
    scrollTo({ top: y, behavior: calm ? "auto" : "smooth" });
  });
})();

/* the music button: the first time it starts, a short note under it says the apps will open in a new tab */
(function () {
  "use strict";
  var box = document.getElementById("player"), audio = document.getElementById("player-audio");
  if (!box || !audio || !box.classList.contains("player--mini")) return;
  var note = box.querySelector(".player__note"); if (!note) return;
  var hint = document.createElement("span"); hint.className = "player__hint"; hint.setAttribute("aria-hidden", "true"); hint.textContent = note.textContent;
  box.appendChild(hint);
  var said = false;
  audio.addEventListener("play", function () {
    if (said) return; said = true;
    hint.classList.add("is-on"); setTimeout(function () { hint.classList.remove("is-on"); }, 4200);
  });
})();

/* «nikiforos.vip» at the top left: on a narrow phone the letters get smaller so the whole name fits next to
   the buttons, instead of the last letters being cut off. Works for the typing terminal (logo look) and the
   neon script (Vice City). Re-measured when the screen turns and when the music button shows up. */
(function () {
  "use strict";
  var bar = document.querySelector(".page-home .topbar"); if (!bar) return;
  var el = bar.querySelector(".term, .brand"), act = bar.querySelector(".topbar__actions"); if (!el || !act) return;
  var field = el.querySelector(".term__field");
  var text = el.getAttribute("data-term") || el.textContent.trim();
  var probe = document.createElement("span");
  probe.setAttribute("aria-hidden", "true");
  probe.style.cssText = "position:absolute;left:-9999px;top:0;visibility:hidden;white-space:pre;pointer-events:none";
  document.body.appendChild(probe);
  function fit() {
    el.style.fontSize = ""; if (field) field.style.maxWidth = "";
    var cs = getComputedStyle(el), base = parseFloat(cs.fontSize);
    probe.style.font = cs.font; probe.style.letterSpacing = cs.letterSpacing; probe.style.wordSpacing = cs.wordSpacing;
    // the whole thing at full size: prompt + name + cursor for the terminal, just the name for the script
    probe.textContent = field ? "> " + text + "█" : text;
    var need = probe.getBoundingClientRect().width + (field ? 6 : 4);
    var gap = parseFloat(getComputedStyle(bar).columnGap) || 12;
    var room = bar.clientWidth - act.getBoundingClientRect().width - gap;
    if (room > 0 && need > room) el.style.fontSize = Math.max(10, Math.floor(base * room / need * 10) / 10) + "px";
    // the field gets whatever the prompt and the cursor leave, so typed text longer than the name stays inside
    if (field && room > 0) {
      var pr = el.querySelector(".brand__prompt"), cu = el.querySelector(".term__cursor");
      function w(n) { if (!n) return 0; var c = getComputedStyle(n); return n.getBoundingClientRect().width + parseFloat(c.marginLeft) + parseFloat(c.marginRight); }
      field.style.maxWidth = Math.max(40, Math.floor(room - w(pr) - w(cu) - 2)) + "px";
    }
  }
  fit();
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(fit);
  addEventListener("resize", fit);
  if (window.ResizeObserver) new ResizeObserver(fit).observe(act);
})();


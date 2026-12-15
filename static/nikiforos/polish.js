/* nikiforos.vip polish layer (with polish.css), on every page.
   Tabs (log in / sign up / recover): a thumb slides to the tab you pick, the form you switch to comes
   in from that side, and the panel's height glides to fit instead of jumping.
   The tabs themselves are still switched by nikiforos.js; this only watches and animates. */
(function () {
  "use strict";
  var calm = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;

  [].forEach.call(document.querySelectorAll("[role=tablist].tabs"), function (list) {
    var tabs = [].slice.call(list.querySelectorAll("[role=tab]"));
    if (!tabs.length) return;
    var thumb = document.createElement("span"); thumb.className = "tabs__thumb"; thumb.setAttribute("aria-hidden", "true");
    list.appendChild(thumb); list.classList.add("has-thumb");
    var panel = list.closest(".panel"), lastH = panel ? panel.offsetHeight : 0, current = -1, anim = null;

    function place() {
      var on = tabs.filter(function (t) { return t.getAttribute("aria-selected") === "true"; })[0] || tabs[0];
      thumb.style.setProperty("--tx", on.offsetLeft + "px"); thumb.style.setProperty("--tw", on.offsetWidth + "px");
      return tabs.indexOf(on);
    }
    function changed() {
      var i = place(); if (i === current) return;
      var dir = i > current ? "right" : "left", first = current < 0; current = i;
      if (first || calm) { if (panel) lastH = panel.offsetHeight; return; }
      var pane = document.getElementById(tabs[i].getAttribute("aria-controls"));
      if (pane) {
        pane.classList.remove("is-in-right", "is-in-left"); void pane.offsetWidth; pane.classList.add("is-in-" + dir);
        clearTimeout(pane._t); pane._t = setTimeout(function () { pane.classList.remove("is-in-right", "is-in-left"); }, 900);
      }
      if (panel && panel.animate) {                       // height: from where it was to where it now is
        if (anim) anim.cancel();
        var to = panel.offsetHeight;
        if (Math.abs(to - lastH) > 1) {
          panel.classList.add("is-resizing");
          anim = panel.animate([{ height: lastH + "px" }, { height: to + "px" }], { duration: 420, easing: "cubic-bezier(.3, 1.15, .45, 1)" });
          anim.onfinish = anim.oncancel = function () { panel.classList.remove("is-resizing"); };
        }
        lastH = to;
      }
    }
    current = place(); current = -1; changed();
    requestAnimationFrame(function () { list.classList.add("is-ready"); });
    if (window.MutationObserver) new MutationObserver(changed).observe(list, { subtree: true, attributes: true, attributeFilter: ["aria-selected"] });
    addEventListener("resize", function () { place(); if (panel) lastH = panel.offsetHeight; });
    // something inside grew or shrank on its own (the Turnstile check appearing): remember the new height
    if (panel && window.ResizeObserver) new ResizeObserver(function () { if (!panel.classList.contains("is-resizing")) lastH = panel.offsetHeight; }).observe(panel);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { place(); if (panel) lastH = panel.offsetHeight; });
  });
})();

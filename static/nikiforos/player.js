/* The song player on the home page.
   A browser stops a page's sound the moment that page is left, and the apps live on other addresses
   (ai. / url. …), so a song cannot follow you from page to page. Instead this page stays behind as
   the player: while the song plays, every app and link here opens in a NEW TAB, and the music keeps
   going in this one. Pause it and the links open normally again.
   Also: the phone's lock screen / headset buttons control it, and it remembers where the song was. */
(function () {
  "use strict";
  var box = document.getElementById("player"), audio = document.getElementById("player-audio"), btn = document.getElementById("player-toggle");
  if (!box || !audio || !btn) return;
  var KEY = "nik-song-time";

  // show the pill only when the song file is really there
  function ready() {
    if (!box.hidden) return;
    box.hidden = false;
    try { var t = parseFloat(sessionStorage.getItem(KEY)); if (t > 0 && t < audio.duration - 2) audio.currentTime = t; } catch (e) {}
    progress();
  }
  if (audio.readyState >= 1) ready(); else audio.addEventListener("loadedmetadata", ready);
  // the <audio> lists a few addresses (<source>); the browser tries them itself. The pill stays hidden if none exists.

  function progress() { box.style.setProperty("--played", audio.duration ? (audio.currentTime / audio.duration * 100).toFixed(2) : 0); }
  function remember() { try { sessionStorage.setItem(KEY, audio.currentTime); } catch (e) {} }

  // while it plays, links leave this tab alone
  function links(on) {
    [].forEach.call(document.querySelectorAll(".page a[href]"), function (a) {
      var href = a.getAttribute("href");
      if (!href || href.charAt(0) === "#" || /^(mailto|tel|javascript):/i.test(href)) return;
      if (on) {
        if (!a.hasAttribute("data-song-tab")) a.setAttribute("data-song-tab", a.getAttribute("target") || "");
        a.setAttribute("target", "_blank"); a.setAttribute("rel", "noopener");
      } else if (a.hasAttribute("data-song-tab")) {
        var was = a.getAttribute("data-song-tab");
        if (was) a.setAttribute("target", was); else { a.removeAttribute("target"); a.removeAttribute("rel"); }
        a.removeAttribute("data-song-tab");
      }
    });
  }
  function state() {
    var on = !audio.paused;
    box.classList.toggle("is-playing", on);
    btn.setAttribute("aria-pressed", on ? "true" : "false");
    btn.setAttribute("aria-label", on ? box.dataset.pause : box.dataset.play);
    links(on);
    if (navigator.mediaSession) navigator.mediaSession.playbackState = on ? "playing" : "paused";
  }

  btn.addEventListener("click", function () {
    if (audio.paused) { var p = audio.play(); if (p && p.catch) p.catch(function () {}); } else audio.pause();
  });
  audio.addEventListener("play", state);
  audio.addEventListener("pause", function () { state(); remember(); });
  audio.addEventListener("timeupdate", progress);
  addEventListener("pagehide", remember);

  // lock screen, headset and keyboard media keys
  if (navigator.mediaSession) {
    try {
      var title = box.querySelector(".player__title");
      navigator.mediaSession.metadata = new MediaMetadata({ title: title ? title.textContent : "nikiforos.vip", artist: "nikiforos.vip" });
      navigator.mediaSession.setActionHandler("play", function () { audio.play(); });
      navigator.mediaSession.setActionHandler("pause", function () { audio.pause(); });
    } catch (e) {}
  }
})();

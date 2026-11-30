/*
 * Language preference. Stores the visitor's language ("fr" or "en") in localStorage when a
 * language switch link is clicked. On the root page only (data-page="root"), redirects to the
 * remembered language, else to the browser language (French if it starts with "fr", else
 * English). Every other page is static and never redirects; without JavaScript the root
 * page offers both language links.
 */
(function () {
  "use strict";
  var KEY = "lang";
  var SUPPORTED = ["fr", "en"];

  function remember(lang) {
    try {
      localStorage.setItem(KEY, lang);
    } catch (e) {
      /* storage unavailable: ignore */
    }
  }

  function remembered() {
    try {
      var value = localStorage.getItem(KEY);
      return SUPPORTED.indexOf(value) !== -1 ? value : null;
    } catch (e) {
      return null;
    }
  }

  function preferred() {
    var list = navigator.languages && navigator.languages.length
      ? navigator.languages
      : [navigator.language || ""];
    var first = String(list[0] || "").toLowerCase();
    return first.indexOf("fr") === 0 ? "fr" : "en";
  }

  var root = document.documentElement;
  var links = document.querySelectorAll("[data-lang-switch]");
  for (var i = 0; i < links.length; i++) {
    links[i].addEventListener("click", function (event) {
      var lang = event.currentTarget.getAttribute("data-lang");
      if (lang) {
        remember(lang);
      }
    });
  }

  if (root.dataset.page === "root") {
    var base = root.dataset.baseUrl || "/";
    location.replace(base + (remembered() || preferred()) + "/");
  }
})();

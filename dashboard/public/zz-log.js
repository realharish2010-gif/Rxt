// Temporary, for checking only: one line per slow or moving frame, kept in localStorage so it survives a freeze.
(function () {
  var log = [], was = 0, wy = -1, q = new URLSearchParams(location.search), key = "zz-up";
  function say(t) { log.push(t); if (log.length > 220) log.splice(1, 1); localStorage.setItem(key, log.join("\n")); }
  say("real " + location.search + " " + innerWidth + "x" + innerHeight + " dpr " + devicePixelRatio);
  if (q.get("css")) { var st = document.createElement("style"); st.textContent = q.get("css"); document.documentElement.appendChild(st); }
  function lamp() { var d = document.querySelector(".lamp-disc"); return d ? (d.style.transform.match(/scale\(([^)]+)/) || [])[1] : "-"; }
  (function tick() { requestAnimationFrame(function () {
    var n = performance.now(), g = Math.round(n - was), y = Math.round(scrollY); was = n;
    if (Math.abs(y - wy) > 1 || g > 90) { say(y + " +" + g + " lamp " + lamp() + " ..."); setTimeout(function () { log[log.length - 1] = log[log.length - 1].replace(" ...", " script " + Math.round(performance.now() - n)); localStorage.setItem(key, log.join("\n")); }, 0); }
    wy = y; tick();
  }); })();
})();

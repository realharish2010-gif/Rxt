// TEMPORARY checks: opens every page in frames at several widths and lists what is wrong.
setTimeout(async function () {
  var q = new URLSearchParams(location.search), modes = (q.get("m") || "dark").split(","), W = (q.get("w") || "360,412,768,1024,1440").split(",").map(Number), R = (q.get("r") || ",new,queue,slots,genres,music,styles,posts,analytics,learning,trends,runs,alerts,reports,audit").split(",");
  var html = await (await fetch("/zz-test")).text(), found = {}, done = 0, wait = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };
  document.body.innerHTML = "<pre id=o style='position:fixed;inset:0;z-index:9;margin:0;overflow:auto;background:#fff;color:#000;font:11px/1.35 monospace;white-space:pre-wrap;padding:6px'>running</pre>";
  var add = function (k, w, r) { (found[k] = found[k] || {}); (found[k][w] = found[k][w] || []).push(r || "home"); };
  var rgb = function (c) { var m = c.match(/[\d.]+/g); if (!m) return null; if (/^color\(srgb/.test(c)) { m = m.map(Number); return [m[0] * 255, m[1] * 255, m[2] * 255, m[3] === undefined ? 1 : m[3]]; } if (!/^rgb/.test(c)) return null; m = m.map(Number); return [m[0], m[1], m[2], m[3] === undefined ? 1 : m[3]]; };
  var over = function (a, b) { return [0, 1, 2].map(function (i) { return a[i] * a[3] + b[i] * (1 - a[3]); }).concat(1); };
  var lum = function (c) { var f = c.slice(0, 3).map(function (v) { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }); return 0.2126 * f[0] + 0.7152 * f[1] + 0.0722 * f[2]; };
  var name = function (e) { return e.tagName.toLowerCase() + (e.id ? "#" + e.id : "") + (typeof e.className === "string" && e.className ? "." + e.className.trim().split(/\s+/).slice(0, 3).join(".") : ""); };
  async function frame(w) {
    var f = document.createElement("iframe"); f.style.cssText = "position:absolute;left:0;top:0;border:0;width:" + w + "px;height:820px"; document.body.appendChild(f);
    var win = f.contentWindow, d = f.contentDocument; d.open(); win.__R = R[0]; d.write(html); d.close(); await wait(3500);
    for (var mi = 0; mi < modes.length; mi++) {
      win.document.documentElement.setAttribute("data-desk", modes[mi]); 
      for (var i = 0; i < R.length; i++) {
        var r = R[i]; if (win.location.hash !== "#/" + r) win.location.hash = "#/" + r; var n0 = win.__errs.length;
        await wait(700); for (var t = 0; t < 12 && d.querySelector("#page .wait"); t++) await wait(250); await wait(350);
        win.__errs.slice(n0).forEach(function (e) { add("ERR " + e.slice(0, 130), w, r); });
        if (win.location.hash !== "#/" + r) add("ROUTE went to " + win.location.hash, w, r);
        if (d.documentElement.scrollWidth > win.innerWidth) add("PAGE WIDER " + d.documentElement.scrollWidth, w, r);
        var vw = d.documentElement.clientWidth, all = d.querySelectorAll("#page *, .header *, .tabbar *, .desk-foot *");
        for (var j = 0; j < all.length; j++) { var e = all[j], b = e.getBoundingClientRect(); if (!b.width || !b.height) continue; var cs = win.getComputedStyle(e); if (cs.visibility === "hidden" || cs.opacity === "0" || e.closest("svg") || e.closest("[aria-hidden=true]")) continue;
          var clip = null, a = e, fixedBox = false; for (a = e.parentElement; a && a !== d.body; a = a.parentElement) { var o = win.getComputedStyle(a); if (/auto|scroll|hidden|clip/.test(o.overflowX)) { clip = a; break; } }
          if (!clip && b.right > vw + 1.5) add("OFF RIGHT " + name(e), w, r);
          if (/^(BUTTON|A|SELECT|INPUT|TEXTAREA)$/.test(e.tagName) && w < 700 && b.height < 34 && !e.closest("p, .md, li, dd, td") && !/^(hidden|checkbox|radio|range)$/.test(e.type) && cs.position !== "absolute") add("SMALL TAP " + Math.round(b.height) + " " + name(e), w, r);
          if (/^(BUTTON|A)$/.test(e.tagName) && !(e.textContent.trim() || e.getAttribute("aria-label") || e.title || e.querySelector("img[alt]:not([alt=''])"))) add("NO NAME " + name(e), w, r);
          if (/^(INPUT|SELECT|TEXTAREA)$/.test(e.tagName) && e.type !== "hidden" && !(e.labels && e.labels.length) && !e.getAttribute("aria-label") && !e.getAttribute("aria-labelledby")) add("NO LABEL " + name(e), w, r);
          if (e.tagName === "IMG" && e.complete && !e.naturalWidth && e.getAttribute("src")) add("BROKEN IMG " + name(e), w, r);
          var own = [].some.call(e.childNodes, function (n) { return n.nodeType === 3 && n.nodeValue.trim(); });
          if (own && !e.disabled && !e.closest("[disabled], .film, .thumb, .track, .q-chip")) { if (e.scrollWidth > e.clientWidth + 2 && cs.display !== "inline" && /visible/.test(cs.overflowX)) add("TEXT SPILLS " + name(e) + " '" + e.textContent.trim().slice(0, 14) + "'", w, r);
            var fs = parseFloat(cs.fontSize); if (fs < 11) add("TINY TEXT " + fs + " " + name(e), w, r);
            var c = rgb(cs.color), bg = [0, 0, 0, 0], op = 1, img = false; for (a = e; a; a = a.parentElement) { var s2 = win.getComputedStyle(a); if (s2.backgroundImage !== "none" && a !== d.body && a.tagName !== "HTML") img = true; op *= +s2.opacity; var g = rgb(s2.backgroundColor); if (g && g[3]) { bg = bg[3] ? over(bg, g) : g; bg[3] = bg[3] === 1 || g[3] === 1 ? 1 : g[3]; if (bg[3] === 1) break; } }
            if (c && !q.get("nc") && !img && !e.closest(".page-head, .desk-foot")) { if (bg[3] < 1) bg = over(bg, modes[mi] === "light" ? [238, 233, 221, 1] : [11, 19, 16, 1]); c[3] *= op; var x = lum(over(c, bg)), y = lum(bg), k = (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05), need = fs >= 24 || (fs >= 18.6 && +cs.fontWeight >= 700) ? 3 : 4.5; if (k < need - 0.05) add("CONTRAST " + modes[mi] + " " + k.toFixed(1) + " " + name(e) + " '" + e.textContent.trim().slice(0, 14) + "' " + cs.color + " on " + bg.map(Math.round).join(), w, r); } }
        }
        document.getElementById("o").textContent = "running " + w + " " + modes[mi] + " " + r;
      }
    }
    f.remove(); done++;
  }
  await Promise.all(W.map(frame));
  var out = Object.keys(found).sort().map(function (k) { return k + "  [" + Object.keys(found[k]).map(function (w) { return w + ":" + Array.from(new Set(found[k][w])).join(","); }).join("; ") + "]"; });
  document.getElementById("o").textContent = "DONE " + done + " widths, " + R.length + " pages, " + modes + ": " + out.length + " findings\n" + out.join("\n"); document.title = "DONE " + out.length;
}, 2500);

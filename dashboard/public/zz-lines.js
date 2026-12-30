// ?v=390x844~.chapter--formula~0.4,...&dump=1&s=1 : the real landing page in frames, scrolled to a place in a section (in screens from its top), with the scenes of
// still=1: as for a visitor who asked for less motion · flat=1: as on a device without WebGL. Otherwise with the scenes of
// look/sheets.js running on a stand-in for WebGL: it shows the pictures drawn elsewhere (/zz-frames/<name>.webp), or with dump=1 prints what each scene was asked to draw
(function () {
  var q = new URLSearchParams(location.search), s = Number(q.get("s") || 1), list = (q.get("v") || "390x844~.chapter--formula~0").split(","), left = list.length, out = [];
  function say(o) { out.push(o); if (--left === 0) { var p = document.createElement("pre"); p.textContent = out.map(function (x) { return JSON.stringify(x); }).join("\n") + "\nALLDONE"; if (q.get("dump")) document.body.innerHTML = ""; if (q.get("dump")) document.body.appendChild(p); else document.documentElement.appendChild(p); if (!q.get("dump")) p.style.cssText = "position:fixed;left:-9999px"; document.title = "done"; } }
  function cross(w) {      // does any lit or unlit window of the thread touch a word?
    var d = w.document, words = [], n, walk = d.createTreeWalker(d.querySelector("main.hero"), 4), r = d.createRange(), hits = [], all = 0;
    while ((n = walk.nextNode())) if (n.nodeValue.trim() && !n.parentElement.closest(".lamp,.sr-only,.reel-card:not(.is-now)")) { r.selectNodeContents(n); [].forEach.call(r.getClientRects(), function (b) { if (b.width > 1 && b.height > 1) words.push([b, n.nodeValue.trim().slice(0, 18)]); }); }
    [].forEach.call(d.querySelectorAll(".cut"), function (e) { if (!e.closest(".lamp")) words.push([e.getBoundingClientRect(), "title"]); });
    [].forEach.call(d.querySelectorAll(".thread i"), function (e) { all++; var a = e.getBoundingClientRect(); words.forEach(function (o) { var b = o[0]; if (a.right > b.left && a.left < b.right && a.bottom > b.top && a.top < b.bottom) hits.push(o[1]); }); });
    return all + " windows, " + hits.length + " touch words " + hits.slice(0, 6).join("; ");
  }
  function presses(w) { var d = w.document, bad = []; [].forEach.call(d.querySelectorAll("a[href],button"), function (e) { var b = e.getBoundingClientRect(), x = b.left + b.width / 2, y = b.top + b.height / 2; if (b.width < 2 || x < 0 || y < 70 || x > w.innerWidth || y > w.innerHeight) return; var t = d.elementFromPoint(x, y); if (!t || !e.contains(t)) bad.push((e.textContent || e.className).trim().slice(0, 20) + " under " + (t && (t.className.baseVal || t.className || t.tagName))); }); return bad; }
  // leave=1: what is left of the 3D after signing in, after coming back, and after the graphics chip gives out
  function leave(w, x) {
    var d = w.document, now = function () { return { lathe: d.querySelectorAll("canvas.lathe").length, on: d.documentElement.classList.contains("lathe-on"), lathed: [].map.call(d.querySelectorAll(".is-lathed"), function (e) { return e.className.split(" ").filter(function (c) { return /printing|--/.test(c); }).join("."); }), rest: d.querySelectorAll(".den[style*='--rest']").length, end: (d.querySelector(".thread-end") || { style: { display: "none" } }).style.display !== "none", finale: (d.querySelector(".finale") || { offsetHeight: -1 }).offsetHeight > 0 && w.getComputedStyle(d.querySelector(".finale")).visibility + " " + w.getComputedStyle(d.querySelector(".finale")).display }; };
    var o = { at: x, there: now() }, late = function (f, ms) { return new Promise(function (r) { setTimeout(function () { f(); r(); }, ms); }); };
    d.body.classList.remove("landing");
    late(function () { o.signedIn = now(); d.body.classList.add("landing"); }, 700).then(function () { return late(function () { w.scrollBy(0, 2); }, 700); }).then(function () { return late(function () { o.back = now(); var c = d.querySelector("canvas.lathe"); if (c) c.dispatchEvent(new w.Event("webglcontextlost", { cancelable: true })); }, 1200); }).then(function () { return late(function () { o.chipLost = now(); say(o); }, 900); });
  }
  // back=1: down through a part and up again in the same steps. Is every step the same both ways, does anything stick out sideways, is every button in reach?
  function back(w, x, el) {
    var d = w.document, H = w.innerHeight, y0 = el.getBoundingClientRect().top + w.scrollY, steps = [], i, down = [], up = [], wrong = []; for (i = -1.1; i < 1.15; i += 0.075) steps.push(y0 + i * H);
    var look = function () { var r = w.zz.rec, k = function (n) { return r[n] ? Math.round(r[n].s.k * 1000) / 1000 : "-"; }, p = d.querySelector(".proof"); presses(w).forEach(function (b) { if (wrong.indexOf(b) < 0) wrong.push(b); }); return [p.classList.contains("is-sealed") ? 1 : 0, w.getComputedStyle(d.querySelector(".pass--approve")).visibility[0], k("approve"), k("learn")].join(" "); };
    var go = function (list, out, then) { var n = 0; (function next() { if (n >= list.length) return then(); w.scrollTo(0, list[n++]); setTimeout(function () { out.push(look()); next(); }, 140); })(); };
    go(steps, down, function () { go(steps.slice().reverse(), up, function () { up.reverse(); say({ at: x, steps: steps.length, different: down.filter(function (v, n) { return v !== up[n]; }).length, pairs: down.map(function (v, n) { return v === up[n] ? v : v + " / " + up[n]; }).filter(function (v, n, a) { return !n || v !== a[n - 1]; }), sideways: d.documentElement.scrollWidth - d.documentElement.clientWidth, wrong: wrong }); }); });
  }
  setTimeout(function () { fetch("/index.html?" + Date.now()).then(function (r) { return r.text(); }).then(function (t) {
    list.forEach(function (x, n) {
      var p = x.split("~"), wh = p[0].split("x").map(Number), box = document.createElement("div"), f = document.createElement("iframe"); box.style.cssText = "flex:none;width:" + wh[0] * s + "px;height:" + wh[1] * s + "px;overflow:hidden"; f.width = wh[0]; f.height = wh[1]; f.style.cssText = "border:0;background:#fff;transform-origin:0 0;transform:scale(" + s + ")"; box.setAttribute("aria-hidden", "true"); f.setAttribute("aria-hidden", "true"); f.tabIndex = -1; box.appendChild(f); document.body.appendChild(box);
      f.srcdoc = t.replace("<head>", '<head><base href="' + location.origin + '/">' + (q.has("still") ? '<script src="/zz-pre.js?q=still"><\/script>' : ""));
      setTimeout(function () {
        var w = f.contentWindow, d = w.document, el = d.querySelector(p[1]), to = 0, i = 0; w.zz = { name: p[3] || "", tag: (wh[0] < 901 ? "ph-" : "pc-"), rec: {} };
        var m = d.createElement("script"); m.type = "module"; m.textContent = ""; m.src = "/zz-go.js?" + Date.now(); if (!q.has("still") && !q.has("flat")) d.head.appendChild(m);
        var goal = function () { return el.getBoundingClientRect().top + w.scrollY + Number(p[2]) * wh[1]; }, iv = setInterval(function () {
          i++; if (p[4] && i % 4 === 2 && i < 4 * Number(p[4])) d.querySelector('.reels-next').click(); to = goal(); w.scrollTo(0, to * Math.min(1, i / 14)); if (i < 26) return; clearInterval(iv);
          setTimeout(function () { if (q.has('leave')) return leave(w, x); if (q.has('back')) return back(w, x, el); say({ box: (q.get('box') || '').split(';').filter(Boolean).map(function (b) { return b + ' ' + [].map.call(d.querySelectorAll(b), function (e) { var r = e.getBoundingClientRect(); return [r.left, r.top + w.scrollY, r.width, r.height].map(Math.round).join(','); }).join(' | '); }), at: x, y: Math.round(w.scrollY), page: d.documentElement.scrollHeight, rec: w.zz.rec, thread: cross(w), bad: presses(w), titles: [].map.call(d.querySelectorAll('[data-cut]'), function (h) { var c = h.querySelector('.cut'), b = c && c.getBoundingClientRect(); return (h.id || h.className) + (h.classList.contains('inked') ? ' inked ' : ' - ') + (b ? [b.left, b.top, b.width, b.height].map(Math.round) : ''); }), cls: d.documentElement.className }); }, 1500);
        }, 130);
      }, 3800);
    });
  }); }, 1500);
})();

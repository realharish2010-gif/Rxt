// TEMPORARY: opens the live site and this build side by side, page by page, and lists every difference in layout or style.
setTimeout(async function () {
  var q = new URLSearchParams(location.search), modes = (q.get("m") || "dark").split(","), W = (q.get("w") || "1440").split(",").map(Number), R = (q.get("r") || ",new,queue,slots,genres,music,styles,posts,analytics,learning,trends,runs,alerts,reports,audit").split(","), land = q.get("land");
  var wait = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };
  document.body.innerHTML = "<pre id=o style='position:fixed;inset:0;z-index:9;margin:0;overflow:auto;background:#fff;color:#000;font:9px/1.25 monospace;columns:2;white-space:pre-wrap;padding:6px'>running</pre>";
  var found = {}, add = function (k, w, r) { found[k] = found[k] || {}; (found[k][w] = found[k][w] || []).push(r || "home"); };
  var P = ["color", "backgroundColor", "backgroundImage", "fontFamily", "fontSize", "fontWeight", "lineHeight", "letterSpacing", "textTransform", "borderTopWidth", "borderTopColor", "borderBottomWidth", "borderBottomColor", "borderLeftWidth", "borderTopLeftRadius", "boxShadow", "opacity", "paddingTop", "paddingLeft", "marginTop", "marginBottom", "display", "position", "zIndex", "transform", "filter", "backdropFilter", "maskImage", "mixBlendMode", "textDecorationLine", "gridTemplateColumns", "overflowX", "textAlign", "visibility"];
  var STILL = "*,*::before,*::after{animation:none!important;transition:none!important}[data-reveal],.appear{opacity:1!important;transform:none!important}";
  async function open(file, w) {
    var f = document.createElement("iframe"); f.style.cssText = "position:absolute;left:0;top:0;border:0;width:" + w + "px;height:820px"; document.body.appendChild(f);
    var html = await (await fetch(file)).text(), win = f.contentWindow, d = f.contentDocument; d.open(); win.__R = R[0]; if (land) win.__LAND = 1; d.write(html); d.close(); f.zz = file; return f;
  }
  function list(f) {
    var d = f.contentDocument, win = f.contentWindow, seen = {}, out = [];
    d.querySelectorAll(land ? "body *" : ".header, .header *, #page, #page *, footer, footer *, .tabbar, .tabbar *, .app-foot, .app-foot *, .contours, .grain, .orbs").forEach(function (e) {
      if (/^(SCRIPT|STYLE|OPTION|BR|SOURCE)$/.test(e.tagName) || e.closest("svg svg, .zz")) return; if (e.closest(".loader, #zz-e, .modal, #modal, .toast, .shutter, .cursor-ring")) return;
      var own = [].filter.call(e.childNodes, function (n) { return n.nodeType === 3; }).map(function (n) { return n.nodeValue.trim(); }).join(" ").replace(/\d+/g, "0").slice(0, 26), cl = (typeof e.className === "string" ? e.className : (e.getAttribute("class") || "")).trim().split(/\s+/).filter(function (c) { return c && !/^(in|on|is-|seen|mag|zz)/.test(c); }).sort().join(".");
      var sig = e.tagName.toLowerCase() + (e.id ? "#" + e.id : "") + (cl ? "." + cl : "") + (own ? " '" + own + "'" : ""), n = seen[sig] = (seen[sig] || 0) + 1, b = e.getBoundingClientRect(), pb = e.parentElement.getBoundingClientRect(), cs = win.getComputedStyle(e), o = {};
      P.forEach(function (p) { o[p] = String(cs[p]).replace(/https?:\/\/[^/"]+/g, "").replace(/\/zzlive/g, ""); });
      ["::before", "::after"].forEach(function (x) { var c = win.getComputedStyle(e, x); if (c.content !== "none" && c.content !== "normal") o[x] = [c.content, c.color, c.backgroundColor, c.backgroundImage, c.width, c.height, c.opacity, c.transform, c.borderTopColor].join(" ").replace(/https?:\/\/[^/"]+/g, ""); });
      out.push({ sig: sig, key: sig + "~" + n, x: b.left - pb.left, y: b.top - pb.top, w: b.width, h: b.height, o: o, e: e });
    });
    return out;
  }
  for (var wi = 0; wi < W.length; wi++) for (var mi = 0; mi < modes.length; mi++) {
    var w = W[wi], tag = w + modes[mi][0]; try { localStorage.setItem("rxt-desk-theme", modes[mi]); localStorage.removeItem("rxt-me"); } catch (e) {}
    var A = await open("/zz-live", w), B = await open("/zz-test", w); await wait(4500);
    for (var i = 0; i < R.length; i++) {
      var r = R[i]; document.getElementById("o").textContent = "running " + tag + " " + r;
      [A, B].forEach(function (f) { var d = f.contentDocument; if (!land && f.contentWindow.location.hash !== "#/" + r) f.contentWindow.location.hash = "#/" + r; });
      await wait(+(q.get("t") || 2600));
      [A, B].forEach(function (f) { var d = f.contentDocument, s = d.getElementById("zz-still"); if (!s) { s = d.createElement("style"); s.id = "zz-still"; s.textContent = STILL; d.head.appendChild(s); } f.contentWindow.scrollTo(0, 0); });
      await wait(500);
      var a = list(A), b = list(B), bm = {}; b.forEach(function (x) { bm[x.key] = x; });
      a.forEach(function (x) {
        var y = bm[x.key]; if (!y) { add("GONE  " + x.sig, tag, r); return; } y.hit = 1;
        if (!x.w && !y.w) return;
        var g = ["x", "y", "w", "h"].filter(function (k) { return Math.abs(x[k] - y[k]) > 1.01; }); if (g.length) add("BOX   " + x.sig + " " + g.map(function (k) { return k + " " + Math.round(x[k]) + ">" + Math.round(y[k]); }).join(" "), tag, r);
        Object.keys(Object.assign({}, x.o, y.o)).forEach(function (p) { if (x.o[p] !== y.o[p]) add("STYLE " + x.sig + " " + p + ": " + String(x.o[p]).slice(0, 90) + " > " + String(y.o[p]).slice(0, 90), tag, r); });
      });
      b.forEach(function (y) { if (!y.hit) add("NEW   " + y.sig, tag, r); });
      if (a.length < 20) add("EMPTY live " + a.length, tag, r);
    }
    A.remove(); B.remove();
  }
  var ks = Object.keys(found).sort(), skip = q.get("skip") ? new RegExp(q.get("skip")) : null; if (q.get("only")) { var only = new RegExp(q.get("only")); ks = ks.filter(function (k) { return only.test(k); }); }
  if (skip) ks = ks.filter(function (k) { return !skip.test(k); });
  ks = ks.slice(+(q.get("from") || 0)); document.getElementById("o").textContent = "DONE " + ks.length + " differences\n" + ks.map(function (k) { return k + "  [" + Object.keys(found[k]).map(function (w) { var l = found[k][w].filter(function (v, i, a) { return a.indexOf(v) === i; }); return w + ":" + (l.length > 12 ? "all" : l.join(",")); }).join("; ") + "]"; }).join("\n");
  document.title = "DONE " + ks.length;
}, 2500);

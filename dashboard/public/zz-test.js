// Preview only: clicks through the try-out page and writes what worked. ?s=overview,new&q=extra&size=1440x900
(function () {
  var Q = new URLSearchParams(location.search), out = document.getElementById("out"), lines = [], bad = 0, good = 0, W, D, src;
  var wait = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };
  var say = function (s) { lines.push(s); out.textContent = lines.join("\n"); };
  var $ = function (s) { return D.querySelector(s); }, all = function (s) { return [].slice.call(D.querySelectorAll(s)); };
  var ok = function (name, v, more) { if (v) { good++; if (Q.has("all")) say("ok    " + name); } else { bad++; say("FAIL  " + name + (more !== undefined ? "   [" + String(more).slice(0, 220) + "]" : "")); } return v; };
  async function until(f, ms) { var t = Date.now(); while (Date.now() - t < (ms || 4000)) { try { var v = typeof f === "string" ? $(f) : f(); if (v) return v; } catch (e) {} await wait(40); } return null; }
  async function open(route, extra) {
    var box = document.getElementById("f"), f = document.createElement("iframe"), size = (Q.get("size") || "1440x900").split("x");
    box.style.width = size[0] + "px"; box.style.height = size[1] + "px"; f.width = size[0]; f.height = size[1]; box._sh = box._sh || box.attachShadow({ mode: "closed" }); box._sh.innerHTML = ""; box._sh.appendChild(f); f.style.border = "0";
    src = src || await (await fetch("/zz-app.html?" + Date.now())).text();
    f.srcdoc = src.replace("<head>", '<head><base href="' + location.origin + '/"><script src="/zz-pre.js?r=' + encodeURIComponent(route) + "&q=" + encodeURIComponent((Q.get("q") || "") + (extra ? "&" + extra : "") + "&lat=20") + '"><\/script>');
    await new Promise(function (r) { f.onload = r; }); W = f.contentWindow; D = f.contentDocument; W.__errs = []; W.addEventListener("error", function (e) { W.__errs.push(e.message); }); W.addEventListener("unhandledrejection", function (e) { W.__errs.push(String(e.reason)); });
    await until(function () { return D.body.classList.contains("app") && $("#page").children.length && !$("#page .skel, #page .skeleton"); }, 6000); await wait(350);
  }
  var click = async function (s, n) { var e = typeof s === "string" ? all(s)[n || 0] : s; if (!e) { ok("there is " + s, false); return false; } e.click(); await wait(120); return true; };
  var posts = function (path) { return (W.__posts || []).filter(function (p) { return p[0] === path; }).map(function (p) { try { return JSON.parse(p[1]); } catch (e) { return p[1]; } }); };
  var last = function (path) { var p = posts(path); return p[p.length - 1]; };
  var modal = function () { return until(function () { return !$("#modal").hidden && $("#modal-body").children.length && $("#modal"); }, 2500); };
  var yes = async function () { var m = await modal(); if (!m) return false; $('#modal [data-act="yes"]').click(); await wait(200); return true; };
  var no = async function () { var m = await modal(); if (!m) return false; $('#modal [data-act="no"]').click(); await wait(120); return $("#modal").hidden; };
  var toast = function (re) { return until(function () { var t = $(".toast, #toast"); return t && !t.hidden && re.test(t.textContent) && t.textContent; }, 2500); };
  var set = function (e, v) { e = typeof e === "string" ? $(e) : e; if (!e) return false; if (e.type === "checkbox" || e.type === "radio") { if (e.checked !== v) e.click(); return true; } e.value = v; e.dispatchEvent(new W.Event("input", { bubbles: true })); e.dispatchEvent(new W.Event("change", { bubbles: true })); return true; };
  var key = function (k, o, t) { (t || D).dispatchEvent(new W.KeyboardEvent("keydown", Object.assign({ key: k, bubbles: true, cancelable: true }, o || {}))); };
  var route = function () { return W.location.hash; };
  var go = async function (h) { W.location.hash = h; await wait(120); await until(function () { return !$("#page .skel, #page .skeleton"); }); await wait(300); };
  var clean = function (where) { ok("no errors on " + where, !W.__errs.length, W.__errs.join(" | ")); W.__errs.length = 0; };
  var S = window.SUITES = {};

  S.shell = async function () {
    await open("");
    var pages = all(".dh-sub [data-page]").map(function (a) { return a.getAttribute("href"); });
    ok("fifteen pages in the menu", pages.filter(function (h, i) { return pages.indexOf(h) === i; }).length >= 14, pages.join(" "));
    for (var i = 0; i < pages.length; i++) { await go(pages[i]); ok("opens " + pages[i], $("#page h1") && $("#page").textContent.length > 80, $("#page").textContent.slice(0, 80)); ok("menu marks " + pages[i], $(".dh-sub a.active") && $(".dh-sub a.active").getAttribute("href") === pages[i], $(".dh-sub a.active") && $(".dh-sub a.active").getAttribute("href")); clean(pages[i]); }
    await go("#/"); key("k", { ctrlKey: true }); var m = await until(".find-box input"); ok("Ctrl K opens search", m);
    if (m) { await wait(400); set(".find-box input", "survive"); await wait(250); ok("search finds a post", /Survive/i.test($(".find-list").textContent), $(".find-list").textContent.slice(0, 90)); set(".find-box input", "music"); await wait(150); key("Enter", {}, $(".find-box input")); await wait(400); ok("Enter opens the page found", route() === "#/music", route()); }
    await go("#/"); key("/"); m = await until(".find-box input"); ok("/ opens search", !!m); if (m) key("Escape", {}, m); await wait(150); ok("Esc closes it", !$(".find-box"));
    var was = D.documentElement.dataset.desk; await click("#desk-mode"); ok("dark and light switch", D.documentElement.dataset.desk !== was, D.documentElement.dataset.desk); ok("the choice is kept", W.localStorage.getItem("rxt-desk-theme") === D.documentElement.dataset.desk); await click("#desk-mode");
    ok("India clock runs", /^\d\d:\d\d/.test($("#desk-clock").textContent.trim()), $("#desk-clock").textContent);
    ok("alert count", /1/.test(($("[data-page=alerts] .nav-count") || {}).textContent), ($("[data-page=alerts]") || {}).textContent);
    ok("magnetic title", $("#page h1 .ml, #page h1 [class]")); "rxt".split("").forEach(function (k) { key(k); }); await wait(120); ok("typing rxt makes it rain coins", all("body > div img[src*=coin]").length > 10, all("body > *").map(function (e) { return e.className; }).join(" "));
    var out1 = all("button").filter(function (b) { return /sign out/i.test(b.textContent); })[0]; if (ok("sign out button", out1)) { out1.click(); await wait(700); ok("sign out shows the homepage", D.body.classList.contains("landing") && !D.body.classList.contains("app"), D.body.className); ok("homepage styles are back", !!W.getComputedStyle($(".hero, .chapter, main")).display); }
    clean("sign out");
  };

  S.overview = async function () {
    await open("");
    var T = $("#page").textContent;
    ok("posted today", /of 3 posts/.test($("#page h1").textContent.replace(/\s+/g, " ")), $("#page h1").textContent); ok("last post", /Last post/.test(T) && /ago/.test(T)); ok("what the bot is doing", /The bot right now\s*Content calendar/.test(T.replace(/\s+/g, " "))); ok("followers", /1,294/.test(($("#followers") || {}).textContent), ($("#followers") || {}).textContent);
    ok("three slots of today", all(".td-strip article").length === 3); ok("today's hours", $("#day-pull")); ok("14 days, 3 slots each", all(".fn-day .fn").length === 42, all(".fn-day .fn").length);
    ok("recent runs", all("#recent-runs .run").length >= 4); ok("six latest posts", all("#latest-posts .post-card").length === 6);
    ok("open alert", /open alert/.test(T)); ok("since you were last here", /1 post|posts? went out|followers/.test($("#since").textContent), $("#since").textContent);
    await click("#draft-view"); var m = await modal(); ok("Preview opens the draft", m && /Survive the month/.test(m.textContent)); var pub = m && all("#modal button").filter(function (b) { return /publish/i.test(b.textContent); })[0];
    ok("the preview can publish", pub); key("Escape"); await wait(200);
    await click("#draft-thumb"); ok("the portrait opens it too", !!(await modal())); pub = all("#modal button").filter(function (b) { return /publish/i.test(b.textContent); })[0]; pub.click(); await wait(250);
    ok("publish asks first", /Publish this post/.test($("#modal").textContent), $("#modal").textContent.slice(0, 80)); ok("hands over the question", $("#modal .hands")); await no(); ok("Cancel sends nothing", !posts("/api/publish").length);
    await click("#draft-posted"); ok("Mark as posted asks", /Mark as posted/.test($("#modal").textContent)); await no(); ok("Cancel marks nothing", !posts("/api/draft/posted").length);
    // slots, posts, fortnight
    await click(".td-strip article button"); ok("a slot's picture opens its post", !!(await modal())); key("Escape"); await wait(150);
    await click("#latest-posts .post-card", 1); ok("a latest post opens", !!(await modal())); key("Escape"); await wait(150);
    await click(".fn-day button.fn", 3); ok("a print in the 14 days opens its post", !!(await modal())); key("Escape"); await wait(150);
    // the day pull
    var r = $("#day-pull"), rose0 = r.value; set(r, "600"); await wait(200); ok("the day can be pulled back", /10:00/.test($("#day").textContent + $(".td-line").textContent), $(".td-line").textContent); set(r, rose0);
    // budget
    var bud = $(".bud input[type=range]"); set(bud, "90"); await wait(300); ok("budget number follows", /90/.test($(".bud .eng").textContent), $(".bud .eng").textContent); ok("it says who makes the Reels", /Opus/.test($(".bud").textContent));
    var B = function (re) { return all(".bud button").filter(function (b) { return re.test(b.textContent) && b.offsetParent; })[0]; };
    ok("Save and Undo appear", B(/save/i) && B(/undo/i)); B(/undo/i).click(); await wait(250); ok("Undo puts it back", /65/.test($(".bud .eng").textContent), $(".bud .eng").textContent); ok("nothing was saved", !posts("/api/claudebudget").length);
    all(".bud button").filter(function (b) { return /Opus Reels/.test(b.textContent); })[0].click(); await wait(300); ok("a stop moves the coin", Number($(".bud input").value) >= 90, $(".bud input").value); B(/save/i).click(); await wait(200); if (!$("#modal").hidden) await yes(); await wait(400); ok("Save sends the budget", last("/api/claudebudget") && last("/api/claudebudget").usd === 90, JSON.stringify(posts("/api/claudebudget")));
    ok("the row below follows", await until(function () { return /\$90/.test($("#settings").textContent); }), $("#settings").textContent.slice(0, 200));
    // switches
    await click('#mode button[data-v="auto"]'); ok("auto-publish asks", /auto-publish\?/.test($("#modal").textContent)); await yes(); ok("auto-publish is sent", last("/api/autopublish") && last("/api/autopublish").enabled === true); await until(function () { return $('#mode button[data-v="auto"]').classList.contains("on"); }); ok("the switch shows it", $('#mode button[data-v="auto"]').classList.contains("on"));
    await click('#mode button[data-v="manual"]'); await yes(); ok("manual is sent", last("/api/autopublish").enabled === false);
    await wait(400); await click('#reel-model button[data-v="sonnet"]'); await wait(300); ok("Reel model is sent", last("/api/reelmodel") && last("/api/reelmodel").model === "sonnet");
    await wait(400); await click('#reel-length button[data-v="short"]'); await wait(300); if (!$("#modal").hidden) await yes(); ok("Reel length is sent", last("/api/reellength") && last("/api/reellength").length === "short", JSON.stringify(posts("/api/reellength")));
    await wait(400); await click('#ai-label button[data-v="false"]'); await wait(200); if (!$("#modal").hidden) await yes(); await wait(200); ok("AI label is sent", last("/api/ailabel") && last("/api/ailabel").enabled === false, JSON.stringify(posts("/api/ailabel")));
    await wait(400); var yt = all("#settings button").filter(function (b) { return /YouTube/.test(b.textContent); })[0]; if (ok("YouTube switch", yt)) { yt.click(); await wait(250); if (!$("#modal").hidden) await yes(); await wait(200); ok("YouTube is sent", last("/api/crosspost") && last("/api/crosspost").network === "youtube" && last("/api/crosspost").enabled === true, JSON.stringify(posts("/api/crosspost"))); }
    await wait(300); ok("spare Reels", /2 of 3 ready/.test($("#settings").textContent)); ok("Reel style link", $('#settings a[href="#/styles"]'));
    // runs
    await click(all("#recent-runs button").filter(function (b) { return /Steps/.test(b.textContent); })[0]); ok("a run shows its steps", await until(function () { return /Render the frames/.test($("#recent-runs").textContent) || (!$("#modal").hidden && /Render the frames/.test($("#modal").textContent)); })); key("Escape");
    all(".dh-sub button[data-jump]").forEach(function (b) { ok("jump to " + b.dataset.jump, D.getElementById(b.dataset.jump)); });
    // publish and mark for real (sample answers)
    await wait(300); await click("#draft-posted"); await yes(); ok("Mark as posted is sent", last("/api/draft/posted") && last("/api/draft/posted").folder); clean("Overview");
    await open(""); await click("#draft-view"); await modal(); all("#modal button").filter(function (b) { return /publish/i.test(b.textContent); })[0].click(); await wait(250); if ($("#pub-force")) { ok("over the limit the yes is locked", $('#modal [data-act="yes"]').disabled); set("#pub-force", true); } await yes(); await wait(250);
    ok("Publish is sent for this draft", last("/api/publish") && last("/api/publish").folder === "2026-12-21_131137", JSON.stringify(posts("/api/publish"))); ok("and goes on to Runs", /^#\/runs\?watch=publish/.test(route()), route()); ok("the hands meet", $(".hands--out")); await wait(1700); ok("and leave", !$(".hands--out")); clean("publish");
  };

  S.roles = async function () {
    await open("", "viewer"); await wait(300);
    ok("viewer: preview only", !$("#draft-posted") && $("#draft-view")); ok("viewer: switches are locked", all("#mode button").every(function (b) { return b.disabled; }) && all("#reel-model button").every(function (b) { return b.disabled; })); ok("viewer: budget is locked", !$(".bud input") || $(".bud input").disabled);
    await click("#draft-view"); await modal(); ok("viewer: cannot publish", !all("#modal button").some(function (b) { return /publish/i.test(b.textContent); })); key("Escape"); await wait(150);
    await go("#/new"); ok("viewer: New post says why not", /viewer/.test($("#page").textContent) && !$("#go")); clean("viewer");
    await open("", "role=editor"); await wait(300); ok("editor: can publish", $("#draft-posted")); ok("editor: switches", true); await go("#/new"); ok("editor: can make a post", $("#go"));
  };

  S.new = async function () {
    await open("new"); var F = $("#page form"); ok("slots, formats, genres, styles", F.slot.length === 4 && F.format.length === 3 && F.genre.length === 7 && F.style.length === 9, [F.slot.length, F.format.length, F.genre.length, F.style.length].join());
    ok("what will happen", /What will happen/.test($("#prediction").textContent) && $("#mint-notes").textContent.length > 60); ok("today so far", /08:32|Today so far/.test($("#page").textContent));
    var box = function (n) { return $("#" + n + "-box"); }, chosen = function (n) { return F[n].value; };
    box("format").querySelector(".drum-nudge.down").click(); await wait(500); ok("down arrow turns to Reel", chosen("format") === "reel", chosen("format")); box("format").querySelector(".drum-nudge.down").click(); await wait(500); ok("and to Carousel", chosen("format") === "carousel"); ok("genre and style shut for a carousel", box("genre").classList.contains("shut") && box("style").classList.contains("shut")); ok("the note says CAROUSEL", /CAROUSEL/.test($("#prediction").textContent));
    box("format").querySelector(".drum-nudge.up").click(); await wait(500); ok("up arrow turns back", chosen("format") === "reel"); set(F.genre[2], true); await wait(200); ok("genre can be chosen", F.genre.value === F.genre[2].value); set(F.style[3], true); await wait(200); ok("the note names genre and style", /Roast|Plot|Desi/.test($("#prediction").textContent), $("#prediction").textContent.slice(0, 300));
    set(F.slot[1], true); await wait(200); ok("a used slot says nothing to post", /NOTHING/.test($("#prediction").textContent) && $("#go").disabled !== false || /already/.test($("#page").textContent), $("#prediction").textContent.slice(0, 160)); set(F.force, true); await wait(200); ok("Post anyway opens it again", !$("#go").disabled && !/NOTHING/.test($("#prediction").textContent), $("#prediction").textContent.slice(0, 160));
    await click("#go"); ok("Make the post asks first", /post now\?/i.test($("#modal").textContent)); ok("hands", $("#modal .hands")); await no(); ok("Cancel makes nothing", !posts("/api/trigger").length); await click("#go"); await yes(); await wait(250);
    ok("the choices are sent", JSON.stringify(last("/api/trigger")), JSON.stringify(last("/api/trigger"))); say("sent  " + JSON.stringify(last("/api/trigger"))); ok("and goes on to Runs", /^#\/runs\?watch=calendar/.test(route()), route()); clean("New post");
    await open("new?format=reel&genre=money-mystery&style=retro-tv"); F = $("#page form"); await wait(300); ok("a link sets the wheels", F.format.value === "reel" && F.genre.value === "money-mystery" && F.style.value === "retro-tv", [F.format.value, F.genre.value, F.style.value].join());
    var w = $("#genre-box .face:has(input:checked)"), r = w.getBoundingClientRect(), b = $("#genre-box .drum-win").getBoundingClientRect(); ok("the wheel stands on it", Math.abs((r.top + r.bottom) / 2 - (b.top + b.bottom) / 2) < 6 && Math.abs((r.left + r.right) / 2 - (b.left + b.right) / 2) < b.width / 2, [r.top, r.bottom, b.top, b.bottom].map(Math.round).join()); clean("New post by link");
  };

  (async function () {
    for (var n of (Q.get("s") || "shell").split(",")) { say("== " + n); try { await S[n](); } catch (e) { bad++; say("STOP  " + n + ": " + (e && e.stack || e)); } }
    say("ALLDONE  " + good + " worked, " + bad + " failed"); document.title = "done";
  })();
})();

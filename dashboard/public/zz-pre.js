(function(){var u=new URL(document.currentScript.src),r=u.searchParams.get("r")||"";window.__R=r;window.__Q="?"+(u.searchParams.get("q")||"");if(u.searchParams.get("t")==="dark"){window.__dark=1}
var o=Document.prototype;document.addEventListener("DOMContentLoaded",function(){if(window.__dark)document.documentElement.setAttribute("data-desk","dark")});if(window.__dark)document.documentElement.setAttribute("data-desk","dark")})();

["replaceState","pushState"].forEach(function(n){var o=History.prototype[n];History.prototype[n]=function(a,b,u){try{return o.call(this,a,b,u)}catch(e){var h=String(u||"");if(h.indexOf("#")>=0&&location.hash!==h.slice(h.indexOf("#")))location.hash=h.slice(h.indexOf("#"))}}});
(function(){var st=document.createElement("style");st.textContent="html{scrollbar-width:none!important;scrollbar-gutter:auto!important}html::-webkit-scrollbar{display:none}";document.head.appendChild(st)})();
// q=still: as if the visitor had asked for less motion
(function(){var q=new URL(document.currentScript.src).searchParams.get("q")||"";if(!/(^|&)still(&|$)/.test(q))return;var real=window.matchMedia.bind(window);window.matchMedia=function(m){if(!/prefers-reduced-motion/.test(m))return real(m);var on=/reduce/.test(m);return{matches:on,media:m,addEventListener:function(){},removeEventListener:function(){},addListener:function(){},removeListener:function(){}}};
var st=document.createElement("style");st.textContent="body.app *,body.app *::before,body.app *::after{animation-duration:.01ms!important;animation-delay:0s!important;transition-duration:.01ms!important;transition-delay:0s!important;scroll-behavior:auto!important}body.app .spinner{animation:none!important}";document.head.appendChild(st)})();

// q=slow=4: every piece of script takes four times as long, like a mid-range phone (drawing by the graphics chip is not slowed)
(function(){var m=/(?:^|&)slow=(\d+)/.exec(new URL(document.currentScript.src).searchParams.get("q")||"");if(!m)return;var k=Number(m[1])-1,now=performance.now.bind(performance),t0=0,deep=0;
performance.now=function(){return deep?now()+k*(now()-t0):now()};
function drag(f){if(typeof f!=="function")return f;return function(){if(deep)return f.apply(this,arguments);deep=1;t0=now();try{return f.apply(this,arguments)}finally{var end=now()+k*(now()-t0);while(now()<end);deep=0}}}
["requestAnimationFrame","setTimeout","setInterval","requestIdleCallback"].forEach(function(n){var o=window[n];if(o)window[n]=function(f){var a=[].slice.call(arguments);a[0]=drag(f);return o.apply(window,a)}});
["MutationObserver","IntersectionObserver","ResizeObserver"].forEach(function(n){var O=window[n];window[n]=function(f,o){return new O(drag(f),o)};window[n].prototype=O.prototype});
var th=Promise.prototype.then;Promise.prototype.then=function(a,b){return th.call(this,drag(a),drag(b))};
var ad=EventTarget.prototype.addEventListener;EventTarget.prototype.addEventListener=function(t,f,o){if(typeof f==="function"){f.__d=f.__d||drag(f);return ad.call(this,t,f.__d,o)}return ad.call(this,t,f,o)};var rm=EventTarget.prototype.removeEventListener;EventTarget.prototype.removeEventListener=function(t,f,o){return rm.call(this,t,f&&f.__d||f,o)}})();

(function(){var u=new URL(document.currentScript.src),r=u.searchParams.get("r")||"";window.__R=r;window.__Q="?"+(u.searchParams.get("q")||"");if(u.searchParams.get("t")==="dark"){window.__dark=1}
var o=Document.prototype;document.addEventListener("DOMContentLoaded",function(){if(window.__dark)document.documentElement.setAttribute("data-desk","dark")});if(window.__dark)document.documentElement.setAttribute("data-desk","dark")})();

["replaceState","pushState"].forEach(function(n){var o=History.prototype[n];History.prototype[n]=function(a,b,u){try{return o.call(this,a,b,u)}catch(e){var h=String(u||"");if(h.indexOf("#")>=0&&location.hash!==h.slice(h.indexOf("#")))location.hash=h.slice(h.indexOf("#"))}}});
(function(){var st=document.createElement("style");st.textContent="html{scrollbar-width:none!important;scrollbar-gutter:auto!important}html::-webkit-scrollbar{display:none}";document.head.appendChild(st)})();

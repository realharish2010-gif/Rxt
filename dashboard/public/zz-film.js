// Preview only: plays the try-out page on a clock of its own and shows it frame by frame, so pictures of it can be put together as a film.
// ?size=390x844&n=5&fps=24&q=extra&cue=ms:y,ms:y  Every picture taken (or any key) moves on to the next n frames.
(function(){var q=new URLSearchParams(location.search),wh=(q.get("size")||"390x844").split("x").map(Number),n=Number(q.get("n")||5),fps=Number(q.get("fps")||24),w=Math.floor(innerWidth/n),s=w/wh[0],F=[],b=Number(q.get("b0")||0)-1,busy=true,go=0,p=document.getElementById("p");
 var cue=(q.get("cue")||"").split(",").filter(Boolean).map(function(x){return x.split(":").map(Number)});
 function y(t){if(!cue.length||t<=cue[0][0])return cue.length?cue[0][1]:0;for(var i=1;i<cue.length;i++)if(t<=cue[i][0]){var u=(t-cue[i-1][0])/(cue[i][0]-cue[i-1][0]);u=u<.5?4*u*u*u:1-Math.pow(-2*u+2,3)/2;return cue[i-1][1]+(cue[i][1]-cue[i-1][1])*u}return cue[cue.length-1][1]}
 function mark(){p.innerHTML=[0,1,2,3,4,5,6,7].map(function(i){return '<span style="display:inline-block;width:26px;height:12px;margin-right:14px;background:'+((b>>i)&1?"#fff":"#333")+'"></span>'}).join("");document.title="film "+b}
 async function next(){if(busy&&go)return;go=1;busy=true;p.style.opacity=.2;b++;await Promise.all(F.map(function(f,i){return f.contentWindow.__film.to((b*n+i)*1000/fps,y)}));mark();p.style.opacity=1;setTimeout(function(){busy=false},60)}
 try{sessionStorage.removeItem("rxt-day")}catch(e){}
 (window.caches?caches.delete("rxt-data-v1").catch(function(){}):Promise.resolve()).then(function(){return fetch("/zz-app.html?"+Date.now())}).then(function(r){return r.text()}).then(function(h){var left=n;for(var i=0;i<n;i++){var d=document.createElement("div"),f=document.createElement("iframe");d.style.cssText="width:"+w+"px;height:"+Math.round(wh[1]*s)+"px";f.width=wh[0];f.height=wh[1];f.style.cssText="border:0;transform-origin:0 0;transform:scale("+s+")";d.attachShadow({mode:"closed"}).appendChild(f);document.body.appendChild(d);F.push(f);f.onload=function(){this.contentWindow.addEventListener("keydown",function(){if(!busy)next()},true);if(!--left)setTimeout(next,1500)};
  f.srcdoc=h.replace("<head>",'<head><base href="'+location.origin+'/"><script src="/zz-pre.js?r=&t='+(q.get("dark")?"dark":"")+"&q="+encodeURIComponent("film&"+(q.get("q")||""))+"&acts="+encodeURIComponent(q.get("acts")||"")+'"><\/script>')}});
 // a picture has been taken: the tool puts a style in the page for the moment and takes it out again
 new MutationObserver(function(l){l.forEach(function(m){m.removedNodes.forEach(function(x){if(x.nodeName==="STYLE"&&!busy)next()})})}).observe(document,{childList:true,subtree:true});
 addEventListener("keydown",function(){if(!busy)next()});addEventListener("blur",function(){setTimeout(function(){window.focus()},30)});
})();

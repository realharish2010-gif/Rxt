// Preview only: plays the try-out page on a clock of its own and shows it frame by frame, so pictures of it can be put together as a film.
// ?size=390x700&n=4&fps=15&q=extra&cue=ms:y,ms:y&acts=what a finger does&b0=first picture  Any key moves on to the next n frames, once they are ready.
(function(){var q=new URLSearchParams(location.search),wh=(q.get("size")||"390x844").split("x").map(Number),n=Number(q.get("n")||4),fps=Number(q.get("fps")||15),w=Math.floor(innerWidth/n),s=w/wh[0],p=document.getElementById("p"),b0=Number(q.get("b0")||0),at=b0,G=[[],[]],B=[],ready=[-1,-1];
 var cue=(q.get("cue")||"").split(",").filter(Boolean).map(function(x){return x.split(":").map(Number)});
 function y(t){if(!cue.length||t<=cue[0][0])return cue.length?cue[0][1]:0;for(var i=1;i<cue.length;i++)if(t<=cue[i][0]){var u=(t-cue[i-1][0])/(cue[i][0]-cue[i-1][0]);u=u<.5?4*u*u*u:1-Math.pow(-2*u+2,3)/2;return cue[i-1][1]+(cue[i][1]-cue[i-1][1])*u}return cue[cue.length-1][1]}
 function mark(){p.innerHTML=[0,1,2,3,4,5,6,7].map(function(i){return '<span style="display:inline-block;width:26px;height:12px;margin-right:14px;background:'+((at>>i)&1?"#fff":"#333")+'"></span>'}).join("");document.title="film "+at}
 async function make(g,b){for(var i=0;i<n;i++)await G[g][i].contentWindow.__film.to((b*n+i)*1000/fps,y);ready[g]=b}
 function show(){var g=(at-b0)%2;B[g].style.zIndex=2;B[1-g].style.zIndex=1;mark()}
 var want=false;
 // a key press held for two seconds shows the next pictures as soon as they are made
 function next(){want=true;go()}
 function go(){var g=(at+1-b0)%2;if(!want||ready[g]!==at+1)return;want=false;at++;show();setTimeout(function(){make(1-g,at+1).then(go)},120)}
 fetch("/zz-app.html?"+Date.now()).then(function(r){return r.text()}).then(function(h){var left=2*n;for(var g=0;g<2;g++){var box=B[g]=document.createElement("div");box.style.cssText="position:absolute;left:0;top:0;width:"+w*n+"px;height:"+Math.round(wh[1]*s)+"px;float:none";document.body.appendChild(box);for(var i=0;i<n;i++){var d=document.createElement("div"),f=document.createElement("iframe");d.style.cssText="width:"+w+"px;height:"+Math.round(wh[1]*s)+"px";f.width=wh[0];f.height=wh[1];f.style.cssText="border:0;transform-origin:0 0;transform:scale("+s+")";d.attachShadow({mode:"closed"}).appendChild(f);box.appendChild(d);G[g].push(f);
  f.onload=function(){this.contentWindow.addEventListener("keydown",next,true);if(!--left)setTimeout(async function(){await Promise.all([make(0,b0),make(1,b0+1)]);show()},1500)};
  f.srcdoc=h.replace("<head>",'<head><base href="'+location.origin+'/"><script src="/zz-pre.js?r=&t='+(q.get("dark")?"dark":"")+"&q="+encodeURIComponent("film&"+(q.get("q")||""))+"&acts="+encodeURIComponent(q.get("acts")||"")+'"><\/script>')}}});
 addEventListener("keydown",next);addEventListener("blur",function(){setTimeout(function(){window.focus()},30)});
})();

// ?v=390x844~route~scrollY,...&s=0.7&q=extra-query : the try-out page in frames of any size
(function(){var q=new URLSearchParams(location.search),s=Number(q.get("s")||1);fetch("/zz-app.html?"+Date.now()).then(function(r){return r.text()}).then(function(h){
 (q.get("v")||"390x844~~0").split(",").forEach(function(x){var p=x.split("~"),wh=p[0].split("x").map(Number),y=Number(p[2]||0),d=document.createElement("div"),f=document.createElement("iframe");
  d.style.cssText="width:"+wh[0]*s+"px;height:"+wh[1]*s+"px";f.width=wh[0];f.height=wh[1];f.style.transform="scale("+s+")";d.appendChild(f);document.body.appendChild(d);
  if(p[1]==="@"){fetch("/index.html?"+Date.now()).then(function(r){return r.text()}).then(function(t){f.srcdoc=t.replace("<head>",'<head><base href="'+location.origin+'/">')})}else f.srcdoc=h.replace("<head>",'<head><base href="'+location.origin+'/"><meta name="q" content="'+(q.get("q")||"")+'"><script src="/zz-pre.js?r='+encodeURIComponent(p[1]||"")+"&q="+encodeURIComponent(q.get("q")||"")+"&t="+(p[3]||"")+'"><\/script>');
  if(y||p[4])setTimeout(function(){f.contentWindow.scrollTo(0,y)},Number(q.get("w")||5000));
 })})})();

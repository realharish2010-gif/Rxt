// ?v=390x844~route~scrollY~dark,...&s=0.7&q=extra-query&w=5000&do=click|.sel;wait|600;type|#x|words;key|Escape : the try-out page in frames of any size
(function(){var q=new URLSearchParams(location.search),s=Number(q.get("s")||1);
 function run(w,steps){var i=0;(function next(){if(i>=steps.length)return;var p=steps[i++].split("|"),e=p[1]&&p[0]!=="wait"&&p[0]!=="key"&&p[0]!=="to"?w.document.querySelectorAll(p[1])[Number(p[3]||0)]:null,d=180;
  if(p[0]==="wait")d=Number(p[1]);else if(p[0]==="to")w.scrollTo(0,Number(p[1]));else if(p[0]==="key")w.document.dispatchEvent(new w.KeyboardEvent("keydown",{key:p[1],bubbles:true}));else if(!e)document.title="missing "+p[1];
  else if(p[0]==="click")e.click();else if(p[0]==="see")e.scrollIntoView({block:p[2]||"center",behavior:"instant"});else if(p[0]==="over")e.dispatchEvent(new w.PointerEvent("pointerover",{bubbles:true,pointerType:"mouse"}));else if(p[0]==="type"){e.value=p[2];e.dispatchEvent(new w.Event("input",{bubbles:true}));e.dispatchEvent(new w.Event("change",{bubbles:true}))}
  setTimeout(next,d)})()}
 fetch("/zz-app.html?"+Date.now()).then(function(r){return r.text()}).then(function(h){
 (q.get("v")||"390x844~~0").split(",").forEach(function(x){var p=x.split("~"),wh=p[0].split("x").map(Number),y=Number(p[2]||0),d=document.createElement("div"),f=document.createElement("iframe");
  d.style.cssText="width:"+wh[0]*s+"px;height:"+wh[1]*s+"px";f.width=wh[0];f.height=wh[1];f.style.transform="scale("+s+")";d.attachShadow({mode:"closed"}).appendChild(f);f.style.border="0";f.style.transformOrigin="0 0";f.style.background="#fff";document.body.appendChild(d);
  if(p[1]==="@"){fetch("/index.html?"+Date.now()).then(function(r){return r.text()}).then(function(t){f.srcdoc=t.replace("<head>",'<head><base href="'+location.origin+'/">')})}
  else f.srcdoc=h.replace("<head>",'<head><base href="'+location.origin+'/"><meta name="q" content="'+(q.get("q")||"")+'"><script src="/zz-pre.js?r='+encodeURIComponent(p[1]||"")+"&q="+encodeURIComponent(q.get("q")||"")+"&t="+(p[3]||"")+'"><\/script>');
  setTimeout(function(){if(y)f.contentWindow.scrollTo(0,y);if(q.get("do"))run(f.contentWindow,q.get("do").split(";"))},Number(q.get("w")||4500));
 })})})();

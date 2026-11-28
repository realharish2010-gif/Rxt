// usage: node render.js out.mp4 [fps] [onlyTimesCSV]
const {chromium}=require('playwright');const {spawn}=require('child_process');const http=require('http');const fs=require('fs');const path=require('path');
const out=process.argv[2]||'frames.mp4';const FPS=+(process.argv[3]||30);const stills=process.argv[4];
const root=__dirname;
const srv=http.createServer((q,r)=>{const p=path.join(root,decodeURIComponent(q.url.split('?')[0]));fs.readFile(p,(e,d)=>{if(e){r.writeHead(404);return r.end();}
 r.writeHead(200,{'Content-Type':p.endsWith('.js')?'text/javascript':p.endsWith('.json')?'application/json':'text/html'});r.end(d);});}).listen(8765);
(async()=>{
 const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
 const pg=await b.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1});
 pg.on('console',m=>console.log('[page]',m.text()));pg.on('pageerror',e=>console.log('[err]',e.message));
 await pg.goto('http://localhost:8765/index.html');await pg.waitForFunction('window.READY===true',null,{timeout:60000});
 await pg.evaluate('document.fonts.ready');
 if(stills){for(const t of stills.split(',')){await pg.evaluate(`renderAt(${t})`);await pg.screenshot({path:`still_${t}.png`});}await b.close();srv.close();return;}
 const D=await pg.evaluate('DURATION');const N=Math.round(D*FPS);
 const ff=spawn('ffmpeg',['-y','-v','error','-f','image2pipe','-framerate',String(FPS),'-c:v','mjpeg','-i','-','-c:v','libx264','-preset','slow','-crf','17','-pix_fmt','yuv420p',out],{stdio:['pipe','inherit','inherit']});
 const t0=Date.now();
 for(let i=0;i<N;i++){await pg.evaluate(`renderAt(${i/FPS})`);const buf=await pg.screenshot({type:'jpeg',quality:95});
  if(!ff.stdin.write(buf))await new Promise(r=>ff.stdin.once('drain',r));if(i%60===0)console.log(`frame ${i}/${N} ${((Date.now()-t0)/1000).toFixed(0)}s`);}
 ff.stdin.end();await new Promise(r=>ff.on('close',r));await b.close();srv.close();console.log('done',out);
})();

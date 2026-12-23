/* Streamlit v1 component protocol; all UI is local and no CDN is used. */
const root=document.getElementById('root');
let activeMode='', args={}, signature='', cleanup=()=>{}, cropSync=null;
const send=(type,extra={})=>window.parent.postMessage({isStreamlitMessage:true,type,...extra},'*');
const height=()=>send('streamlit:setFrameHeight',{height:Math.ceil(root.getBoundingClientRect().height)+8});
const event=(payload)=>send('streamlit:setComponentValue',{value:{...payload,token:Date.now().toString(36)+Math.random().toString(36).slice(2)},dataType:'json'});
function el(tag,cls='',text=''){const n=document.createElement(tag);if(cls)n.className=cls;if(text)n.textContent=text;return n}
function button(text,fn,cls=''){const b=el('button',cls,text);b.type='button';b.addEventListener('click',fn);return b}
const deep=x=>x.map(p=>p.slice());
const clamp=(n,a=0,b=1)=>Math.max(a,Math.min(b,n));
function valid(p){let signs=[];let area=0;for(let i=0;i<4;i++){let a=p[i],b=p[(i+1)%4],c=p[(i+2)%4];signs.push((b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0]));area+=a[0]*b[1]-b[0]*a[1]}return signs.every(x=>x>0.000005)&&area>.0006}
function crop(a){
 const stage=el('div','stage'), canvas=el('canvas'),mag=el('canvas','mag'),bar=el('div','bar'),hint=el('p','hint','Drag the corners or edges. Changes save when you release.');
 const exit=button("Exit fullscreen",()=>document.exitFullscreen(),"exit-full");stage.append(canvas,mag,exit); root.append(stage,bar,hint);
 const img=new Image();let points=deep(a.points), initial=deep(a.initial||a.points), geom=null,drag=null;
 const ctx=canvas.getContext('2d'), mctx=mag.getContext('2d');mag.width=180;mag.height=180;
 // Retain the canvas element and fullscreen state when Streamlit acknowledges edits.
 let pending=null;
 const commit=()=>{pending=JSON.stringify(points);event({action:'crop',points:deep(points)})};
 cropSync=next=>{const incoming=JSON.stringify(next.points);
   if(pending===incoming)pending=null;
   if(!drag&&!pending){points=deep(next.points);initial=deep(next.initial||next.points);draw()}
 };
 function layout(){if(!img.naturalWidth)return;let width=stage.clientWidth||320;let full=document.fullscreenElement===stage;
   let h=full?stage.clientHeight:Math.min(560,Math.max(220,width*img.naturalHeight/img.naturalWidth));
   let dpr=Math.min(2,window.devicePixelRatio||1);canvas.style.height=h+'px';canvas.width=Math.round(width*dpr);canvas.height=Math.round(h*dpr);ctx.setTransform(dpr,0,0,dpr,0,0);
   let s=Math.min((width-28)/img.naturalWidth,(h-28)/img.naturalHeight),iw=img.naturalWidth*s,ih=img.naturalHeight*s;geom={x:(width-iw)/2,y:(h-ih)/2,w:iw,h:ih,cw:width,ch:h};draw();height();
 }
 const screen=p=>[geom.x+p[0]*geom.w,geom.y+p[1]*geom.h];
 function draw(){if(!geom)return;let g=geom;ctx.clearRect(0,0,g.cw,g.ch);ctx.drawImage(img,g.x,g.y,g.w,g.h);
   let xy=points.map(screen);ctx.beginPath();ctx.rect(g.x,g.y,g.w,g.h);ctx.moveTo(...xy[0]);xy.slice(1).forEach(p=>ctx.lineTo(...p));ctx.closePath();ctx.fillStyle='rgba(0,0,0,.59)';ctx.fill('evenodd');
   ctx.beginPath();ctx.moveTo(...xy[0]);xy.slice(1).forEach(p=>ctx.lineTo(...p));ctx.closePath();ctx.strokeStyle='#51e8bd';ctx.lineWidth=2.5;ctx.stroke();
   xy.forEach((p,i)=>{let q=xy[(i+1)%4];let x=(p[0]+q[0])/2,y=(p[1]+q[1])/2;ctx.fillStyle='#153c38';ctx.strokeStyle='#fff';ctx.lineWidth=2;ctx.fillRect(x-7,y-7,14,14);ctx.strokeRect(x-7,y-7,14,14)});
   xy.forEach((p,i)=>{ctx.beginPath();ctx.arc(...p,13,0,Math.PI*2);ctx.fillStyle='#fff';ctx.fill();ctx.lineWidth=3;ctx.strokeStyle='#087f73';ctx.stroke();ctx.beginPath();ctx.arc(...p,4,0,Math.PI*2);ctx.fillStyle='#087f73';ctx.fill()});
 }
 function loc(e){const r=canvas.getBoundingClientRect();return [e.clientX-r.left,e.clientY-r.top]}
 function dist(p,q){return Math.hypot(p[0]-q[0],p[1]-q[1])}
 function segDist(p,a,b){let dx=b[0]-a[0],dy=b[1]-a[1],t=clamp(((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy||1));return dist(p,[a[0]+t*dx,a[1]+t*dy])}
 function zoom(p){mag.style.display='block';let cx=p[0]*img.naturalWidth,cy=p[1]*img.naturalHeight;let span=Math.max(20,Math.min(img.naturalWidth,img.naturalHeight)*.11);mctx.fillStyle='#102226';mctx.fillRect(0,0,180,180);mctx.drawImage(img,cx-span/2,cy-span/2,span,span,0,0,180,180);mctx.strokeStyle='#51e8bd';mctx.lineWidth=2;mctx.beginPath();mctx.moveTo(70,90);mctx.lineTo(110,90);mctx.moveTo(90,70);mctx.lineTo(90,110);mctx.stroke()}
 canvas.addEventListener('pointerdown',e=>{if(!geom)return;let p=loc(e),xy=points.map(screen);let ds=xy.map(x=>dist(p,x)),i=ds.indexOf(Math.min(...ds)),type='corner';
   if(ds[i]>30){let es=xy.map((x,j)=>segDist(p,x,xy[(j+1)%4]));i=es.indexOf(Math.min(...es));if(es[i]>22)return;type='edge'}
   e.preventDefault();canvas.setPointerCapture(e.pointerId);drag={i,type,start:p,original:deep(points),id:e.pointerId};zoom(points[i]);
 });
 canvas.addEventListener('pointermove',e=>{if(!drag||e.pointerId!==drag.id)return;e.preventDefault();let p=loc(e),dx=(p[0]-drag.start[0])/geom.w,dy=(p[1]-drag.start[1])/geom.h, q=deep(drag.original);let ids=drag.type==='corner'?[drag.i]:[drag.i,(drag.i+1)%4];dx=clamp(dx,-Math.min(...ids.map(i=>q[i][0])),1-Math.max(...ids.map(i=>q[i][0])));dy=clamp(dy,-Math.min(...ids.map(i=>q[i][1])),1-Math.max(...ids.map(i=>q[i][1])));ids.forEach(i=>{q[i][0]+=dx;q[i][1]+=dy});if(valid(q)){points=q;draw();zoom(ids.length===1?q[ids[0]]:[(q[ids[0]][0]+q[ids[1]][0])/2,(q[ids[0]][1]+q[ids[1]][1])/2])}});
 function stop(e){if(!drag||e.pointerId!==drag.id)return;drag=null;mag.style.display='none';commit()}
 canvas.addEventListener('pointerup',stop);canvas.addEventListener('pointercancel',stop);
 bar.append(button('↺ Reset',()=>{points=deep(initial);draw();commit()}),button('Full image',()=>{points=[[0,0],[1,0],[1,1],[0,1]];draw();commit()}),button('⛶ Fullscreen',async()=>{try{if(document.fullscreenElement===stage)await document.exitFullscreen();else await stage.requestFullscreen()}catch{hint.textContent='Fullscreen is unavailable in this browser. You can still drag the full-width editor.'}}));
 const ro=new ResizeObserver(layout);ro.observe(stage);document.addEventListener('fullscreenchange',layout);img.onload=layout;img.src=a.image;
 cleanup=()=>{cropSync=null;ro.disconnect();document.removeEventListener('fullscreenchange',layout)};
}
function camera(){
 let stream=null,blob=null,url=null,disposed=false,generation=0;const status=el('p','hint','Take a photo with your rear camera or use the live preview.');
 const video=el('video','preview');video.autoplay=true;video.playsInline=true;video.muted=true;video.hidden=true;const photo=el('img','preview');photo.hidden=true;
 const bar=el('div','bar'),native=el('input');native.id='native';native.type='file';native.accept='image/*';native.setAttribute('capture','environment');const nativeLabel=el('label','button primary','Take photo');nativeLabel.htmlFor='native';nativeLabel.tabIndex=0;nativeLabel.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();native.click()}};
 function stop(){generation++;stream?.getTracks().forEach(t=>t.stop());stream=null;video.srcObject=null;video.hidden=true;snap.disabled=true}
 function release(){if(url)URL.revokeObjectURL(url);url=null;blob=null;photo.hidden=true;photo.removeAttribute('src');confirm.disabled=true;retake.disabled=true}
 function preview(b){if(!b)return;stop();release();blob=b;url=URL.createObjectURL(b);photo.src=url;photo.hidden=false;confirm.disabled=true;retake.disabled=false;status.textContent='Loading original photo preview…';height()}
 native.onchange=()=>{if(native.files[0])preview(native.files[0]);native.value=''};
 const live=button('Live camera',async()=>{try{release();if(!navigator.mediaDevices?.getUserMedia)throw Error('Live camera requires a secure HTTPS connection. Use the native photo option.');stop();let requested=++generation;live.disabled=true;const s=await navigator.mediaDevices.getUserMedia({audio:false,video:{facingMode:{ideal:'environment'},width:{ideal:9999},height:{ideal:9999}}});if(disposed||requested!==generation){s.getTracks().forEach(t=>t.stop());return}stream=s;let track=s.getVideoTracks()[0],cap=track.getCapabilities?.();if(cap?.width?.max&&cap?.height?.max){try{await track.applyConstraints({width:{ideal:cap.width.max},height:{ideal:cap.height.max}})}catch{}}
 if(disposed||requested!==generation){s.getTracks().forEach(t=>t.stop());return}video.srcObject=s;video.hidden=false;await video.play();status.textContent='Position the document inside the camera preview.';snap.disabled=false;height()}catch(e){stop();status.textContent='Could not access the camera. Allow camera permission, use Take photo, or upload an image.';height()}finally{live.disabled=false}});
 const snap=button('Capture',async()=>{try{if(!stream)return;snap.disabled=true;let started=generation,t=stream.getVideoTracks()[0],b=null;if(window.ImageCapture){try{let capture=new ImageCapture(t),caps=await capture.getPhotoCapabilities?.(),opts={};if(caps?.imageWidth?.max)opts.imageWidth=caps.imageWidth.max;if(caps?.imageHeight?.max)opts.imageHeight=caps.imageHeight.max;try{b=await capture.takePhoto(opts)}catch{b=await capture.takePhoto()}}catch{}}if(!b){let c=document.createElement('canvas');c.width=video.videoWidth;c.height=video.videoHeight;if(!c.width||!c.height)throw Error('Camera not ready.');c.getContext('2d').drawImage(video,0,0);b=await new Promise(r=>c.toBlob(r,'image/png'))}if(started===generation&&!disposed)preview(b);snap.disabled=true}catch(e){status.textContent='Could not capture a photo. Try again.';snap.disabled=!stream;height()}});
 const confirm=button('Use photo',()=>{if(!blob)return;if(blob.size>100*1024*1024){status.textContent='Photo is larger than 100 MB. Choose a smaller original.';return}confirm.disabled=true;let reader=new FileReader();reader.onload=()=>{event({action:'capture',data:reader.result,name:blob.name||'camera.'+(blob.type==='image/png'?'png':'jpg')});release();status.textContent='Photo added. Capture the next page when ready.';height()};reader.onerror=()=>{confirm.disabled=false;status.textContent='Could not read photo.'};reader.readAsDataURL(blob)},'primary');
 const retake=button('Retake',()=>{stop();release();status.textContent='Take another photo using the native or live camera.';height()});
 snap.disabled=confirm.disabled=retake.disabled=true;bar.append(native,nativeLabel,live,snap,retake,confirm);root.append(status,bar,video,photo);video.onloadedmetadata=height;photo.onerror=()=>{if(!blob)return;photo.hidden=true;const heif=/heic|heif/i.test(blob.type+' '+(blob.name||''));confirm.disabled=!heif;status.textContent=heif?'This browser cannot display HEIC preview. Confirm to decode the full original on the server, or retake as JPEG.':'Could not preview this image. Retake or choose a valid JPEG/PNG.';height()};photo.onload=()=>{height();if(!blob)return;confirm.disabled=false;let c=document.createElement('canvas'),scale=Math.min(1,800/Math.max(photo.naturalWidth,photo.naturalHeight));c.width=Math.max(1,Math.round(photo.naturalWidth*scale));c.height=Math.max(1,Math.round(photo.naturalHeight*scale));let ctx=c.getContext('2d',{willReadFrequently:true});ctx.drawImage(photo,0,0,c.width,c.height);let px=ctx.getImageData(0,0,c.width,c.height).data,w=c.width,h=c.height,g=new Float32Array(w*h);for(let i=0;i<g.length;i++)g[i]=.299*px[i*4]+.587*px[i*4+1]+.114*px[i*4+2];let sum=0,sq=0,n=0,mean=0;for(let i=0;i<g.length;i++)mean+=g[i];mean/=g.length;for(let y=1;y<h-1;y++)for(let x=1;x<w-1;x++){let i=y*w+x,v=4*g[i]-g[i-1]-g[i+1]-g[i-w]-g[i+w];sum+=v;sq+=v*v;n++}let variance=n?sq/n-(sum/n)**2:0;status.textContent=(variance<60?'Your image may be blurry. Retake for better results. ':'')+(mean<75?'Add more light. ':'')+'Use the photo or retake it.';height()};
 cleanup=()=>{disposed=true;stop();release()};
}
function pages(a){
 let strip=el('div','strip'),hint=el('p','hint','Tap a page to edit or drag to reorder.');root.append(strip,hint);
 let drag=null;
 for(const [i,p] of a.pages.entries()){
  let card=el('div','thumb'+(p.id===a.selected?' active':''));card.dataset.id=p.id;let pick=button('',()=>event({action:'select',id:p.id}),'pick'),img=el('img');img.src=p.thumb;img.alt='Page '+(i+1);pick.append(img,el('div','name',(i+1)+'. '+p.name));let grip=button('↔ Reorder',()=>{},'drag');grip.setAttribute('aria-label','Drag page '+(i+1));card.append(pick,grip);strip.append(card);
  grip.onpointerdown=e=>{e.preventDefault();grip.setPointerCapture(e.pointerId);drag={id:p.id,card,target:p.id};card.classList.add('dragging')};
  grip.onpointermove=e=>{if(!drag)return;let r=strip.getBoundingClientRect();if(e.clientX>r.right-40)strip.scrollLeft+=12;else if(e.clientX<r.left+40)strip.scrollLeft-=12;let target=document.elementFromPoint(e.clientX,e.clientY)?.closest('.thumb');strip.querySelectorAll('.target').forEach(n=>n.classList.remove('target'));if(target){target.classList.add('target');drag.target=target.dataset.id}};
  grip.onpointerup=()=>{if(!drag)return;let ids=a.pages.map(x=>x.id),from=ids.indexOf(drag.id),to=ids.indexOf(drag.target);drag.card.classList.remove('dragging');strip.querySelectorAll('.target').forEach(n=>n.classList.remove('target'));drag=null;if(from!==to){ids.splice(to,0,ids.splice(from,1)[0]);event({action:'order',ids})}};
  grip.onpointercancel=()=>{drag?.card.classList.remove('dragging');drag=null;strip.querySelectorAll('.target').forEach(n=>n.classList.remove('target'))};
 }
}

function filters(a){
 const strip=el('div','filters');strip.setAttribute('aria-label','Enhancement filters');root.append(strip);
 for(const f of a.filters){const b=button('',()=>event({action:'filter',label:f.label}),'filter'+(f.label===a.selected?' active':''));
 b.setAttribute('aria-pressed',String(f.label===a.selected));b.setAttribute('aria-label',f.label);
 const im=el('img');im.src=f.image;im.alt='';b.append(im,el('span','',f.label));strip.append(b)}
 const chosen=strip.querySelector('.active');if(chosen)strip.scrollLeft=Math.max(0,chosen.offsetLeft-strip.offsetLeft-8);
}
function applyTheme(theme){
 const css=document.documentElement.style;if(!theme)return;
 css.setProperty('--surface',theme.backgroundColor||'#fff');css.setProperty('--muted',theme.secondaryBackgroundColor||'#f1f5f6');css.setProperty('--ink',theme.textColor||'#17363a');css.setProperty('--accent',theme.primaryColor||'#087e78');
 css.setProperty('--line',theme.base==='dark'?'#58646d':'#c7d6d7');css.colorScheme=theme.base==='dark'?'dark':'light';
}

window.addEventListener('message',e=>{if(e.source!==window.parent||e.data?.type!=='streamlit:render')return;let a=e.data.args||{};applyTheme(a.dark?{base:"dark",backgroundColor:"#121820",secondaryBackgroundColor:"#222c36",textColor:"#e7eef3",primaryColor:"#3bc6b2"}:e.data.theme);let sig=a.mode==='crop'?a.image+'|'+JSON.stringify(a.initial):a.mode==='pages'?JSON.stringify(a.pages)+'|'+a.selected:a.mode==='filters'?JSON.stringify(a.filters)+'|'+a.selected:a.mode;
 args=a;
 if(sig!==signature||activeMode!==a.mode){cleanup();cleanup=()=>{};signature=sig;activeMode=a.mode;root.replaceChildren();if(a.mode==='crop')crop(a);else if(a.mode==='camera')camera();else if(a.mode==='pages')pages(a);else if(a.mode==='filters')filters(a)}else if(a.mode==='crop'&&cropSync){cropSync(a)}height()});
new ResizeObserver(height).observe(root);window.addEventListener('pagehide',()=>cleanup());send('streamlit:componentReady',{apiVersion:1});height();

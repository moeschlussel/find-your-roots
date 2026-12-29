'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {spawn} = require('node:child_process');
const {once} = require('node:events');
const {createRequire} = require('node:module');

const SIZE = 1080, FPS = 24;
const INK = '#202421', PAPER = '#f8f6ef', FAINT = '#dad8cf', ACCENT = '#f4d445';
const clamp = x => Math.max(0, Math.min(1, x));
const smooth = x => (x=clamp(x), x*x*(3-2*x));
const lerp = (a,b,t) => a+(b-a)*t;
const string = (x,n) => typeof x === 'string' && x.trim().length && x.length <= n && !/[\r\n]/.test(x);

function validate(s) {
  if (!s || !string(s.title,72) || !string(s.root,55) || !string(s.opening,110)
    || !string(s.closing,110) || typeof s.fictional !== 'boolean'
    || !Number.isFinite(s.duration) || s.duration < 18 || s.duration > 90
    || !Array.isArray(s.beats) || s.beats.length !== 3) throw Error('Expected 3 beats, a title, root, opening, closing, fictional flag, and 18–90 seconds.');
  if (s.rootPortrait && (!string(s.rootPortrait,400) || s.rootPortraitApproved !== true)) throw Error('The local root portrait needs rootPortraitApproved:true.');
  const end = s.duration-4;
  s.beats.forEach((b,i)=>{
    const next = s.beats[i+1]?.at ?? end;
    if (!b || !Number.isFinite(b.at) || b.at < 2.5 || next-b.at < 3.6
      || !Number.isFinite(b.highlightAt) || b.highlightAt < b.at+1 || b.highlightAt > next-.8
      || !string(b.year,12) || !string(b.name,54) || !string(b.detail,88)
      || !string(b.voice,110) || !string(b.credit,112)) throw Error('Invalid fields or timing on beat '+(i+1));
    if (!s.fictional && (b.approved !== true || !b.record || !string(b.source,300)))
      throw Error('Real beat '+(i+1)+' needs approved:true, a local record crop, and a source locator.');
    if (b.record && !string(b.record,400)) throw Error('Invalid local image.');
    if (b.highlight && (!b.record || !Array.isArray(b.highlight) || b.highlight.length!==4
      || b.highlight.some(x=>!Number.isFinite(x)||x<0||x>1)
      || b.highlight[2]<=0 || b.highlight[3]<=0 || b.highlight[0]+b.highlight[2]>1 || b.highlight[1]+b.highlight[3]>1))
      throw Error('Highlight must be [left,top,width,height] inside the record image.');
  });
  return s;
}
function local(base,p) {
  if (typeof p !== 'string' || path.isAbsolute(p) || /^[a-z]+:/i.test(p)) throw Error('Media must be relative local files.');
  const full=fs.realpathSync(path.resolve(base,p));
  if (!full.startsWith(base+path.sep) || !fs.statSync(full).isFile()) throw Error('Media must stay inside the private story folder.');
  return full;
}
const spot = [{x:328,y:798},{x:416,y:610},{x:307,y:408},{x:395,y:203}];

function draw(ctx,s,images,t,portrait) {
  const fill=(c,x,y,w,h)=>{ctx.fillStyle=c;ctx.fillRect(x,y,w,h);};
  const line=(c,w,...p)=>{ctx.strokeStyle=c;ctx.lineWidth=w;ctx.lineCap='round';ctx.beginPath();ctx.moveTo(...p[0]);for(const q of p.slice(1))ctx.lineTo(...q);ctx.stroke();};
  const point=(x,y,r,c)=>{ctx.beginPath();ctx.fillStyle=c;ctx.arc(x,y,r,0,2*Math.PI);ctx.fill();};
  function label(str,x,y,size,max=930,color=INK,weight=500,align='left'){
    ctx.fillStyle=color;ctx.font=weight+' '+size+'px sans-serif';ctx.textAlign=align;ctx.fillText(str,x,y,max);
  }
  function section(a,fn){ctx.save();ctx.globalAlpha*=clamp(a);fn();ctx.restore();}
  fill(PAPER,0,0,SIZE,SIZE);
  const last=s.duration-4;
  let index=s.beats.findLastIndex(b=>t>=b.at), zoom=1, dx=0, dy=0;
  if (index>=0) {
    const beat=s.beats[index], u=smooth((t-beat.at)/.95);
    const old=spot[index], next=spot[index+1], returnToWide=smooth((t-last)/1.5);
    zoom=lerp(index===0?1:1.38,1.38,u);dx=lerp(index===0?0:250-old.x*1.38,250-next.x*1.38,u);
    dy=lerp(index===0?0:522-old.y*1.38,522-next.y*1.38,u);
    zoom=lerp(zoom,1,returnToWide);dx*=1-returnToWide;dy*=1-returnToWide;
  }
  ctx.save();ctx.translate(dx,dy);ctx.scale(zoom,zoom);
  for(let j=0;j<spot.length;j++){
    const n=spot[j];
    for(const side of [-1,1]){
      const d=side*(175+(j%2)*65), y=n.y-62;
      line(FAINT,2,[n.x,n.y],[n.x+d*.35,y],[n.x+d,y]);
      line(FAINT,2,[n.x+d,y],[n.x+d+side*63,y-47]);
      point(n.x+d,y,7,FAINT);point(n.x+d+side*63,y-47,6,FAINT);
      if(j===0 || j===2){line(FAINT,2,[n.x+d,y],[n.x+d+side*100,y+28]);point(n.x+d+side*100,y+28,5,FAINT);}
    }
    if(j)line(FAINT,4,[spot[j-1].x,spot[j-1].y],[n.x,n.y]);
  }
  for(let j=1;j<spot.length;j++){
    const a=spot[j-1],b=spot[j],p=smooth((t-(j===1?1.05:s.beats[j-2].at+2.25))/(j===1?2.3:2.0));
    if(p>0)line(INK,4,[a.x,a.y],[lerp(a.x,b.x,p),lerp(a.y,b.y,p)]);
  }
  for(let j=0;j<spot.length;j++){
    const n=spot[j], active=j===0?t>.65:j<=index+1;
    point(n.x,n.y,active?13:9,active?INK:FAINT);
    if(active)point(n.x,n.y,4,PAPER);
  }
  ctx.restore();
  label(s.fictional?'STYLE DEMO  /  FICTIONAL FAMILY':'FAMILY ARCHIVE  /  PRIVATE PREVIEW',70,90,24,940,'#63675c',620);
  if(index<0){section(smooth((t-.45)/.6),()=>{
    label(s.title,70,180,67,930,INK,760);
    if(portrait){
      const q=spot[0], z=Math.max(90/portrait.width,90/portrait.height);
      point(q.x,q.y,49,PAPER);
      ctx.save();ctx.beginPath();ctx.arc(q.x,q.y,43,0,2*Math.PI);ctx.clip();
      ctx.drawImage(portrait,q.x-portrait.width*z/2,q.y-portrait.height*z/2,portrait.width*z,portrait.height*z);ctx.restore();
    }
    label(s.root,spot[0].x+(portrait?59:27),spot[0].y+9,25,550);
    label(s.opening,72,1002,25,930,'#50564c');
  });return;}
  if(t<last) {
    const b=s.beats[index], next=s.beats[index+1]?.at??last;
    const a=smooth((t-b.at-.27)/.42)*smooth((next-t)/.27);
    section(a,()=>{
      fill(PAPER,420,208,605,706);line('#cdc9bc',2,[448,231],[994,231]);
      label(b.year,448,340,95,542,INK,770);label(b.name,450,395,42,542,INK,650);
      label(b.detail,450,440,26,542,'#51564d');
      const im=images[index], w=542,h=330, x=450,y=467;
      fill('#ece9dd',x,y,w,h);
      if(im){
        const z=Math.min(w/im.width,h/im.height), dw=im.width*z,dh=im.height*z,ix=x+(w-dw)/2,iy=y+(h-dh)/2;
        ctx.drawImage(im,ix,iy,dw,dh);
        if(b.highlight){const [l,top,hl,hh]=b.highlight;section(.54,()=>fill(ACCENT,ix+l*dw,iy+top*dh,hl*dw*smooth((t-b.highlightAt)/.55),hh*dh));}
      }else{
        label('RECORD CROP GOES HERE',x+24,y+125,26,490,'#66695e',650);
        fill(ACCENT,x+24,y+151,398*smooth((t-b.highlightAt)/.55),8);
        label('Fictional timing example',x+24,y+202,25,490,'#66695e');
      }
      label(b.credit,x,835,19,w,'#5d6259');
    });
  } else {
    section(smooth((t-last-.7)/.7),()=>{
      fill(PAPER,48,827,984,222);
      label(s.title,72,917,66,930,INK,760);
      label(s.closing,74,975,30,920,'#595d54');
    });
  }
}
function stamp(t){
  const n=Math.round(t*1000);
  return [Math.floor(n/3600000),Math.floor(n/60000)%60,Math.floor(n/1000)%60].map(x=>String(x).padStart(2,'0')).join(':')+','+String(n%1000).padStart(3,'0');
}
function subtitles(s){
  const cues=[{at:0,voice:s.opening},...s.beats,{at:s.duration-4,voice:s.closing}];
  return cues.map((b,i)=>[i+1,stamp(b.at)+' --> '+stamp((cues[i+1]?.at??s.duration)-.15),b.voice].join('\n')).join('\n\n')+'\n';
}
async function main() {
  const [config,out,voice,...rest]=process.argv.slice(2);
  if (!config || !out || rest.length || !out.toLowerCase().endsWith('.mp4')) throw Error('Usage: node render.cjs story.json output.mp4 [voice-file-relative-to-story]');
  const file=fs.realpathSync(config), base=path.dirname(file), s=validate(JSON.parse(fs.readFileSync(file,'utf8')));
  const target=path.resolve(out), captions=target.replace(/\.mp4$/i,'.srt');
  if (fs.existsSync(target)||fs.existsSync(captions)) throw Error('Output already exists; use a fresh filename.');
  const {createCanvas,loadImage}=createRequire(path.join(__dirname,'../studio/package.json'))('@napi-rs/canvas');
  const images=await Promise.all(s.beats.map(b=>b.record?loadImage(local(base,b.record)):null));
  const portrait=s.rootPortrait?await loadImage(local(base,s.rootPortrait)):null;
  const canvas=createCanvas(SIZE,SIZE), ctx=canvas.getContext('2d');
  const stage=fs.mkdtempSync(path.join(path.dirname(target),'.branch-film-'));
  try {
    const staged=path.join(stage,'film.mp4');
    const a=['-v','error','-nostdin','-f','image2pipe','-framerate',String(FPS),'-vcodec','png','-i','pipe:0'];
    if(voice) a.push('-i',local(base,voice),'-map','0:v:0','-map','1:a:0','-af','apad','-c:a','aac','-b:a','160k');
    else a.push('-an');
    const ff=spawn('ffmpeg',[...a,'-t',String(s.duration),'-c:v','libx264','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',staged],{stdio:['pipe','ignore','inherit']});
    const closed=once(ff,'close');closed.catch(()=>{});
    let pipeError; ff.stdin.on('error',e=>{pipeError=e;});
    for(let i=0;i<Math.round(s.duration*FPS);i++){
      if(pipeError || ff.exitCode!==null) break;
      draw(ctx,s,images,i/FPS,portrait);
      if(!ff.stdin.write(await canvas.encode('png'))){
        const ok=await Promise.race([once(ff.stdin,'drain').then(()=>true).catch(()=>false),closed.then(()=>false)]);
        if(!ok) break;
      }
    }
    ff.stdin.end();
    const [code]=await closed;
    if(code!==0||pipeError) throw Error('Could not complete FFmpeg export.');
    fs.writeFileSync(captions,subtitles(s),{flag:'wx',mode:0o600});
    try{fs.copyFileSync(staged,target,fs.constants.COPYFILE_EXCL);fs.chmodSync(target,0o600);}
    catch(e){fs.unlinkSync(captions);throw e;}
    console.log(target);
  } finally { fs.rmSync(stage,{recursive:true,force:true}); }
}
module.exports={validate,subtitles,local,draw};
if(require.main===module)main().catch(e=>{console.error(e.message);process.exitCode=1;});

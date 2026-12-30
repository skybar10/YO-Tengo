"use strict";
const $=id=>document.getElementById(id);
const L3=`<svg viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><path d="M9.69 10.04A5.28 5.28 0 1 1 6.71 17.23" stroke-width="3.2"/><path d="M17.72 7.58A9.68 9.68 0 0 1 17.05 22.93" stroke-width="2.5" opacity=".6"/><path d="M20.55 4.21A14.08 14.08 0 0 1 19.58 26.53" stroke-width="1.8" opacity=".32"/><circle cx="11.5" cy="15" r="2.1" fill="#ff3b30" stroke="none"/></svg>`;
document.querySelectorAll("[data-logo]").forEach(e=>e.innerHTML=L3);
/* los mismos dibujos que la ventana (grilla 24, trazo 1.75, puntas redondas; rellenos solo los de reproducir) */
const S=p=>`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">${p}</svg>`;
const F=p=>`<svg viewBox="0 0 24 24" fill="currentColor">${p}</svg>`;
const BI={
  add:S('<circle cx="12" cy="12" r="8.5"/><path d="M12 8v8M8 12h8"/>'),
  added:'<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9.25" fill="currentColor"/><path d="M8 12.3l2.8 2.8 5.2-5.6" fill="none" stroke="#fff" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  down:S('<path d="M12 4v11M7 10.5l5 5 5-5M5 20h14"/>'),
  check:S('<path d="M5 12.5l4.5 4.5L19 7.5"/>'),
  play:F('<path d="M7.5 5.2v13.6a.9.9 0 0 0 1.4.8l10.4-6.8a.9.9 0 0 0 0-1.6L8.9 4.4a.9.9 0 0 0-1.4.8z"/>'),
  pause:F('<rect x="6" y="5" width="4" height="14" rx="1.2"/><rect x="14" y="5" width="4" height="14" rx="1.2"/>'),
  prev:F('<path d="M18 6.1v11.8a.9.9 0 0 1-1.4.7L8.4 12.7a.9.9 0 0 1 0-1.4l8.2-5.9a.9.9 0 0 1 1.4.7z"/><rect x="5" y="5" width="2.4" height="14" rx="1"/>'),
  next:F('<path d="M6 6.1v11.8a.9.9 0 0 0 1.4.7l8.2-5.9a.9.9 0 0 0 0-1.4L7.4 5.4A.9.9 0 0 0 6 6.1z"/><rect x="16.6" y="5" width="2.4" height="14" rx="1"/>'),
};
document.addEventListener("contextmenu",e=>e.preventDefault());

const ready=()=>window.pywebview&&window.pywebview.api?Promise.resolve():new Promise(r=>addEventListener("pywebviewready",r,{once:true}));
const api=()=>window.pywebview.api;
const ytId=u=>{const m=(u||"").match(/(?:youtube\.com\/(?:watch\?(?:[^#\s]*?&)?v=|shorts\/|live\/|embed\/)|youtu\.be\/)([A-Za-z0-9_-]{11})(?![A-Za-z0-9_-])/i);return m?m[1]:null};
function fmt(s){s=Math.round(s);const h=Math.floor(s/3600),m=Math.floor(s%3600/60),x=s%60;
  return h?`${h}:${String(m).padStart(2,"0")}:${String(x).padStart(2,"0")}`:`${m}:${String(x).padStart(2,"0")}`}
function el(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!=null)e.textContent=text;return e}

const bub=$("bub"),circ=$("circ"),pill=$("pill"),pc=$("pc"),pfill=$("pfill");
let st="idle",info=null,p=0,msg="",open=false,side="r",hoverT=null,collapseT=null,shrinkT=null,backT=null;
let link=true;   // ¿está el módulo link? (2.2) sin él, la burbuja solo maneja lo que suena
let music=null,pressing=false,dragging=false;
const HOVER_MS=150,LEAVE_MS=400,SHRINK_MS=230;

function btn(cls,text,title,fn){const b=el("button",cls,text);if(title)b.title=title;b.onclick=fn;return b}
/* botón con dibujo fijo de este archivo (nunca texto de afuera) */
function ibtn(cls,ic,title,fn){const b=btn(cls,null,title,fn);b.innerHTML=BI[ic];return b}
/* lo que está sonando: guardar, tema y artista, anterior · reproducir · siguiente (los controles los ejecuta la ventana principal) */
function musicRow(){
  const cmd=c=>()=>api().bub_music(c);
  const fav=ibtn("k fav"+(music.fav?" on":""),music.fav?"added":"add",music.fav?"sacar de tus favoritos":"agregar a tus favoritos",cmd("fav"));
  const t=el("div","mt");t.append(el("div","a",music.title),el("div","b",music.artist||""));t.title=music.title;
  const pv=ibtn("k sm","prev","anterior",cmd("prev")),pp=ibtn("k sm big",music.playing?"pause":"play","reproducir o pausar",cmd("toggle")),nx=ibtn("k sm","next","siguiente",cmd("next"));
  nx.disabled=!music.next;
  return [fav,t,pv,pp,nx];
}
function render(){
  pfill.style.width=st==="dl"?p+"%":st==="done"?"100%":"0";
  pill.classList.toggle("done",st==="done");
  circ.classList.toggle("play",!!(music&&music.playing)&&st!=="hot");
  if(st==="dl"){const s=el("span","ptx",p>=95?"preparando… ":"descargando… ");s.append(el("b",null,Math.floor(p)+"%"));pc.replaceChildren(s);return;}
  if(st==="done"){const b=btn("ptx red",null,null,()=>api().open_folder()),i=el("span","ii");i.innerHTML=BI.check;b.append(i,document.createTextNode("listo · abrir carpeta"));pc.replaceChildren(b);return;}
  if(st==="msg"){pc.replaceChildren(el("span","ptx red",msg));return;}
  if(st==="hot"){
    const g=ibtn("k go","down","bajar el audio completo del link copiado",go);g.disabled=info.failed;
    if(music){pc.replaceChildren(...musicRow(),g);return;}
    const d=info.dur!=null?fmt(info.dur):"…",t=el("span","ptx",`link copiado · ${d}`);
    t.title=info.title||"";pc.replaceChildren(t,g);
    return;
  }
  if(music){pc.replaceChildren(...musicRow());return;}
  if(!link){pc.replaceChildren(el("span","ptx","no está sonando nada · clic para abrir"));return;}
  pc.replaceChildren(el("span","ptx","copiá un link de un video"),btn("k txt","pegar",null,paste));
}
function flash(text){st="msg";msg=text;circ.classList.remove("hot");render();clearTimeout(backT);backT=setTimeout(()=>{if(st==="msg"){st="idle";info=null;render();scheduleCollapse();}},2600);}

/* copiar un link solo enciende la burbuja: la consulta a internet se hace recién al pasar el mouse o tocarla */
function setLink(url,now){
  if(st==="dl"||!link)return;
  clearTimeout(backT);
  info={url,id:null,dur:null,title:"",loading:null,failed:false};st="hot";circ.classList.add("hot");render();
  if(now)lookup();
}
function lookup(){
  if(!info)return Promise.resolve(false);
  if(info.id)return Promise.resolve(true);
  if(info.loading)return info.loading;
  const cur=info;
  cur.loading=(async()=>{
    await ready();
    let r;try{r=await api().info(cur.url);}catch(e){r={ok:false,error:"no pude leer ese video."};}
    cur.loading=null;
    if(info!==cur)return false;
    if(!r.ok){cur.failed=true;flash(r.error);return false;}
    cur.id=r.id;cur.dur=r.duration;cur.title=r.title;if(st==="hot")render();
    return true;
  })();
  return cur.loading;
}
async function paste(){await ready();const url=await api().paste();if(url)setLink(url,true);else flash("no hay un link de video copiado.");}
async function go(){
  if(!info||info.failed)return;
  if(!info.id&&!await lookup())return;
  if(!info||!info.id||st!=="hot")return;
  st="dl";p=0;circ.classList.remove("hot");render();
  if(!await api().bub_download({id:info.id,duration:info.dur})){flash("ya hay una descarga en curso.");}
}

window.app={
  clip(url){setLink(url);},
  link(on){link=!!on;if(!link&&st==="hot"){st="idle";info=null;circ.classList.remove("hot");}render();},
  reset(){st="idle";info=null;open=false;clearTimeout(shrinkT);bub.className="bub "+side;circ.classList.remove("hot","drag");render();},
  hello(){circ.classList.remove("hello");void circ.offsetWidth;circ.classList.add("hello");setTimeout(()=>circ.classList.remove("hello"),1700);},
  side(d){side=d==="l"?"l":"r";bub.classList.toggle("l",side==="l");bub.classList.toggle("r",side==="r");},
  theme(t){document.body.classList.toggle("light",t==="light");},
  music(m){music=m&&m.title?m:null;render();},
  ring(v){const on=v!=null&&v>=0;circ.classList.toggle("dl",on);if(on)circ.style.setProperty("--p",Math.min(100,v));},
  drag(on){dragging=!!on;circ.classList.toggle("drag",dragging);if(dragging){clearTimeout(hoverT);open=false;bub.classList.remove("open");}},
  ev([name,d]){
    if(name==="progress"){p=d.p;render();}
    if(name==="done"){st="done";render();clearTimeout(backT);backT=setTimeout(()=>{if(st==="done"){st="idle";info=null;render();scheduleCollapse();}},3500);}
    if(name==="error"){flash(d.msg);}
  }
};

/* desplegar y plegar ocurre solo en pantalla: la ventana no cambia de tamaño,
   Python solo ajusta la zona que recibe clics */
function expand(){
  clearTimeout(collapseT);clearTimeout(hoverT);clearTimeout(shrinkT);leaveTok++;
  if(open||pressing||dragging)return;
  open=true;ready().then(()=>api().bub_open(true));
  render();
  if(st==="hot")lookup();
  requestAnimationFrame(()=>bub.classList.add("open"));
}
function collapse(){
  if(!open||st==="dl")return;
  open=false;bub.classList.remove("open");
  clearTimeout(shrinkT);
  shrinkT=setTimeout(()=>{if(!open)api().bub_open(false);},SHRINK_MS);
}
/* antes de plegar se confirma con Windows que el puntero salió de verdad */
let leaveTok=0;
function scheduleCollapse(){clearTimeout(collapseT);const tok=++leaveTok;collapseT=setTimeout(()=>tryCollapse(tok),LEAVE_MS);}
async function tryCollapse(tok){
  if(!open||st==="dl"||tok!==leaveTok)return;
  let inside=false;try{inside=await api().bub_inside();}catch(e){}
  if(tok!==leaveTok)return;
  if(inside){collapseT=setTimeout(()=>tryCollapse(tok),250);return;}
  collapse();
}

document.documentElement.addEventListener("mouseleave",scheduleCollapse);
pill.addEventListener("mouseenter",()=>{clearTimeout(collapseT);leaveTok++;});
circ.addEventListener("mouseenter",()=>{clearTimeout(collapseT);leaveTok++;if(!open&&!pressing){clearTimeout(hoverT);hoverT=setTimeout(expand,HOVER_MS);}});
circ.addEventListener("mouseleave",()=>clearTimeout(hoverT));
/* clic en el círculo: abre la ventana; mantener apretado y deslizar: la mueve (lo sigue Python, que ve el mouse aunque salga de acá) */
circ.addEventListener("pointerdown",async e=>{
  if(e.button!==0||pressing)return;
  e.preventDefault();clearTimeout(hoverT);pressing=true;
  await ready();
  let r=null;try{r=await api().bub_press(st==="hot"&&info?info.url:null);}catch(_){}
  pressing=false;
  if(r==="click"){open=false;bub.classList.remove("open");}
});
document.addEventListener("dragover",e=>{e.preventDefault();if(link)expand();});
document.addEventListener("drop",e=>{
  e.preventDefault();
  if(!link)return;
  const t=(e.dataTransfer.getData("text/uri-list")||e.dataTransfer.getData("text/plain")||"").trim().split(/\s+/)[0];
  if(ytId(t))setLink(`https://www.youtube.com/watch?v=${ytId(t)}`,true);else flash("eso no es un link de video.");
});
render();

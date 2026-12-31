"use strict";
/* Todo lo que viene de afuera (títulos, artistas, mensajes) se muestra con textContent, nunca como HTML.
   innerHTML solo se usa con los dibujos fijos de este archivo (IC, L3, DISC). */
const $=id=>document.getElementById(id);
/* isotipo (1.6.1): la mano (dedo, pulgar y palma en una curva) girada 60° a la izquierda, abierta hacia arriba a la izquierda; las ondas quietas; el punto, lo que se tiene */
const L3=`<svg viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><path d="M9.69 10.04A5.28 5.28 0 1 1 6.71 17.23" stroke-width="3.2"/><path d="M17.72 7.58A9.68 9.68 0 0 1 17.05 22.93" stroke-width="2.5" opacity=".6"/><path d="M20.55 4.21A14.08 14.08 0 0 1 19.58 26.53" stroke-width="1.8" opacity=".32"/><circle cx="11.5" cy="15" r="2.1" fill="#ff3b30" stroke="none"/></svg>`;
const DISC=`<svg viewBox="0 0 26 26" fill="none"><circle cx="13" cy="13" r="11.5" stroke="currentColor" stroke-opacity=".8" stroke-width="1.5"/><circle cx="13" cy="13" r="7" stroke="currentColor" stroke-opacity=".25"/><circle cx="13" cy="13" r="3" fill="#ff3b30"/></svg>`;
/* puntitos para agarrar y arrastrar un archivo bajado */
const GRIP=`<svg viewBox="0 0 12 18" fill="currentColor"><circle cx="3.5" cy="4" r="1.5"/><circle cx="8.5" cy="4" r="1.5"/><circle cx="3.5" cy="9" r="1.5"/><circle cx="8.5" cy="9" r="1.5"/><circle cx="3.5" cy="14" r="1.5"/><circle cx="8.5" cy="14" r="1.5"/></svg>`;
/* íconos (1.9.1): un solo juego. grilla de 24, trazo 1.75, puntas redondas; rellenos solo los de reproducir.
   El rojo no va en el dibujo: lo pone el estado (sonando, guardado, pin prendido). */
const S=(p,w)=>`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="${w||1.75}" stroke-linecap="round" stroke-linejoin="round">${p}</svg>`;
const F=p=>`<svg viewBox="0 0 24 24" fill="currentColor">${p}</svg>`;
const IC={
  add:S('<circle cx="12" cy="12" r="8.5"/><path d="M12 8v8M8 12h8"/>'),
  added:'<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9.25" fill="currentColor"/><path d="M8 12.3l2.8 2.8 5.2-5.6" fill="none" stroke="#fff" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  more:F('<circle cx="5.5" cy="12" r="1.6"/><circle cx="12" cy="12" r="1.6"/><circle cx="18.5" cy="12" r="1.6"/>'),
  down:S('<path d="M12 4v11M7 10.5l5 5 5-5M5 20h14"/>'),
  /* agregar a la cola: lista con + · ver la cola: lista con ▶ */
  queue:S('<path d="M4 6h12M4 11h12M4 16h7"/><path d="M17.5 13.5v7M14 17h7"/>'),
  qlist:S('<path d="M4 6h12M4 11h12M4 16h7"/><path d="M15.5 13.5v7l5.5-3.5z" fill="currentColor"/>'),
  copy:S('<rect x="8.5" y="8.5" width="11.5" height="11.5" rx="2.5"/><path d="M15.5 8.5V6.5a2 2 0 0 0-2-2H6.5a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2h2"/>'),
  ext:S('<path d="M14 4h6v6M20 4l-8.5 8.5M18 14v4a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4"/>'),
  back:S('<path d="M15 5l-7 7 7 7"/>'),
  chev:S('<path d="M9 5l7 7-7 7"/>'),
  dd:S('<path d="M6 9.5l6 6 6-6"/>'),
  up:S('<path d="M6 14.5l6-6 6 6"/>'),
  play:F('<path d="M7.5 5.2v13.6a.9.9 0 0 0 1.4.8l10.4-6.8a.9.9 0 0 0 0-1.6L8.9 4.4a.9.9 0 0 0-1.4.8z"/>'),
  pause:F('<rect x="6" y="5" width="4" height="14" rx="1.2"/><rect x="14" y="5" width="4" height="14" rx="1.2"/>'),
  prev:F('<path d="M18 6.1v11.8a.9.9 0 0 1-1.4.7L8.4 12.7a.9.9 0 0 1 0-1.4l8.2-5.9a.9.9 0 0 1 1.4.7z"/><rect x="5" y="5" width="2.4" height="14" rx="1"/>'),
  next:F('<path d="M6 6.1v11.8a.9.9 0 0 0 1.4.7l8.2-5.9a.9.9 0 0 0 0-1.4L7.4 5.4A.9.9 0 0 0 6 6.1z"/><rect x="16.6" y="5" width="2.4" height="14" rx="1"/>'),
  x:S('<path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/>'),
  /* biblioteca (1.9, B): estante con dos lomos y un disco con el centro rojo */
  lib:S('<path d="M3 20h18"/><path d="M5 17V5M8.5 17V7"/><circle cx="16" cy="12" r="5"/><circle cx="16" cy="12" r="1.6" fill="#ff3b30" stroke="none"/>'),
  lists:S('<path d="M4 6h11M4 11h11M4 16h7"/><path d="M18 13v7M14.5 16.5h7"/>'),
  /* ya está en la carpeta: carpeta con tilde */
  have:S('<path d="M3.5 7.5a2 2 0 0 1 2-2h3.8l2 2h7.2a2 2 0 0 1 2 2v7.5a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z"/><path d="M9 13.2l2.2 2.2 4-4.4"/>'),
  folder:S('<path d="M3.5 7.5a2 2 0 0 1 2-2h3.8l2 2h7.2a2 2 0 0 1 2 2v7.5a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z"/>'),
  playall:S('<circle cx="12" cy="12" r="8.5"/><path d="M10.2 8.8v6.4l5-3.2z" fill="currentColor"/>'),
  gear:S('<circle cx="12" cy="12" r="3"/><circle cx="12" cy="12" r="6.6"/><path d="M12 2.6v2.8M12 18.6v2.8M2.6 12h2.8M18.6 12h2.8M5.4 5.4l2 2M16.6 16.6l2 2M5.4 18.6l2-2M16.6 7.4l2-2"/>'),
  bub:S('<circle cx="12" cy="12" r="8"/>'),
  pin:S('<path d="M9 3.5h6M10 3.5v5.5L7 13h10l-3-4V3.5M12 13v7.5"/>'),
  warn:S('<path d="M10.3 4.6L3.2 17.5A2 2 0 0 0 5 20.5h14a2 2 0 0 0 1.8-3L13.7 4.6a2 2 0 0 0-3.4 0z"/><path d="M12 9.5v4M12 17h.01"/>'),
  heart:S('<path d="M12 19.5s-7.5-4.4-7.5-9.7A4.1 4.1 0 0 1 12 7.4a4.1 4.1 0 0 1 7.5 2.4c0 5.3-7.5 9.7-7.5 9.7z"/>'),
  plus:S('<path d="M12 5v14M5 12h14"/>'),
  check:S('<path d="M5 12.5l4.5 4.5L19 7.5"/>'),
  pen:S('<path d="M5 19l1-4L16.5 4.5a2.1 2.1 0 0 1 3 3L9 18z"/><path d="M14.5 6.5l3 3"/>'),
  music:S('<path d="M9 17.5V5.5l10.5-2v12"/><circle cx="6.5" cy="17.5" r="2.5"/><circle cx="17" cy="15.5" r="2.5"/>'),
  wave:S('<path d="M3 12h1.5M7 8.5v7M10.5 5v14M14 8v8M17.5 10v4M21 12h-.5"/>'),
  link:S('<path d="M10 14a4 4 0 0 0 5.66 0l3-3a4 4 0 1 0-5.66-5.66l-1 1"/><path d="M14 10a4 4 0 0 0-5.66 0l-3 3a4 4 0 1 0 5.66 5.66l1-1"/>'),
  nolink:S('<path d="M10 14a4 4 0 0 0 5.66 0l3-3a4 4 0 1 0-5.66-5.66l-1 1"/><path d="M14 10a4 4 0 0 0-5.66 0l-3 3a4 4 0 1 0 5.66 5.66l1-1"/><path d="M4 4l16 16"/>'),
  arch:S('<path d="M3.5 8.5h17M5 8.5v10M19 8.5v10M9.7 8.5v10M14.3 8.5v10M3 20.5h18M12 3.5l8.5 5h-17z"/>'),
  cc:S('<circle cx="12" cy="12" r="8.5"/><path d="M10.5 10a2.5 2.5 0 1 0 0 4M16 10a2.5 2.5 0 1 0 0 4"/>'),
  home:S('<path d="M4 10.5L12 4l8 6.5V19a1 1 0 0 1-1 1h-4.5v-5.5h-5V20H5a1 1 0 0 1-1-1z"/>'),
  /* 2.0: la manito del recorrido (en las novedades) */
  hand:S('<path d="M9 14.6V5a1.5 1.5 0 0 1 3 0v5.2a1.5 1.5 0 0 1 3 0v.8a1.5 1.5 0 0 1 3 0V15a6 6 0 0 1-6 6h-1.2a5 5 0 0 1-4-2l-2.7-3.7a1.5 1.5 0 0 1 2.4-1.8z"/><path d="M12 10.2v2.3M15 11v2"/>')
};
IC.grip=GRIP;
document.querySelectorAll("[data-logo]").forEach(e=>e.innerHTML=L3);
document.querySelectorAll("[data-ic]").forEach(e=>e.innerHTML=IC[e.dataset.ic]);
document.addEventListener("contextmenu",e=>{if(e.target.tagName!=="INPUT")e.preventDefault();});

const ready=()=>window.pywebview&&window.pywebview.api?Promise.resolve():new Promise(r=>addEventListener("pywebviewready",r,{once:true}));
const api=()=>window.pywebview.api;
const ytId=u=>{const m=(u||"").match(/(?:youtube\.com\/(?:watch\?(?:[^#\s]*?&)?v=|shorts\/|live\/|embed\/)|youtu\.be\/)([A-Za-z0-9_-]{11})(?![A-Za-z0-9_-])/i);return m?m[1]:null};
function fmt(s){s=Math.max(0,Math.round(s||0));const h=Math.floor(s/3600),m=Math.floor(s%3600/60),x=s%60;
  return h?`${h}:${String(m).padStart(2,"0")}:${String(x).padStart(2,"0")}`:`${m}:${String(x).padStart(2,"0")}`}
function parse(t){t=(t||"").trim();if(!t)return NaN;if(/^\d+$/.test(t))return +t;
  const p=t.split(":");if(p.length>3||p.some(v=>!/^\d+$/.test(v)))return NaN;
  if(p.slice(1).some(v=>v.length!==2||+v>59))return NaN;return p.reduce((a,v)=>a*60+ +v,0)}
function el(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!=null)e.textContent=text;return e}
function icon(e,name){e.innerHTML=IC[name];return e}
function rich(tag,cls,str){
  const e=el(tag,cls);
  String(str).split(/\{(\w+)\}/).forEach((p,i)=>{
    if(i%2){if(Object.prototype.hasOwnProperty.call(IC,p)){const s=el("span","ii");s.innerHTML=IC[p];e.append(s);}else e.append(document.createTextNode(`{${p}}`));}
    else if(p)e.append(document.createTextNode(p));});
  return e;
}
/* botón desplegable ("tipo: todos ▾"): texto y flechita dibujada */
function fhLabel(b,text,open){const i=el("span","ii");i.innerHTML=IC[open?"up":"dd"];b.replaceChildren(document.createTextNode(text+" "),i);}
function toast(m){const t=$("toast");t.textContent=m;t.classList.add("on");clearTimeout(toast._t);toast._t=setTimeout(()=>t.classList.remove("on"),2600)}
/* posición del puntero sobre una barra, de 0 a 1 */
const frac=(e,bar)=>{const r=bar.getBoundingClientRect();return r.width?Math.min(1,Math.max(0,(e.clientX-r.left)/r.width)):0};
/* arrastre sobre una barra: llama a fn al apretar y en cada movimiento */
function drag(bar,e,fn){
  fn(e);try{bar.setPointerCapture(e.pointerId);}catch(_){}
  const mv=ev=>fn(ev),up=()=>{bar.removeEventListener("pointermove",mv);bar.removeEventListener("pointerup",up);bar.removeEventListener("pointercancel",up);};
  bar.addEventListener("pointermove",mv);bar.addEventListener("pointerup",up);bar.addEventListener("pointercancel",up);
}

/* soltar algo sobre la ventana nunca navega: si es un link de video, se carga en la pestaña link */
document.addEventListener("dragover",e=>e.preventDefault());
document.addEventListener("drop",e=>{
  e.preventDefault();
  if(touring)return;
  if(e.dataTransfer&&e.dataTransfer.files&&e.dataTransfer.files.length){if(window.filesDropped)filesDropped(e);return;}
  const t=(e.dataTransfer.getData("text/uri-list")||e.dataTransfer.getData("text/plain")||"").trim().split(/\s+/)[0];
  if(ytId(t)&&!busy)app.load(`https://www.youtube.com/watch?v=${ytId(t)}`);
});

let track=null,frags=[],sel=0,busy=false,cardState="empty",dlCtx=null,tab="free";
/* módulos (2.2): cuáles están prendidos y, si se está sumando link, en qué anda */
const MOD={free:{n:"música libre",ic:"music",b:"tabFree",d:"buscá, escuchá y bajá música libre"},
  snd:{n:"sonidos",ic:"wave",b:"tabSnd",d:"efectos y ambientes para tus videos"},
  link:{n:"link",ic:"link",b:"tabLink",d:"bajá tu material desde un link"}};
let mods=Object.keys(MOD),mod={phase:null,p:0};
const hasMod=k=>mods.includes(k),firstMod=()=>mods[0];
let pref={fmt:"mp3",lfmt:"mp3",norm:false};   // lo último elegido en el menú de descarga
const isFrag=()=>$("fragOn").getAttribute("aria-pressed")==="true";
const fmtLabel=()=>pref.lfmt==="mp3"?(pref.norm?"mp3 320 · normalizado":"mp3 320"):"original";

window.app={
  init(s){
    $("folder").textContent=s.base||s.base_suggest||"";$("ver").textContent=`v${s.version} · ${s.author}`;
    document.body.classList.toggle("solid",!s.glass);termsOk=!!s.terms;baseInfo=s;
    pref={fmt:s.fmt||"mp3",lfmt:s.lfmt||"mp3",norm:!!s.norm};
    auto=s.auto!==false;
    opts=s;paintOpts();iaSeen=!!s.ia_note;upd.cur=s.version;paintUpd();paintLinked(s.linked);
    try{if(sessionStorage.ytToast){toast(sessionStorage.ytToast);delete sessionStorage.ytToast;}}catch(_){}
    setMods(s);
    newsDue=!!s.news;$("newsT").textContent=`novedades de la ${s.version}`;
    /* el recorrido se ofrece en las novedades solo a quien todavía no lo vio */
    $("newsTour").hidden=$("newsTR").hidden=!!s.tour_done;$("newsGo").textContent=s.tour_done?"seguir":"omitir";$("newsGo").className=s.tour_done?"main":"sec";
    tourOffer=!!s.tour_offer;if(!s.ia_note)fresh=true;
    steps(s);flow();
    loadFavs();refresh();if(hasMod("free"))renderHome();
    if(window.sndInit)sndInit(s);if(window.lbInit)lbInit(s);
    if(s.mod_new&&hasMod(s.mod_new)){showTab(s.mod_new);toast(`listo: ya tenés ${MOD[s.mod_new].n}`);}
    else if(tab!=="lib"&&tab!==firstMod())showTab(firstMod());
    if(s.mod_miss)toast("link no se llegó a instalar. probá de nuevo desde el +.");
    document.body.classList.remove("boot");
  },
  /* botones de la burbuja */
  music(cmd){
    if(cmd==="toggle")toggle();
    if(cmd==="next")goOn();
    if(cmd==="prev")$("pPrev").click();
    if(cmd==="fav"&&now&&!cur().lib)favTrack(cur());
  },
  shrink(on){document.body.classList.toggle("shrink",!!on);},
  load(url){if(busy||!hasMod("link"))return;showTab("link");$("url").value=url;onUrlInput();buscar();},
  ev([name,d]){
    if(name==="done")tipSoon();
    if(dlCtx&&(dlCtx.kind==="ia"||dlCtx.kind==="batch")){iaEvent(name,d);return;}
    if(name==="progress"){const sub=d.phase==="conv"?(pref.norm&&pref.lfmt==="mp3"?"normalizando el volumen…":pref.lfmt==="mp3"?"convirtiendo a mp3…":"preparando el archivo…"):(d.n>1?`fragmento ${d.k+1} de ${d.n}`:"descargando…");setCard("dl",{p:d.p,sub});}
    if(name==="done"){busy=false;dlCtx=null;lock(false);setCard("done",{n:d.n,drag:d.drag});refresh();toast(d.n>1?`listo: ${d.n} archivos en tu carpeta link`:"listo, guardado en tu carpeta link");if(window.app.libChanged)app.libChanged();}
    if(name==="error"){busy=false;dlCtx=null;lock(false);setCard("fail",{msg:d.msg});refresh();}
  }
};

/* ---------------------------------------------------------------- aviso inicial */
$("termsOk").onchange=()=>{$("termsGo").disabled=!$("termsOk").checked;};
$("termsGo").onclick=async()=>{await ready();await api().accept_terms();termsOk=true;flow();};
/* internet archive: se explica una sola vez y se invita a donar */
let iaSeen=true,newsDue=false,termsOk=true,baseInfo={},bqLegacy="keep";
let tourOffer=false,fresh=false,bqWait=false;
/* uno por vez (2.0): licencia → apoyar (de dónde sale lo que escuchás) → bienvenida y carpeta YO-Tengo → qué es YO-Tengo (quien recién instala);
   quien actualiza: novedades, con el recorrido para ver u omitir */
function flow(){
  const nb=!!baseInfo.need_base;
  $("terms").hidden=termsOk;
  $("iaNote").hidden=!(termsOk&&!iaSeen);
  $("baseQ").hidden=!(termsOk&&iaSeen&&(nb||bqWait));
  $("news").hidden=!(termsOk&&iaSeen&&!nb&&!bqWait&&newsDue);
  $("whatIs").hidden=!(termsOk&&iaSeen&&!nb&&!bqWait&&!newsDue&&tourOffer&&!touring);
  if(termsOk&&iaSeen&&nb)paintBaseQ();
  paintDots();
  if(window.introSync)introSync();
}
/* puntitos de paso: qué pantallas tocan esta vez. La ventana se recarga después de elegir la carpeta:
   la lista se guarda para la sesión y los puntitos siguen donde iban. */
let stepList=[];
function steps(s){
  const now=[];
  if(!s.terms)now.push("terms");
  if(!s.ia_note)now.push("iaNote");
  if(s.need_base)now.push("baseQ");
  if(s.ia_note&&s.news)now.push("news");else if(!s.ia_note||s.tour_offer)now.push("whatIs");
  let kept=[];try{kept=JSON.parse(sessionStorage.ytSteps||"[]");}catch(_){}
  stepList=now.length&&now.every(x=>kept.includes(x))?kept:now;
  try{sessionStorage.ytSteps=JSON.stringify(stepList);}catch(_){}
}
function paintDots(){
  document.querySelectorAll(".dots[data-step]").forEach(d=>{
    const k=stepList.indexOf(d.dataset.step);
    d.replaceChildren(...(stepList.length>1&&k>=0?stepList.map((_,i)=>el("i",i===k?"on":null)):[]));
  });
}
function paintBaseQ(){
  const b=baseInfo,old=b.legacy||[];
  /* quien recién instala: la carpeta viene con la bienvenida */
  $("bqT").textContent=fresh?"te damos la bienvenida":"¿dónde guardo tus archivos?";$("bqHi").hidden=!fresh;
  $("bqPath").textContent=b.base_pick||b.base_suggest||"";$("bqPath").title=$("bqPath").textContent;
  const cloud=!!b.base_cloud;
  icon($("bqIc"),cloud?"warn":"home");$("bqIc").classList.toggle("warn",cloud);
  $("bqNoteT").textContent=cloud?"ojo: esa carpeta está en OneDrive":"queda en tu compu";
  $("bqNote").textContent=cloud?"lo que guardes ahí también se sube a tu nube.":"no se sube a ningún lado.";
  $("bqOld").hidden=!old.length;$("bqOldPath").textContent=old.join(" y ");
  $("bqKeep").setAttribute("aria-pressed",bqLegacy==="keep");$("bqMove").setAttribute("aria-pressed",bqLegacy==="move");
}
$("bqKeep").onclick=()=>{bqLegacy="keep";paintBaseQ();};
$("bqMove").onclick=()=>{bqLegacy="move";paintBaseQ();};
$("bqPick").onclick=async()=>{await ready();let r=null;try{r=await api().base_pick();}catch(_){}
  if(!r)return;if(!r.ok){toast(r.msg);return;}baseInfo.base_pick=r.path;baseInfo.base_cloud=r.cloud;paintBaseQ();};
$("bqGo").onclick=async()=>{
  const b=$("bqGo");b.disabled=true;await ready();
  let r=null;try{r=await api().base_set(bqLegacy);}catch(_){}
  b.disabled=false;
  if(!r||!r.ok){toast((r&&r.msg)||"no se pudo usar esa carpeta.");return;}
  baseInfo.need_base=false;baseInfo.base=r.base;$("folder").textContent=r.base;refreshHave();
  /* si cambian las carpetas la ventana se recarga (D1 de la 1.9): se espera un momento antes de ofrecer el recorrido */
  bqWait=true;b.disabled=true;flow();
  setTimeout(()=>{bqWait=false;b.disabled=false;flow();},900);
};
/* links de apoyar y de dónde sale lo que escuchás: la página dice cuál, Python sabe la dirección */
document.querySelectorAll("[data-go]").forEach(b=>b.onclick=async()=>{await ready();api().open_support(b.dataset.go);});
/* quien recién instala ve de dónde sale lo que escucha; las novedades son para quien actualiza */
$("iaGo").onclick=async()=>{await ready();await api().seen_ia_note();await api().seen_news();iaSeen=true;newsDue=false;tourOffer=true;flow();};
/* novedades: una vez por versión, después de la licencia */
function showNews(){flow();}
$("newsGo").onclick=async()=>{newsDue=false;$("news").hidden=true;await ready();api().seen_news();};
$("newsTour").onclick=async()=>{tAudio();newsDue=false;$("news").hidden=true;await ready();api().seen_news();tourStart();};
/* qué es YO-Tengo: ver el recorrido u omitirlo */
$("wiGo").onclick=()=>{tourOffer=false;$("whatIs").hidden=true;tourStart();};
$("wiNo").onclick=async()=>{tourOffer=false;flow();await ready();api().tour_end();};
/* apoyar: su propia ventana (Internet Archive, Freesound y Ni_cO) */
function showSup(on){closePop();if(on){showOpts(false);$("tip").hidden=true;}showQr(null);$("sup").hidden=!on;}
/* QR de cafecito y ko-fi (dibujado acá, sin internet): se abre y se cierra con su botón */
function showQr(k){
  $("qrBox").hidden=!k;
  document.querySelectorAll("[data-qr]").forEach(b=>b.setAttribute("aria-expanded",b.dataset.qr===k));
  if(!k)return;
  const q=QR[k],m=4,w=q.n+m*2;
  $("qrPic").innerHTML=`<svg viewBox="${-m} ${-m} ${w} ${w}" shape-rendering="crispEdges"><path fill="#000" d="${q.d}"/></svg>`;
  $("qrPic").setAttribute("aria-label",k==="kofi"?"QR de ko-fi":"QR de cafecito");$("qrGo").dataset.go=k;
  $("qrBox").closest(".scard").scrollIntoView({block:"end"});
}
document.querySelectorAll("[data-qr]").forEach(b=>b.onclick=()=>showQr(b.getAttribute("aria-expanded")==="true"?null:b.dataset.qr));
/* después de 10 descargas, un solo aviso en la vida (Python lleva la cuenta y lo da por visto al mostrarlo) */
function tipSoon(){clearTimeout(tipSoon._t);tipSoon._t=setTimeout(async()=>{
  if(busy||overlay()||!$("optPanel").hidden||!$("pop").hidden)return;
  let n=0;try{n=await api().tip_take();}catch(_){}
  if(n){$("tipN").textContent=`ya bajaste ${n} archivos con YO-Tengo.`;$("tip").hidden=false;}
},3000);}
$("tipGo").onclick=()=>{showSup(true);};
$("tipNo").onclick=()=>{$("tip").hidden=true;};
$("supBtn").onclick=()=>showSup(true);
$("supBk").onclick=()=>showSup(false);
const overlay=()=>touring||!$("terms").hidden||!$("iaNote").hidden||!$("news").hidden||!$("whatIs").hidden||!$("baseQ").hidden||!$("addQ").hidden||!$("sup").hidden;

/* ---------------------------------------------------------------- recorrido (2.1)
   Sobre la ventana real: se oscurece todo menos lo que se muestra. Un cursor toca y un globito dice la palabra;
   cada paso se repite hasta "siguiente", que se ilumina después de la primera vuelta. Mientras dura, los
   controles no responden. Todo es simulación: no busca, no baja, no crea archivos ni usa internet.
   Lo que se escribe en los buscadores se borra al salir; el whoosh se genera acá, con Web Audio. */
const HAND=`<svg viewBox="0 0 24 24" fill="#fff" stroke="#111" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M9 14.6V5a1.5 1.5 0 0 1 3 0v5.2a1.5 1.5 0 0 1 3 0v.8a1.5 1.5 0 0 1 3 0V15a6 6 0 0 1-6 6h-1.2a5 5 0 0 1-4-2l-2.7-3.7a1.5 1.5 0 0 1 2.4-1.8z"/><path d="M12 10.2v2.3M15 11v2" fill="none"/></svg>`;
/* pre: esos pasos arrancan en la primera pestaña; el cursor toca la suya (o el estante) y recién ahí se marca lo de adentro.
   2.2: solo van los pasos de los módulos que hay, en el orden de las pestañas (con un solo módulo, el de las pestañas no hace falta) */
let TOUR=[];
const tourSteps=()=>{
  const by=k=>TOURS.find(s=>!s.tabs&&s.tab===k),tabs=TOURS.find(s=>s.tabs);
  return[...(mods.length>1?[{...tabs,tab:firstMod(),t:mods.length>2?"tres pestañas":"dos pestañas"}]:[]),...mods.map(by),by("lib")];
};
const TOURS=[
  {t:"tres pestañas",tabs:true,tab:"free",at:()=>[$("tabFree").parentElement],run:tTabs},
  {t:"escucha, guarda, descarga y más",tab:"free",pre:"tabFree",word:"música",demo:()=>$("list"),run:tTrack},
  {t:"busca, escucha, guarda, descarga, arrastra",tab:"snd",pre:"tabSnd",word:"sonidos",demo:()=>$("slist"),at:()=>[$("sq").parentElement],run:tSnd},
  {t:"pega un link y descarga",tab:"link",pre:"tabLink",word:"link",demo:()=>$("card"),at:()=>[$("url").parentElement],run:tLink},
  {t:"todos tus archivos en un solo lugar",tab:"lib",pre:"libBtn",word:"biblioteca",demo:()=>$("llist"),at:()=>[$("lbMus").closest(".row"),$("lbQ"),$("lbViews")],run:tLib}
];
/* tPre: mientras el cursor va a la pestaña, el marco abarca solo la pestaña */
let touring=false,tStep=0,tSeq=0,tTimers=[],tResize=0,tLit=new Set(),tKeep=null,tAC=null,tPre=false;
$("tHand").innerHTML=HAND;
const tWait=ms=>new Promise(r=>tTimers.push(setTimeout(r,ms)));
/* el sonido se prepara con el clic que abre el recorrido (sin un clic, el navegador no deja sonar nada) */
function tAudio(){try{if(!tAC)tAC=new AudioContext();if(tAC.state==="suspended")tAC.resume();}catch(_){tAC=null;}}
function tWhoosh(){
  const ac=tAC;if(!ac)return;
  try{
    const t=ac.currentTime,d=.9,buf=ac.createBuffer(1,Math.round(ac.sampleRate*d),ac.sampleRate),ch=buf.getChannelData(0);
    for(let i=0;i<ch.length;i++)ch[i]=Math.random()*2-1;
    const src=ac.createBufferSource(),f=ac.createBiquadFilter(),g=ac.createGain();
    src.buffer=buf;f.type="bandpass";f.Q.value=1.4;
    f.frequency.setValueAtTime(260,t);f.frequency.exponentialRampToValueAtTime(2600,t+d*.45);f.frequency.exponentialRampToValueAtTime(480,t+d);
    g.gain.setValueAtTime(.0001,t);g.gain.exponentialRampToValueAtTime(.32,t+d*.42);g.gain.exponentialRampToValueAtTime(.0001,t+d);
    src.connect(f).connect(g).connect(ac.destination);src.start(t);src.stop(t+d);
  }catch(_){}
}
async function tourStart(){tAudio();await ready();api().tour_start();tourRun();}
function tourRun(){
  setEdit(false);closePop();showOpts(false);$("sup").hidden=true;
  document.querySelectorAll("audio").forEach(a=>{if(!a.paused)a.pause();});
  tKeep={sq:$("sq").value,url:$("url").value,lbq:$("lbQ").value};tLit=new Set();
  TOUR=tourSteps();touring=true;tStep=0;flow();$("tour").hidden=false;tourShow();
}
function tourStop(){
  tSeq++;tTimers.forEach(clearTimeout);tTimers=[];tPre=false;
  const h=$("tHand");h.hidden=true;h.classList.remove("tap","slow");
  $("tDemo").hidden=true;$("tDemo").replaceChildren();$("tDemo").style.visibility="";
  document.querySelectorAll(".tghost,.tglobo,.tmenu,.ted,.tdl").forEach(g=>g.remove());
  if(tKeep){$("sq").value=tKeep.sq;$("url").value=tKeep.url;$("lbQ").value=tKeep.lbq;}
  if(window.paintLbKind)paintLbKind();$("llist").style.visibility="";
}
function tourShow(){
  tourStop();
  const s=TOUR[tStep],seq=tSeq;
  tGoTab(s.tab);
  $("tTxt").textContent=s.t;
  $("tDots").replaceChildren(...TOUR.map((_,i)=>el("i",i===tStep?"on":null)));
  $("tPrev").disabled=tStep===0;
  if(tStep===TOUR.length-1)$("tNext").textContent="listo";
  else{const i=el("span","ii");i.innerHTML=IC.chev;$("tNext").replaceChildren(document.createTextNode("siguiente"),i);}
  $("tNext").classList.toggle("lit",tLit.has(tStep));
  $("tDemo").hidden=!s.demo;
  requestAnimationFrame(()=>{if(seq!==tSeq)return;tourPlace();s.run(seq);});
}
/* rectángulo de un elemento, en coordenadas de la capa del recorrido */
function tRect(e){const T=$("tour").getBoundingClientRect(),r=e.getBoundingClientRect();return{l:r.left-T.left,t:r.top-T.top,r:r.right-T.left,b:r.bottom-T.top,w:r.width,h:r.height};}
function tGoTab(t){if(t==="lib"){if(tab!=="lib")libOpen("music");}else if(tab!==t)showTab(t);}
/* el ejemplo va arriba de la lista real (o de la tarjeta de link); el marco abarca lo que se muestra.
   Mientras el cursor va a la pestaña (tPre), el marco abarca solo la pestaña y el ejemplo no se mueve */
function tourPlace(){
  const T=$("tour").getBoundingClientRect(),s=TOUR[tStep];
  if(s.demo&&!tPre){const L=tRect(s.demo()),d=$("tDemo");
    d.style.left=(L.l+2)+"px";d.style.width=Math.max(200,L.w-4)+"px";d.style.top=(L.t+(s.tab==="link"?0:4))+"px";
    d.style.minHeight="";}
  const rs=(tPre?[$(s.pre)]:[...(s.at?s.at():[]),...(s.demo?[$("tDemo")]:[])]).filter(Boolean).map(tRect).filter(r=>r.w);
  if(!rs.length)return;
  const pad=5,u={l:Math.min(...rs.map(r=>r.l))-pad,t:Math.min(...rs.map(r=>r.t))-pad,r:Math.max(...rs.map(r=>r.r))+pad,b:Math.max(...rs.map(r=>r.b))+pad};
  const sp=$("tSpot");sp.style.left=u.l+"px";sp.style.top=u.t+"px";sp.style.width=(u.r-u.l)+"px";sp.style.height=(u.b-u.t)+"px";
  /* el cartelito va pegado debajo de lo marcado; si no entra, pegado arriba; si tampoco, abajo de todo */
  const bx=$("tBox"),bh=bx.offsetHeight,H=T.height;
  let top=u.b+8;if(top+bh>H-8){top=u.t-8-bh;if(top<8)top=H-bh-8;}
  bx.style.top=Math.max(8,top)+"px";
}
function tourGo(d){
  const n=tStep+d;if(n<0)return;
  tAudio();
  if(n>=TOUR.length){tourEnd(true);return;}
  tStep=n;tourShow();
}
async function tourEnd(done){
  tourStop();tKeep=null;touring=false;$("tour").hidden=true;showTab(firstMod());flow();
  if(tAC){try{tAC.close();}catch(_){}tAC=null;}
  toast(done?"listo. el recorrido queda en opciones.":"el recorrido queda en opciones, cuando quieras.");
  await ready();api().tour_end();
}
$("tNext").onclick=()=>tourGo(1);
$("tPrev").onclick=()=>tourGo(-1);
$("tSkip").onclick=()=>tourEnd(false);
$("tourAgain").onclick=()=>{showOpts(false);tourStart();};
/* teclado: mientras dura el recorrido, solo lo maneja a él (Esc salta, flechas y Enter avanzan o vuelven) */
addEventListener("keydown",e=>{
  if(!touring)return;
  e.preventDefault();e.stopImmediatePropagation();
  if(e.repeat)return;
  if(e.key==="Escape")tourEnd(false);
  else if(e.key==="ArrowRight"||e.key==="Enter")tourGo(1);
  else if(e.key==="ArrowLeft")tourGo(-1);
},true);
addEventListener("resize",()=>{if(!touring)return;clearTimeout(tResize);tResize=setTimeout(()=>{if(touring)tourShow();},150);});
/* la fila de ejemplo, igual a las de verdad */
function tDemoRow(have,title,sub){
  const row=el("div","it"),fill=el("span","fill"),pl=icon(el("button","pl"),"play"),tx=el("div","tx"),b=el("div","b",sub);
  tx.append(el("div","a",title),b);
  const fav=icon(el("button","ic2"),"add"),get=icon(el("button","get"+(have?" ok":"")),have?"have":"down"),more=icon(el("button","ic2"),"more");
  const g=el("span","dg");g.innerHTML=GRIP;
  row.append(fill,...(have?[g]:[]),pl,tx,fav,get,more);
  [pl,fav,get,more].forEach(x=>x.tabIndex=-1);
  return{row,fill,pl,b,fav,get,more,g};
}
/* el cursor: la punta del dedo va al centro de lo que toca; al tocar, un globito con la palabra */
function tHandTo(e,slow){const h=$("tHand"),r=tRect(e);h.classList.toggle("slow",!!slow);h.style.left=(r.l+r.w/2-10.5)+"px";h.style.top=(r.t+r.h/2-3.5)+"px";h.hidden=false;}
async function tTap(){const h=$("tHand");h.classList.add("tap");await tWait(170);h.classList.remove("tap");}
function tHandHome(){const h=$("tHand"),T=$("tour").getBoundingClientRect();h.classList.remove("slow");h.style.left=(T.width-56)+"px";h.style.top=(T.height*.62)+"px";h.hidden=false;}
function tGlobo(word,e){
  const r=tRect(e),g=el("div","tglobo",word),dn=r.t<40;
  g.classList.toggle("dn",dn);g.style.left=Math.max(40,Math.min(r.l+r.w/2,$("tour").clientWidth-40))+"px";g.style.top=(dn?r.b+8:r.t-8)+"px";
  $("tour").insertBefore(g,$("tHand"));
  tTimers.push(setTimeout(()=>g.classList.add("out"),1150));tTimers.push(setTimeout(()=>g.remove(),1450));
}
async function tTouch(e,word,ok){tHandTo(e);await tWait(650);if(!ok())return false;await tTap();if(word)tGlobo(word,e);return ok();}
function tLoopDone(seq){if(seq!==tSeq)return;tLit.add(tStep);$("tNext").classList.add("lit");}
async function tFill(d,ok,txt,end){
  for(let p=0;p<=100;p+=5){if(!ok())return false;d.fill.style.width=p+"%";d.b.textContent=`${txt}… ${p}%`;await tWait(45);}
  icon(d.get,"have");d.get.classList.add("ok");d.b.textContent=end;return ok();
}
function tReset(d,sub){icon(d.pl,"play");d.row.classList.remove("now");icon(d.fav,"add");d.fav.classList.remove("on");icon(d.get,"down");d.get.classList.remove("ok");d.fill.style.width="0";d.b.textContent=sub;}
/* paso 1: las pestañas que hay */
async function tTabs(seq){
  const ok=()=>seq===tSeq;
  while(ok()){
    tHandHome();await tWait(400);if(!ok())return;
    for(const [id,w,tb] of [["tabFree","música","free"],["tabSnd","sonidos","snd"],["tabLink","link","link"]].filter(x=>hasMod(x[2])).sort((a,b)=>mods.indexOf(a[2])-mods.indexOf(b[2]))){
      if(!await tTouch($(id),w,ok))return;
      showTab(tb);await tWait(950);if(!ok())return;
    }
    tLoopDone(seq);await tWait(900);
  }
}
/* paso 2: un tema. escuchar, guardar (favoritos), descargar y ⋯ con sus opciones */
async function tTrack(seq){
  const ok=()=>seq===tSeq,sub="artista de ejemplo · 3:12",d=tDemoRow(false,"tema de ejemplo",sub);
  $("tDemo").replaceChildren(d.row);tourPlace();
  while(ok()){
    tReset(d,sub);
    if(firstMod()!=="free"){if(!await tPreTab(ok))return;$("tDemo").style.visibility="";}
    else{tHandHome();await tWait(450);if(!ok())return;}
    if(!await tTouch(d.pl,"escuchar",ok))return;
    icon(d.pl,"pause");d.row.classList.add("now");await tWait(1200);if(!ok())return;
    icon(d.pl,"play");d.row.classList.remove("now");
    if(!await tTouch(d.fav,"guardar",ok))return;
    icon(d.fav,"added");d.fav.classList.add("on");await tWait(700);if(!ok())return;
    if(!await tTouch(d.get,"descargar",ok))return;
    if(!await tFill(d,ok,"bajando","listo, en tu carpeta"))return;
    await tWait(700);if(!ok())return;
    if(!await tTouch(d.more,"más opciones",ok))return;
    const m=tMenu(d.more,[["queue","agregar a la cola"],["copy","copiar créditos"],["ext","ver en internet archive"]]);
    await tWait(2000);if(!ok())return;m.remove();
    tLoopDone(seq);await tWait(700);
  }
}
/* el menú de ⋯, igual al de verdad (solo dibujo) */
function tMenu(anchor,items){
  const m=el("div","pop tmenu");
  items.forEach(([ic,label,sub])=>{const b=el("div","mi");b.innerHTML=IC[ic];
    if(sub){b.classList.add("two");const t=el("span");t.append(el("b",null,label),el("small",null,sub));b.append(t);}else b.append(el("span",null,label));m.append(b);});
  $("tour").insertBefore(m,$("tHand"));
  const r=tRect(anchor),H=$("tour").clientHeight,W=$("tour").clientWidth,mh=m.offsetHeight,mw=m.offsetWidth;
  /* abre hacia abajo, salvo que no entre o que tape el cartelito (con "siguiente"); entonces, hacia arriba */
  const B=tRect($("tBox")),dn=r.b+4,hitsBox=dn<B.b&&dn+mh>B.t;
  m.style.left=Math.max(8,Math.min(r.r-mw,W-mw-8))+"px";m.style.top=Math.max(8,(dn+mh>H-8||hitsBox)?r.t-4-mh:dn)+"px";
  return m;
}
/* pasos con pre: arranca en la primera pestaña, el cursor toca la que va y recién ahí se marca lo de adentro.
   Si la que va es la primera, no hay nada que tocar */
async function tPreTab(ok){
  const s=TOUR[tStep];
  tPre=s.tab!==firstMod();$("tDemo").style.visibility="hidden";showTab(firstMod());tourPlace();
  tHandHome();await tWait(400);if(!ok())return false;
  if(tPre&&!await tTouch($(s.pre),s.word,ok))return false;
  tGoTab(s.tab);tPre=false;tourPlace();await tWait(500);return ok();
}
/* agarra el archivo de los puntitos y lo lleva afuera, a "tu editor" (entra desde el borde derecho, como una ventana
   de al lado, debajo del cartelito y de lo marcado: lo que esté más abajo) */
async function tDrag(d,name,ok){
  const h=$("tHand");
  tHandTo(d.g);await tWait(650);if(!ok())return false;
  h.classList.add("tap");tGlobo("arrastrar",d.g);
  const gr=tRect(d.g),gh=el("div","tghost",name);
  gh.style.left=(gr.l+6)+"px";gh.style.top=(gr.t+4)+"px";$("tour").insertBefore(gh,h);
  const ed=el("div","ted"),lane=el("div","tlane"),vid=el("div","tlane v");
  ed.append(el("small",null,"tu editor"),vid,lane);vid.append(el("i"));
  /* el cartelito y el marco pueden estar moviéndose: se usa su lugar final */
  const bx=$("tBox"),sp=$("tSpot"),bb=Math.max(parseFloat(bx.style.top)+bx.offsetHeight,parseFloat(sp.style.top)+parseFloat(sp.style.height));
  ed.style.top=Math.min(bb+12,$("tour").clientHeight-110)+"px";
  $("tour").insertBefore(ed,gh);
  await tWait(60);if(!ok())return false;ed.classList.add("show");await tWait(500);if(!ok())return false;
  const ln=tRect(lane),tx=ln.l+ln.w*.12,ty=ln.t+2;
  gh.style.left=tx+"px";gh.style.top=ty+"px";
  h.classList.add("slow");h.style.left=(tx-4)+"px";h.style.top=(ty+4)+"px";
  await tWait(950);if(!ok())return false;
  h.classList.remove("tap");gh.remove();lane.append(el("div","tclip",name));tGlobo("soltar",lane);
  await tWait(1700);if(!ok())return false;
  ed.classList.remove("show");await tWait(450);if(!ok())return false;ed.remove();
  return true;
}
/* paso 3: sonidos. toca la pestaña, busca "whoosh", lo escucha (suena de verdad, generado acá), lo guarda, lo baja
   y lo arrastra a "tu editor" */
async function tSnd(seq){
  const ok=()=>seq===tSeq,sub="sonido de ejemplo · 0:01",d=tDemoRow(false,"whoosh de ejemplo",sub),sq=$("sq");
  $("tDemo").replaceChildren(d.row);tourPlace();
  while(ok()){
    tReset(d,sub);sq.value="";d.g.remove();d.g.classList.remove("show");$("tHand").classList.remove("tap");
    if(!await tPreTab(ok))return;
    if(!await tTouch(sq,null,ok))return;
    for(const ch of "whoosh"){sq.value+=ch;await tWait(95);if(!ok())return;}
    if(!await tTouch($("sqGo"),"buscar",ok))return;
    await tWait(350);if(!ok())return;$("tDemo").style.visibility="";await tWait(450);if(!ok())return;
    if(!await tTouch(d.pl,"escuchar",ok))return;
    icon(d.pl,"pause");d.row.classList.add("now");tWhoosh();await tWait(1000);if(!ok())return;
    icon(d.pl,"play");d.row.classList.remove("now");
    if(!await tTouch(d.fav,"guardar",ok))return;
    icon(d.fav,"added");d.fav.classList.add("on");await tWait(600);if(!ok())return;
    if(!await tTouch(d.get,"descargar",ok))return;
    if(!await tFill(d,ok,"bajando","listo, en tu carpeta de sonidos"))return;
    /* ya bajado: aparecen los puntitos para arrastrarlo */
    d.row.insertBefore(d.g,d.pl);await tWait(30);if(!ok())return;d.g.classList.add("show");await tWait(500);if(!ok())return;
    if(!await tDrag(d,"whoosh de ejemplo.wav",ok))return;
    tLoopDone(seq);await tWait(500);
  }
}
/* paso 4: link. toca la pestaña, pega un link de ejemplo y lo baja */
async function tLink(seq){
  const ok=()=>seq===tSeq,url=$("url"),sub="video de ejemplo · 2:40";
  const c=el("div","it tcard"),fill=el("span","fill"),tx=el("div","tx"),b=el("div","b",sub),get=el("span","get");
  tx.append(el("div","a","mi video"),b);c.append(fill,tx);
  $("tDemo").replaceChildren(c);
  const R=tRect($("dl")),dl=el("div","tdl","descargar");
  Object.assign(dl.style,{left:R.l+"px",top:R.t+"px",width:R.w+"px",height:R.h+"px"});$("tour").insertBefore(dl,$("tHand"));
  tourPlace();
  const d={fill,b,get};
  while(ok()){
    url.value="";c.style.visibility="hidden";fill.style.width="0";b.textContent=sub;dl.classList.remove("on");
    dl.style.visibility="hidden";
    if(!await tPreTab(ok))return;
    $("tDemo").style.visibility="";dl.style.visibility="";
    if(!await tTouch(url,"pegar",ok))return;
    url.value="https://ejemplo.com/mi-video";await tWait(500);if(!ok())return;
    if(!await tTouch($("buscar"),"buscar",ok))return;
    await tWait(350);if(!ok())return;c.style.visibility="";dl.classList.add("on");await tWait(500);if(!ok())return;
    if(!await tTouch(dl,"descargar",ok))return;
    if(!await tFill(d,ok,"bajando","listo, en tu carpeta link"))return;
    tLoopDone(seq);await tWait(1600);
  }
}
/* paso 5: biblioteca, al final. toca el estante; toda la biblioteca queda marcada y la usa con archivos de ejemplo:
   pasa a sonidos, busca escribiendo y toca "sumar" (el cartelito cambia y se ve el menú). Va despacio. */
async function tLib(seq){
  const ok=()=>seq===tSeq,txt=TOUR[tStep].t;
  const mus=[["tema de ejemplo","artista de ejemplo · 3:12"],["otro tema","otra artista · 2:47"]].map(([a,x])=>tDemoRow(true,a,x));
  const snd=[["whoosh de ejemplo","sonido · 0:01"],["lluvia de ejemplo","sonido · 0:12"]].map(([a,x])=>tDemoRow(true,a,x));
  [...mus,...snd].forEach(d=>d.g.classList.add("show"));
  const kind=k=>{$("lbMus").setAttribute("aria-pressed",k==="music");$("lbSnd").setAttribute("aria-pressed",k==="snd");};
  const show=rs=>{$("tDemo").replaceChildren(...rs.map(d=>d.row));tourPlace();};
  show(mus);$("llist").style.visibility="hidden";    // la lista real no asoma debajo del ejemplo
  while(ok()){
    $("tTxt").textContent=txt;kind("music");$("lbQ").value="";show(mus);
    if(!await tPreTab(ok))return;
    $("tDemo").style.visibility="";await tWait(1100);if(!ok())return;
    if(!await tTouch($("lbSnd"),"sonidos",ok))return;
    kind("snd");show(snd);await tWait(1500);if(!ok())return;
    if(!await tTouch($("lbQ"),"buscar",ok))return;
    for(const ch of "whoosh"){$("lbQ").value+=ch;await tWait(110);if(!ok())return;}
    await tWait(300);if(!ok())return;show(snd.slice(0,1));await tWait(1600);if(!ok())return;
    if(!await tTouch($("lbAdd"),null,ok))return;
    $("tTxt").textContent="suma archivos o vincula las carpetas que quieras";tourPlace();
    const m=tMenu($("lbAdd"),[["plus","sumar archivos","se copian a tu carpeta y se ordenan"],["folder","vincular una carpeta","queda donde está, solo se lee"]]);
    await tWait(3200);if(!ok())return;m.remove();
    tLoopDone(seq);await tWait(900);
  }
}

/* ---------------------------------------------------------------- opciones */
let opts={theme:"dark",bub_top:false,bub_return:false,pin:true};
function paintOpts(){
  document.body.classList.toggle("light",opts.theme==="light");
  $("thDark").setAttribute("aria-pressed",opts.theme!=="light");$("thLight").setAttribute("aria-pressed",opts.theme==="light");
  const p=$("pin");p.setAttribute("aria-pressed",!!opts.pin);p.classList.toggle("on",!!opts.pin);
  p.title=opts.pin?"fijada encima de tus ventanas, también la burbuja (tocá para soltarla)":"fijar encima de tus ventanas (también la burbuja)";
}
async function setOpt(k,v){opts[k]=v;paintOpts();optSums();await ready();api().set_option(k,v);}
$("thDark").onclick=()=>setOpt("theme","dark");
$("thLight").onclick=()=>setOpt("theme","light");
$("pin").onclick=()=>{setOpt("pin",!opts.pin);toast(opts.pin?"la ventana y la burbuja quedan encima de las demás":"la ventana y la burbuja ya no quedan encima");};
/* opciones (2.1): desplegable desde el engranaje, con la app oscurecida atrás. Cada título es un acordeón:
   abrir uno cierra el otro; el título muestra un resumen para no tener que abrirlo. */
function showOpts(on){closePop();if(on){$("sup").hidden=true;optSums();ready().then(()=>api().lib_linked()).then(paintLinked).catch(()=>{});}$("optPanel").hidden=$("optBg").hidden=!on;$("opt").setAttribute("aria-pressed",on);}
$("opt").onclick=()=>showOpts($("optPanel").hidden);
$("optBg").onclick=()=>showOpts(false);
function accOpen(k){document.querySelectorAll("#optPanel .acc").forEach(a=>{const on=a.dataset.k===k&&!a.classList.contains("open");
  a.classList.toggle("open",on);a.querySelector(".acch").setAttribute("aria-expanded",on);});}
document.querySelectorAll("#optPanel .acch").forEach(h=>h.onclick=()=>accOpen(h.parentElement.dataset.k));
function optSums(){
  if(!$("sumFolder"))return;
  const nl=linked.length;$("sumFolder").textContent=(($("folder").textContent||"").split(/[\\/]/).filter(Boolean).pop()||"")+(nl?` · ${nl} vinculada${nl>1?"s":""}`:"");
  $("sumFs").textContent=typeof sFs!=="undefined"&&sFs?"conectada":"sin conectar";
  $("sumUpd").textContent=upd.phase==="ready"?`${upd.v} lista`:upd.v?`${upd.v} disponible`:upd.cur;
}
/* carpetas vinculadas: se leen donde están; vincular o quitar recarga la página (la ventana gana o pierde acceso) */
let linked=[];
function paintLinked(list){
  linked=list||[];
  $("linkList").replaceChildren(...linked.map(x=>{
    const r=el("div","opt"),t=el("span"),name=x.path.split(/[\\/]/).filter(Boolean).pop()||x.path;r.title=x.path;
    t.append(el("b",null,name),el("small",null,`${x.kind==="snd"?"sonidos":"música"} · ${x.ok?`${x.n} archivo${x.n===1?"":"s"}`:"no se encuentra"}`));
    const q=el("button","lnk","quitar");q.title="deja de verse en la biblioteca; no se borra nada";
    q.onclick=async()=>{await ready();try{sessionStorage.ytToast="carpeta quitada de la biblioteca (no se borró nada)";}catch(_){}
      let res=null;try{res=await api().lib_unlink(x.i);}catch(_){}
      if(res&&res.ok){paintLinked(res.linked);optSums();}};
    r.append(t,q);return r;}));
  optSums();
}
async function linkFolder(kind){
  await ready();try{sessionStorage.ytToast="carpeta vinculada: ya aparece en tu biblioteca";}catch(_){}
  let r=null;try{r=await api().lib_link_pick(kind);}catch(_){}
  if(!r||!r.ok){try{delete sessionStorage.ytToast;}catch(_){}if(r)toast(r.msg||"no se pudo vincular.");return;}
  paintLinked(r.linked);toast("carpeta vinculada: ya aparece en tu biblioteca");
}
$("linkAdd").onclick=()=>menu($("linkAdd"),[[null,"de música",()=>linkFolder("music")],[null,"de sonidos",()=>linkFolder("snd")]]);
$("lic").onclick=async()=>{await ready();api().open_license();};
$("openFolder").onclick=async()=>{await ready();api().open_folder();};
$("statOpen").onclick=async()=>{await ready();api().open_folder("music");};

/* ---------------------------------------------------------------- módulos (2.2)
   "+" (al final de las pestañas) lista los que faltan; el lápiz edita: arrastrar para ordenar, × para sacar.
   mods está en el orden de las pestañas. Lo que depende de un módulo lleva data-mod en el html.
   Música y sonidos aparecen al instante; link baja sus programas. */
const LINK_MB="unos 93 MB";
function setMods(r){
  if(r.mod)mod=r.mod;
  const m=(r.mods||[]).filter(k=>MOD[k]);if(m.length)mods=m;
  paintMods();paintUpd();
}
function paintMods(){
  for(const k in MOD)$(MOD[k].b).hidden=!hasMod(k);
  const seen=[...document.querySelectorAll(".tabs [role=tab]:not([hidden])")].map(b=>b.dataset.m);
  if(seen.join()!==mods.join())mods.forEach(k=>$("modAdd").before($(MOD[k].b)));   // solo si cambió (moverlas quita el foco)
  if(mods.length<2)editing=false;
  $("modAdd").hidden=editing||mods.length>=Object.keys(MOD).length;$("modEdit").hidden=mods.length<2;
  document.querySelectorAll("[data-mod]").forEach(e=>{e.hidden=!e.dataset.mod.split(" ").some(hasMod);});
  const f=hasMod("free"),s=hasMod("snd"),l=hasMod("link"),n=tourSteps().length;
  $("wiA").textContent=f&&s?"música y sonidos libres":f?"música libre":s?"sonidos libres":"tu propio material";
  $("wiB").textContent=f||s?(l?"para tus videos, tu material, en tu compu":"para tus videos, en tu compu"):"ordenado, en tu compu";
  $("iaT").textContent=f||s?"de dónde sale lo que escuchás":"quién hace YO-Tengo";
  $("iaLive").textContent=s?"los tres viven de apoyos":f?"los dos viven de apoyos":"vive de tu apoyo";
  $("tourN").textContent=n>3?`${n} pasos, un minuto`:`${n} pasos, medio minuto`;
  paintEdit();
}
const modGet=()=>["get","wait","install"].includes(mod.phase);
const modDoing=()=>mod.phase==="get"?`bajando… ${mod.p||0}%`:mod.phase==="wait"?"espera a que termine tu descarga":"instalando…";
/* editar las pestañas */
let editing=false,held=null;
const TABS=$("modEdit").parentElement;
for(const k in MOD){const b=$(MOD[k].b),x=el("span","rm");x.innerHTML=IC.x;x.title=`sacar ${MOD[k].n}`;b.dataset.m=k;b.append(x);}
function paintEdit(){
  TABS.classList.toggle("edit",editing);
  const e=$("modEdit");icon(e,editing?"check":"pen");e.setAttribute("aria-pressed",editing);
  e.dataset.tip=editing?"listo":"editar";e.setAttribute("aria-label",editing?"terminar de editar":"editar las pestañas");
  for(const k in MOD){const n=k==="free"?"música":MOD[k].n;
    $(MOD[k].b).setAttribute("aria-label",editing?`${n}: flechas para mover, suprimir para sacar`:n);}
}
function setEdit(on){if(editing===on)return;tabDrop(false);editing=on&&mods.length>1;closePop();paintMods();}
$("modEdit").onclick=()=>setEdit(!editing);
function modAsk(k){
  if(mods.length<2)return;
  if(k!=="link"){modDel(k);return;}
  menu($(MOD[k].b),[[null,"sacar link",()=>modDel(k),{sub:"borra también sus programas (134 MB). si lo querés de nuevo, se vuelven a bajar"}]]);
}
async function modOrder(o){mods=o;paintMods();await ready();let r=null;try{r=await api().mod_order(o);}catch(_){}if(r&&r.ok)setMods(r);}
/* mientras se edita, tocar una pestaña no la abre: solo cuenta la × */
TABS.addEventListener("click",e=>{
  const b=e.target.closest("[role=tab]");if(!editing||!b)return;
  e.preventDefault();e.stopPropagation();
  if(e.target.closest(".rm"))modAsk(b.dataset.m);
},true);
TABS.addEventListener("pointerdown",e=>{
  const b=e.target.closest("[role=tab]");if(!editing||!b||b.disabled||e.button!==0||e.target.closest(".rm"))return;
  const v=mods.map(k=>$(MOD[k].b)),i=v.indexOf(b);
  held={b,v,i,to:i,x:e.clientX,step:v[1].getBoundingClientRect().left-v[0].getBoundingClientRect().left};
  try{b.setPointerCapture(e.pointerId);}catch(_){}
  b.classList.add("held");TABS.classList.add("drag");
});
TABS.addEventListener("pointermove",e=>{
  if(!held)return;
  const h=held,n=h.v.length,dx=Math.max(-h.i*h.step,Math.min((n-1-h.i)*h.step,e.clientX-h.x));
  h.to=Math.max(0,Math.min(n-1,h.i+Math.round(dx/h.step)));
  h.b.style.transform=`translateX(${dx}px)`;
  /* las demás se corren para hacerle lugar */
  h.v.forEach((t,j)=>{if(t!==h.b)t.style.transform=j>h.i&&j<=h.to?`translateX(${-h.step}px)`:j<h.i&&j>=h.to?`translateX(${h.step}px)`:"";});
});
function tabDrop(ok){
  const h=held;if(!h)return;held=null;
  TABS.classList.remove("drag");h.b.classList.remove("held");h.v.forEach(t=>{t.style.transform="";});
  if(ok&&h.to!==h.i)modMove(h.i,h.to);
}
function modMove(i,to){const o=[...mods];o.splice(to,0,...o.splice(i,1));modOrder(o);}
TABS.addEventListener("pointerup",()=>tabDrop(true));
TABS.addEventListener("pointercancel",()=>tabDrop(false));
document.addEventListener("pointerdown",e=>{if(editing&&!e.target.closest(".tabs")&&!e.target.closest("#pop"))setEdit(false);},true);
/* con el teclado: flechas mueven la pestaña, Suprimir la saca, Esc termina (Esc cierra antes un menú abierto) */
document.addEventListener("keydown",e=>{
  if(!editing||touring)return;
  if(e.key==="Escape"){if(!$("pop").hidden)return;e.preventDefault();e.stopImmediatePropagation();setEdit(false);return;}
  const b=e.target.closest&&e.target.closest("[role=tab]");if(!b||held)return;
  const i=mods.indexOf(b.dataset.m),d=e.key==="ArrowLeft"?-1:e.key==="ArrowRight"?1:0;
  if(d&&mods[i+d]){e.preventDefault();modMove(i,i+d);b.focus();}
  if(e.key==="Delete"){e.preventDefault();modAsk(b.dataset.m);}
},true);
$("modAdd").onclick=()=>menu($("modAdd"),Object.keys(MOD).filter(k=>!hasMod(k)).map(k=>
  [MOD[k].ic,MOD[k].n,()=>modPut(k),k==="link"?{off:modGet(),sub:modGet()?modDoing():`${MOD[k].d}. baja ${LINK_MB} y la app se vuelve a abrir sola`}:{sub:MOD[k].d}]));
async function modCall(fn,k){await ready();let r=null;try{r=await api()[fn](k);}catch(_){}
  if(!r||!r.ok)toast((r&&r.msg)||"no se pudo hacer el cambio.");
  if(r)setMods(r);return !!r&&r.ok;}
async function modPut(k){
  if(!await modCall("mod_add",k)||!hasMod(k))return;      // link: sigue en la franja de arriba
  showOpts(false);if(k==="free"&&!home)renderHome();
  showTab(k);toast(`listo: ya tenés ${MOD[k].n}`);
}
async function modDel(k){
  if(!await modCall("mod_remove",k)||hasMod(k))return;
  /* lo que sonaba o estaba cargado de ese módulo se corta; lo de la biblioteca sigue */
  if(k==="free"&&now&&!cur().lib)player.pause();
  if(k==="snd"&&window.sndStop)sndStop();
  if(k==="link"){$("url").value="";onUrlInput();}
  if(tab===k)showTab(firstMod());
  toast(k==="link"?"sacaste link. tus archivos siguen en tu biblioteca.":`sacaste ${MOD[k].n}. con el + vuelve al instante.`);
}
window.app.mod=s=>{mod=s;paintUpd();};

/* ---------------------------------------------------------------- menús (⋯, biblioteca, descarga) */
let popFor=null;
function closePop(){const p=$("pop");if(p.hidden)return;p.hidden=true;p.replaceChildren();
  if(popFor)popFor.setAttribute("aria-expanded","false");popFor=null;}
/* abre el menú pegado al botón: debajo y alineado a la derecha; si no entra, arriba */
function openPop(anchor,content){
  if(popFor===anchor){closePop();return false;}
  closePop();
  const p=$("pop");p.replaceChildren(...content);p.hidden=false;p.style.left=p.style.top="0px";
  const w=$("win").getBoundingClientRect(),a=anchor.getBoundingClientRect(),r=p.getBoundingClientRect();
  let x=a.right-w.left-r.width,y=a.bottom-w.top+4;
  if(y+r.height>w.height-6)y=a.top-w.top-r.height-4;
  p.style.left=Math.max(6,Math.min(x,w.width-r.width-6))+"px";p.style.top=Math.max(6,y)+"px";
  popFor=anchor;anchor.setAttribute("aria-expanded","true");
  return true;
}
/* items: [ícono, texto, acción, {off, hint, dl, red}] o "-" para una línea */
function menu(anchor,items){
  const out=items.map(it=>{
    if(it==="-")return el("hr");
    const [ic,label,fn,o={}]=it,b=el("button","mi"+(o.red?" red":""));
    if(ic)b.innerHTML=IC[ic];
    if(o.sub){b.classList.add("two");const t=el("span");t.append(el("b",null,label),el("small",null,o.sub));b.append(t);}
    else{b.append(el("span",null,label));if(o.hint)b.append(el("small",null,o.hint));}
    b.disabled=!!o.off||(!!o.dl&&busy);if(o.title)b.title=o.title;
    b.onclick=e=>{e.stopPropagation();closePop();fn();};
    return b;});
  openPop(anchor,out);
}
document.addEventListener("pointerdown",e=>{if(!$("pop").hidden&&!e.target.closest("#pop")&&!(popFor&&popFor.contains(e.target)))closePop();},true);
$("list").addEventListener("scroll",closePop,{passive:true});
addEventListener("resize",closePop);
/* Esc: primero cierra menús y opciones; si no hay nada abierto, achica a burbuja */
/* barra espaciadora: pausa y play, como en YouTube o Spotify (salvo escribiendo en un campo) */
const typing=e=>{const t=e.target;return t&&(t.tagName==="INPUT"||t.tagName==="TEXTAREA"||t.isContentEditable);};
document.addEventListener("keydown",e=>{
  if(e.code!=="Space"&&e.key!==" ")return;
  if(typing(e)||e.ctrlKey||e.altKey||e.metaKey)return;
  e.preventDefault();                       // que no "toque" el botón que quedó marcado
  if(e.repeat||overlay())return;
  if(tab==="link"){if(track&&cardState!=="loading"&&cardState!=="empty")$("cPlay").click();}
  else if(tab==="snd"||(tab==="lib"&&lbKind==="snd"))sndToggle();
  else toggle();
},true);
document.addEventListener("keyup",e=>{if((e.code==="Space"||e.key===" ")&&!typing(e))e.preventDefault();},true);
document.addEventListener("keydown",e=>{
  if(e.key!=="Escape")return;
  if(!$("pop").hidden){closePop();return;}
  if(!$("optPanel").hidden){showOpts(false);return;}
  if(!$("sup").hidden){showSup(false);return;}
  if(!$("tip").hidden){$("tip").hidden=true;return;}
  if(overlay())return;
  toBubble();
});

/* menú de descarga: formato (mp3 · wav · original) y normalizar volumen.
   o: {lossless: true | false | "algunos", link, ext, have}; go(fmt, norm) */
function dlMenu(anchor,o,go){
  const box=el("div","dlm"),key=o.link?"lfmt":"fmt";
  const list=o.only||(o.link?["mp3","original"]:["mp3","wav","original"]);
  let pick=null,norm=pref.norm;
  const shown=()=>pick||(!list.includes(pref[key])?list[0]:pref[key]==="wav"&&!o.lossless?"mp3":pref[key]);
  const seg=el("span","seg"),bs={};
  list.forEach(f=>{const b=el("button",null,f);bs[f]=b;
    if(f==="wav"&&!o.lossless){b.disabled=true;b.title=o.ext&&o.ext!=="mp3"&&!o.mp3?`este tema solo existe en ${o.ext}`:"este tema solo existe en mp3";}
    if(f==="mp3")b.title="funciona en todos lados (320 kbps)";
    if(f==="wav"&&o.lossless)b.title="sin pérdida, para editar";
    if(f==="original")b.title="el archivo tal cual lo subieron, sin tocar";
    b.onclick=()=>{pick=f;paint();};seg.append(b);});
  const sw=el("button","sw"),row=el("div","opt"),lab=el("span",null,"normalizar volumen");
  lab.append(el("small",null,"volumen parejo para redes (−14 LUFS)"));row.append(lab,sw);
  sw.onclick=()=>{norm=!norm;paint();};
  const go1=el("button","main","bajar");
  go1.onclick=()=>{const f=shown();closePop();if(!o.only)pref[key]=f;pref.norm=norm;go(f,norm);};
  function paint(){
    const f=shown();list.forEach(x=>bs[x].setAttribute("aria-pressed",x===f));
    const orig=f==="original";sw.disabled=orig;sw.setAttribute("aria-pressed",norm&&!orig);
    sw.title=orig?"el original se baja sin tocar":"normalizar volumen";
  }
  box.append(el("div","l","formato"),seg);
  if(o.note)box.append(rich("div","note",o.note));
  if(o.lossless==="algunos")box.append(el("div","note","wav solo en los temas sin pérdida; el resto, en mp3."));
  box.append(row);
  if(o.have){const h=el("div","note","ya está en la carpeta · "),a=el("button","lnk","abrir");a.onclick=()=>{closePop();api().open_folder(o.folder||null);};h.append(a);box.append(h);}
  box.append(go1);paint();
  go1.disabled=busy;
  openPop(anchor,[box]);
}

/* ---------------------------------------------------------------- pestañas y biblioteca */
function showTab(t){
  closePop();
  if(t!=="lib"&&!hasMod(t))t=firstMod();
  tab=t;$("tabFree").setAttribute("aria-selected",t==="free");$("tabLink").setAttribute("aria-selected",t==="link");$("tabSnd").setAttribute("aria-selected",t==="snd");
  $("libBtn").setAttribute("aria-pressed",t==="lib");
  $("paneFree").hidden=t!=="free";$("paneLink").hidden=t!=="link";$("paneSnd").hidden=t!=="snd";$("paneLib").hidden=t!=="lib";
  if(t!=="link")lp.pause();
  if(t==="link")player.pause();
  if(t!=="snd"&&t!=="lib"&&window.sndStop)sndStop();
  if(t==="snd"&&window.sndShown)sndShown();
  paintNow();
}
$("tabFree").onclick=()=>showTab("free");
$("tabLink").onclick=()=>showTab("link");
$("tabSnd").onclick=()=>showTab("snd");
/* el estante abre tu biblioteca; si ya estás ahí, vuelve a la primera pestaña */
$("libBtn").onclick=()=>{if(tab==="lib")showTab(firstMod());else libOpen();};
async function openFavs(){showTab("free");await loadFavs();if(view!=="favs")go("favs");else renderFavs();}

/* ---------------------------------------------------------------- música: vistas */
/* vistas: resultados, disco, favoritos y cola; "←" vuelve a la anterior */
let results=[],album=null,view="hint",stack=[],favData={tracks:[],albums:[]},favKind="tracks";
const favKeys=new Set(),favAlbums=new Set();
const tkey=t=>`${t.iid}/${t.key}`;
const artistOf=(t,al)=>t.artist||(al&&al.creator)||"";   // si el tema no lo dice, el del disco. no se inventa.
const WARN="{warn} subido por particulares",WARN_T="lo subió una persona, no el artista ni el sello: la licencia la declaró quien lo subió. revisalo antes de usarlo.";
function listMsg(text){$("list").replaceChildren(el("div","hint",text));}
function go(v){if(view!==v&&view!=="hint")stack.push(view);view=v;renderView();}
function renderView(){
  closePop();
  if(view==="hint"&&gGenre){gGenre="";paintGenres();}
  $("back").hidden=view==="hint";$("hdDisc").hidden=view!=="album";
  if(view==="hint")renderHome();
  if(view==="results"){$("albumName").textContent=qLabel;$("back").title="volver al inicio";$("backTools").replaceChildren();renderResults();}
  if(view==="album")renderAlbum();
  if(view==="favs")renderFavs();
  if(view==="queue")renderQueue();
}
$("backBtn").onclick=()=>{view=view==="results"?"hint":stack.pop()||(results.length?"results":"hint");renderView();};

$("q").addEventListener("input",()=>{$("qGo").disabled=!$("q").value.trim();});
$("q").addEventListener("keydown",e=>{if(e.key==="Enter"&&!$("qGo").disabled)search();});
$("qGo").onclick=()=>search();
/* género: desplegable como "tipo" en sonidos; busca por etiqueta en internet archive (y con lo escrito, si hay) */
let qLabel="",gGenre="";
function paintGenres(){
  const open=!$("gChips").hidden;fhLabel($("gSel"),`género: ${gGenre||"todos"}`,open);$("gSel").setAttribute("aria-expanded",open);
  $("gChips").replaceChildren(...["todos",...((home&&home.genres)||HOME_G)].map(g=>{
    const b=el("button",null,g);b.setAttribute("aria-pressed",(g==="todos"?"":g)===gGenre);
    b.onclick=()=>{gGenre=g==="todos"?"":g;$("gChips").hidden=true;paintGenres();
      if(gGenre||$("q").value.trim())search();else{stack=[];view="hint";renderView();}};
    return b;}));
}
$("gSel").onclick=()=>{$("gChips").hidden=!$("gChips").hidden;paintGenres();};
async function search(){
  const g=gGenre,q=$("q").value.trim();if(!q&&!g)return;
  qLabel=[g,q].filter(Boolean).join(" · ");results=[];
  stack=[];view="results";renderView();listMsg("buscando…");$("qGo").disabled=true;
  await ready();
  let r;try{r=await api().free_search(q,g);}catch(e){r={ok:false,error:"no se pudo buscar."};}
  $("qGo").disabled=!$("q").value.trim();
  if(view!=="results")return;
  if(!r.ok){listMsg(r.error);return;}
  results=r.items;
  if(!results.length){listMsg("no encontré música libre con eso. probá con otras palabras.");return;}
  renderResults();
}
/* sub línea: artista · licencia, y el aviso si lo subió un particular */
function subLine(parts,community){
  const b=el("div","b",parts.filter(Boolean).join(" · "));
  if(community){b.append(document.createTextNode(" · "));const w=rich("span","warn",WARN);b.append(w);b.title=WARN_T;}
  return b;
}
/* tapa de un disco de internet archive (miniatura); si no hay, el dibujo de siempre */
const IAID=/^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$/;
function fillCover(box,id){
  if(box.dataset.id===id)return box;
  box.dataset.id=id;box.innerHTML=DISC;
  if(!IAID.test(id||""))return box;
  const i=new Image();i.alt="";i.decoding="async";i.referrerPolicy="no-referrer";
  i.onload=()=>{if(box.dataset.id===id)box.replaceChildren(i);};
  i.src=`https://archive.org/services/img/${encodeURIComponent(id)}`;
  return box;
}
const coverEl=id=>fillCover(el("span","cv"),id);
function discRow(it,extra,list){
  const b=el("div","it click"),disc=coverEl(it.id),tx=el("div","tx");
  tx.append(el("div","a",it.title),subLine([it.creator,it.lic],it.community));
  b.title=it.title;b.append(disc,tx,...(extra||[icon(el("span","go"),"chev")]));
  b.onclick=e=>{if(!e.target.closest("button"))openAlbum(it,list);};
  return b;
}
function renderResults(){
  $("albumSub").textContent=results.length?`${results.length} ${results.length>1?"discos":"disco"}`:"";
  const l=$("list");l.replaceChildren(...results.map(it=>discRow(it,null,results)));l.scrollTop=0;
}
/* portada: géneros, lo más escuchado de la semana y lo recién subido (se pide una vez) */
let home=null;
const HOME_G=["jazz","electrónica","rock","hip hop","ambient","lo-fi","clásica","folk","cine"];
function secHead(t,s){const h=el("div","sech",t);if(s)h.append(el("small",null,s));return h;}
function discCard(it,list){
  const b=el("button","card2");b.title=[it.title,it.creator,it.lic].filter(Boolean).join(" · ");
  b.append(coverEl(it.id),el("div","a",it.title),el("div","b",it.creator||it.lic||""));
  b.onclick=()=>openAlbum(it,list);
  return b;
}
async function renderHome(){
  const l=$("list");
  if(!home){
    if(!l.querySelector(".home"))l.replaceChildren(el("div","hint","cargando…"));
    await ready();
    try{home=await api().free_home();}catch(e){home={ok:false};}
    if(view!=="hint")return;
  }
  const box=el("div","home");paintGenres();
  if(home.ok){
    if(home.week.length){const sh=el("div","shelf");home.week.forEach(it=>sh.append(discCard(it,home.week)));
      box.append(secHead("lo más escuchado esta semana","internet archive"),sh);}
    if(home.recent.length)box.append(secHead("recién subido","sellos con licencia libre"),...home.recent.map(it=>discRow(it,null,home.recent)));
  }else{box.append(el("div","hint",home.error||"no hay conexión con internet archive. buscá cuando vuelva."));home=null;}
  l.replaceChildren(box);l.scrollTop=0;
}
/* list: la lista de discos de donde se abrió (búsqueda o discos favoritos); "seguir solo" sigue por ahí */
async function openAlbum(it,list){
  go("album");album=null;listMsg("abriendo…");fillCover($("hdDisc"),it.id);
  $("albumName").textContent=it.title;$("backTools").replaceChildren();$("albumSub").replaceChildren(subLine([it.creator,it.lic],it.community));
  let r;try{r=await api().free_tracks(it.id);}catch(e){r={ok:false,error:"no se pudo abrir."};}
  if(view!=="album")return;
  if(!r.ok){listMsg(r.error);return;}
  album=albumOf(it.id,r,it);
  if(list&&list.includes(it))album.src={list,i:list.indexOf(it)};
  if(r.fav)favAlbums.add(it.id);else favAlbums.delete(it.id);
  r.tracks.forEach(t=>{if(t.fav)favKeys.add(tkey(t));else favKeys.delete(tkey(t));});
  renderAlbum();
}
function albumOf(id,r,it){
  return{id,title:r.title||(it&&it.title)||"",creator:r.creator||(it&&it.creator)||"",lic:r.lic,community:!!r.community,
    tracks:r.tracks.map(t=>Object.assign(t,{iid:id}))};
}
function ib(ic,title,fn,cls){const b=el("button","ic2"+(cls?" "+cls:""));icon(b,ic);b.title=title;b.onclick=e=>{e.stopPropagation();fn(b);};return b}
const lossOf=tracks=>tracks.every(t=>t.lossless)?true:tracks.some(t=>t.lossless)?"algunos":false;
function albumMore(al,btn){
  menu(btn,[["queue","agregar disco a la cola",()=>enqueue(al,al.tracks.map((_,n)=>n))],
    ["down","bajar disco completo",()=>dlMenu(btn,{lossless:lossOf(al.tracks)},(f,nm)=>grabMany({source:"album",id:al.id,fmt:f,norm:nm},`disco "${al.title}"`)),{dl:true}],
    ["copy","copiar créditos",()=>copyCredits(al.id)],
    ["ext","ver en internet archive",()=>api().open_source(al.id)]]);
}
function renderAlbum(){
  if(!album)return;
  $("albumName").textContent=album.title;$("back").title=[album.title,album.creator,album.lic].filter(Boolean).join(" · ");
  $("albumSub").replaceChildren(subLine([album.creator,album.lic,`${album.tracks.length} ${album.tracks.length>1?"temas":"tema"}`],album.community));
  const af=favAlbums.has(album.id),al=album;
  $("backTools").replaceChildren(
    ib(af?"added":"add",af?"sacar el disco de tus favoritos":"agregar el disco a tus favoritos",()=>favAlbum(al),af?"on":""),
    ib("more","más opciones",b=>albumMore(al,b)));
  const l=$("list");l.replaceChildren(...album.tracks.map((t,n)=>trackRow(album,n)));l.scrollTop=0;
  paintNow();dlLock();
}
/* fila de un tema: ▶ · título y artista · ⊕ · ↓ · ⋯ */
function trackRow(al,n){
  const t=al.tracks[n],row=el("div","it"+(t.broken?" off":"")),fill=el("span","fill"),pl=icon(el("button","pl"),"play"),tx=el("div","tx");
  tx.append(el("div","a",t.title),el("div","b",t.broken?"no disponible":[artistOf(t,al),t.dur?fmt(t.dur):""].filter(Boolean).join(" · ")));
  const fv=favKeys.has(tkey(t));
  const fav=ib(fv?"added":"add",fv?"sacar de tus favoritos":"agregar a tus favoritos",()=>favTrack(t),fv?"on":"");
  fav.dataset.fav="1";
  const get=el("button","get"+(t.have?" ok":""));
  icon(get,t.have?"have":"down");
  get.title=t.have?"ya está en la carpeta":"descargar";
  const more=ib("more","más opciones",b=>menu(b,[["queue","agregar a la cola",()=>enqueue(al,[n])],
    ["copy","copiar créditos",()=>copyCredits(t.iid,t.key)],
    ["ext","ver en internet archive",()=>api().open_source(t.iid)]]));
  pl.title="escuchar";row.title=t.title;row.dataset.k=tkey(t);
  pl.onclick=()=>{if(isNowT(t))toggle();else playAt(al,n);};
  get.onclick=e=>{e.stopPropagation();if(busy&&!get.classList.contains("ok"))return;
    dlMenu(get,{lossless:!!t.lossless,ext:t.ext,mp3:t.mp3,have:t.have},(f,nm)=>grab(t,row,f,nm));};
  row.append(fill,...(t.have?[gripFor(t)]:[]),pl,tx,fav,get,more);
  return row;
}
/* arrastrar: Python le pasa a Windows el archivo de la carpeta de descargas */
function gripFor(t){
  const g=el("span","dg");g.innerHTML=GRIP;g.title="arrastralo a tu programa, al escritorio o a una carpeta";
  g.addEventListener("pointerdown",e=>dragOut(e,"ia",t.iid,t.key));
  return g;
}
async function dragOut(e,kind,a,b){
  if(e.button!==0)return;e.preventDefault();e.stopPropagation();closePop();
  await ready();
  let r;try{r=await api().drag_out(kind,a||null,b||null);}catch(_){r=null;}
  if(r==="nada")toast("no encontré el archivo en la carpeta. bajalo de nuevo.");
}
async function copyCredits(iid,key){
  await ready();
  let ok=false;try{ok=await api().credits(iid,key||null);}catch(e){}
  toast(ok?"créditos copiados: pegalos en la descripción":"no se pudieron copiar los créditos.");
}

/* ---------------------------------------------------------------- favoritos */
async function loadFavs(){await ready();try{favData=await api().favs();}catch(e){return;}
  favKeys.clear();favAlbums.clear();favData.tracks.forEach(t=>{t.iid=t.id;favKeys.add(tkey(t));});favData.albums.forEach(a=>favAlbums.add(a.id));}
const favAlbumObj=()=>({id:"fav",title:"música favorita",creator:"",tracks:favData.tracks});
function favMore(btn){
  const tr=favKind==="tracks",miss=tr?favData.tracks.filter(t=>!t.have).length:favData.albums.length;
  menu(btn,[["playall","reproducir todo",playAllFavs,{off:tr?!favData.tracks.length:!favData.albums.length}],
    ["down",miss?`bajar todo (${miss}${tr?"":miss>1?" discos":" disco"})`:"ya tenés todo",
      ()=>dlMenu(btn,{lossless:tr?lossOf(favData.tracks.filter(t=>!t.have)):"algunos"},(f,nm)=>grabMany({source:"favs",kind:favKind,fmt:f,norm:nm},tr?"favoritos":"discos favoritos")),
      {off:!miss,dl:true}]]);
}
function renderFavs(){
  $("albumName").textContent="música favorita";$("back").title="";$("hdDisc").hidden=true;
  const seg=el("span","seg"),bt=el("button",null,`temas ${favData.tracks.length}`),ba=el("button",null,`discos ${favData.albums.length}`);
  bt.setAttribute("aria-pressed",favKind==="tracks");ba.setAttribute("aria-pressed",favKind==="albums");
  bt.onclick=()=>{favKind="tracks";renderFavs();};ba.onclick=()=>{favKind="albums";renderFavs();};
  seg.append(bt,ba);$("albumSub").replaceChildren(seg);
  $("backTools").replaceChildren(ib("more","más opciones",favMore));
  const l=$("list");
  if(favKind==="tracks"){
    const al=favAlbumObj();
    l.replaceChildren(...(al.tracks.length?al.tracks.map((t,n)=>trackRow(al,n)):[rich("div","hint","todavía no hay temas. tocá {add} en un tema para guardarlo acá.")]));
  }else{
    l.replaceChildren(...(favData.albums.length?favData.albums.map(a=>discRow(a,[
      ib("added","sacar el disco de tus favoritos",()=>favAlbum(a),"on"),
      ib("more","más opciones",async b=>{const al=await fetchAlbum(a);if(al)albumMore(al,b);})],favData.albums)):
      [rich("div","hint","todavía no hay discos. tocá {add} arriba de un disco para guardarlo acá.")]));
  }
  paintNow();dlLock();
}
async function fetchAlbum(a,quiet){
  let r;try{r=await api().free_tracks(a.id);}catch(e){r={ok:false};}
  if(!r.ok){if(!quiet)toast(r.error||"no se pudo abrir el disco.");return null;}
  return albumOf(a.id,r,a);
}
async function favTrack(t){
  const on=!favKeys.has(tkey(t));
  await ready();
  if(!await api().fav_track(t.iid,t.key,on)){toast("no se pudo guardar en favoritos.");return;}
  if(on)favKeys.add(tkey(t));else favKeys.delete(tkey(t));
  toast(on?"agregado a tus favoritos":"sacado de tus favoritos");
  await loadFavs();
  if(view==="favs")renderFavs();else paintFavs();
  if(tab==="lib"&&window.lbSavedShown&&lbSavedShown())lbRender();
  syncBubble();
}
async function favAlbum(a){
  const on=!favAlbums.has(a.id);
  await ready();
  if(!await api().fav_album(a.id,on)){toast("no se pudo guardar en favoritos.");return;}
  toast(on?"disco agregado a tus favoritos":"disco sacado de tus favoritos");
  await loadFavs();renderView();
  if(tab==="lib"&&window.lbSavedShown&&lbSavedShown())lbRender();
}
function paintFav(b,on){icon(b,on?"added":"add");b.classList.toggle("on",on);b.title=on?"sacar de tus favoritos":"agregar a tus favoritos";}
function paintFavs(){
  document.querySelectorAll("#list .it[data-k],#llist .it[data-m]").forEach(r=>{const h=r.querySelector("[data-fav]");if(h)paintFav(h,favKeys.has(r.dataset.k));});
  paintNow();
}
async function playAllFavs(){
  if(favKind==="tracks"){const al=favAlbumObj();if(!al.tracks.length)return;
    if(!now){playAt(al,0);enqueue(al,al.tracks.map((_,n)=>n).slice(1),true);}else enqueue(al,al.tracks.map((_,n)=>n));return;}
  toast("cargando los discos…");
  for(const a of favData.albums){const al=await fetchAlbum(a);if(!al)continue;
    if(!now){playAt(al,0);enqueue(al,al.tracks.map((_,n)=>n).slice(1),true);}else enqueue(al,al.tracks.map((_,n)=>n),true);}
  toast(`cola: ${queue.length} temas`);
}

/* ---------------------------------------------------------------- cola */
let queue=[];   // temas que suenan después del actual, antes de seguir con el disco: {al, n}
function enqueue(al,ns,quiet){
  ns.forEach(n=>queue.push({al,n}));
  if(!quiet)toast(ns.length>1?`${ns.length} temas agregados a la cola`:"agregado a la cola");
  if(!now&&queue.length)advance();
  paintQueue();if(view==="queue")renderQueue();
}
function paintQueue(){const n=$("pQn");n.textContent=String(queue.length);n.hidden=!queue.length;if(now)paintNow();preloadNext();}
$("pQueue").onclick=()=>{if(tab!=="free")showTab("free");if(view!=="queue")go("queue");else renderQueue();};
function renderQueue(){
  $("albumName").textContent=`cola (${queue.length})`;$("back").title="";$("hdDisc").hidden=true;
  const sw=el("button","sw");sw.setAttribute("aria-pressed",auto);sw.title=auto?"seguir solo: prendido":"seguir solo: apagado";
  const lab=el("button","qauto","seguir solo");lab.onclick=sw.onclick=()=>setAuto(!auto);
  $("albumSub").replaceChildren(lab,sw);
  const clr=el("button","lnk","vaciar");clr.onclick=()=>{queue=[];paintQueue();renderQueue();};clr.disabled=!queue.length;
  $("backTools").replaceChildren(clr);
  const l=$("list"),after=afterLine();
  if(!queue.length){l.replaceChildren(rich("div","hint",after||"la cola está vacía. agregá temas desde el {more} de cada tema o de un disco."));return;}
  l.replaceChildren(...queue.map((q,i)=>{
    const t=q.al.tracks[q.n],row=el("div","it"),pl=icon(el("button","pl"),"play"),tx=el("div","tx");
    tx.append(el("div","a",t.title),el("div","b",[artistOf(t,q.al),t.dur?fmt(t.dur):""].filter(Boolean).join(" · ")));
    pl.title="escuchar ahora";pl.onclick=()=>{queue.splice(i,1);playAt(q.al,q.n,true);paintQueue();renderQueue();};
    const x=ib("x","sacar de la cola",()=>{queue.splice(i,1);paintQueue();renderQueue();});
    row.append(el("span","fill"),pl,tx,x);return row;}),...(after?[el("div","after",after)]:[]));
}
/* qué suena cuando se termina la cola */
function afterLine(){
  if(!auto)return now?"seguir solo está apagado: al terminar, se frena.":"";
  if(!ctx)return "";
  const left=ctx.al.tracks.slice(ctx.n+1).filter(t=>!t.broken).length;
  if(left)return `después sigue "${ctx.al.title}" (${left} ${left>1?"temas":"tema"})`;
  const j=nextDiscIdx();
  return j>=0?`después sigue con el disco "${ctx.al.src.list[j].title}"`:"";
}
function setAuto(v){
  auto=v;ready().then(()=>api().set_option("auto",v));
  toast(v?"sigue solo: al terminar el disco, pasa al próximo":"se frena al terminar cada tema");
  if(view==="queue")renderQueue();paintNow();preloadNext();syncBubble();
}

/* ---------------------------------------------------------------- música: reproductor */
/* dos reproductores: mientras suena uno, el otro ya va cargando el tema siguiente */
let player=$("player"),nextP=$("player2");
let now=null,ctx=null,auto=true,loading=false,failStreak=0,watchT=null;   // now: lo que suena {al, n}; ctx: el disco del que viene
const cur=()=>now&&now.al.tracks[now.n];
const isNowT=t=>!!now&&cur().iid===t.iid&&cur().key===t.key;
const SRC_OK=/^(https:\/\/(([a-z0-9-]+\.)*archive\.org|lib\d+\.yotengo\.example)\/|http:\/\/127\.0\.0\.1:\d+\/[\w-]{32}\/\d+\/)/;
/* lo que sigue: primero la cola, después el disco; los temas rotos se saltean */
function nextOf(){
  while(queue.length){const q=queue[0];if(!q.al.tracks[q.n]||q.al.tracks[q.n].broken){queue.shift();continue;}return{al:q.al,n:q.n,q:true};}
  if(ctx)for(let k=ctx.n+1;k<ctx.al.tracks.length;k++)if(!ctx.al.tracks[k].broken)return{al:ctx.al,n:k};
  return null;
}
const hasNext=()=>!!nextOf()||nextDiscIdx()>=0;
/* seguir solo: al terminar el disco, el próximo de la lista de donde vino (búsqueda o discos favoritos) */
function nextDiscIdx(){const s=ctx&&ctx.al.src;return auto&&s&&s.i+1<s.list.length?s.i+1:-1;}
let discBusy=false;
async function nextDisc(){
  const s=ctx&&ctx.al.src;if(!auto||!s||discBusy)return false;
  discBusy=true;
  try{
    for(let j=s.i+1;j<s.list.length&&j<=s.i+5;j++){            // a lo sumo 5 discos seguidos que no abran
      const al=await fetchAlbum(s.list[j],true);if(!al)continue;
      al.src={list:s.list,i:j};
      al.tracks.forEach(t=>{if(t.fav)favKeys.add(tkey(t));});
      const k=al.tracks.findIndex(t=>!t.broken&&SRC_OK.test(t.preview||""));if(k<0)continue;
      const follow=view==="album"&&album&&album.id===ctx.al.id;
      playAt(al,k);
      if(follow){album=al;renderAlbum();}
      if(view==="queue")renderQueue();
      toast(`sigue con "${al.title}"`);
      return true;
    }
  }finally{discBusy=false;}
  return false;
}
/* siguiente: cola, disco y, con seguir solo, el próximo disco */
function goOn(){if(advance())return true;if(nextDiscIdx()>=0){nextDisc();return true;}return false;}
function playAt(al,n,fromQueue){
  const t=al.tracks[n];
  if(!t||!SRC_OK.test(t.preview||""))return;
  lp.pause();if(window.sndStop)sndStop();now={al,n};if(!fromQueue)ctx={al,n};
  t.tried2=false;
  if(nextP.dataset.k===tkey(t)&&nextP.getAttribute("src")){   // ya estaba cargando: se cambia de reproductor
    const old=player;player=nextP;nextP=old;
    old.pause();old.removeAttribute("src");old.dataset.k="";old.load();
  }else{
    player.src=t.preview;player.dataset.k=tkey(t);
  }
  player.volume=.8;loading=true;
  clearTimeout(watchT);watchT=setTimeout(()=>{if(loading&&now&&cur()===t)broken(t);},25000);
  player.play().catch(()=>{});paintNow();
}
function advance(){
  const x=nextOf();if(!x)return false;
  if(x.q)queue.shift();
  playAt(x.al,x.n,!!x.q);paintQueue();if(view==="queue")renderQueue();return true;
}
/* tema que no carga: se prueba una vez por el camino largo; si sigue sin cargar, "no disponible" y al siguiente */
function broken(t){
  if(!now||cur()!==t)return;
  if(!t.tried2&&t.preview2&&t.preview2!==t.preview&&SRC_OK.test(t.preview2)){t.tried2=true;player.src=t.preview2;player.play().catch(()=>{});return;}
  loading=false;clearTimeout(watchT);t.broken=true;
  const r=nowRow();if(r){r.classList.add("off");r.querySelector(".b").textContent="no disponible";}
  if(++failStreak<=5&&auto&&goOn()){toast("ese tema no está disponible: paso al siguiente.");return;}
  toast("ese tema no está disponible.");player.pause();paintNow();syncBubble();
}
function preloadNext(){
  if(!now||loading)return;
  const x=nextOf(),t=x&&x.al.tracks[x.n];
  if(!x){const j=nextDiscIdx(),s=ctx&&ctx.al.src;            // último tema: se consulta el próximo disco de antemano
    if(j>=0&&!s.warm){s.warm=true;ready().then(()=>api().free_tracks(s.list[j].id)).catch(()=>{});}return;}
  if(!t||!SRC_OK.test(t.preview||"")){return;}
  if(nextP.dataset.k===tkey(t))return;
  nextP.dataset.k=tkey(t);nextP.preload="auto";nextP.src=t.preview;nextP.load();
}
function toggle(){if(!now)return;if(player.paused)player.play().catch(()=>{});else player.pause();}
const MROWS="#list .it[data-k],#llist .it[data-m]";
function nowRow(){if(!now)return null;const k=tkey(cur());return[...document.querySelectorAll(MROWS)].find(r=>r.dataset.k===k&&r.offsetParent)||null;}
function paintNow(){
  $("pbar").hidden=!now||!(tab==="free"||tab==="lib");
  const on=!!now&&!player.paused,k=now?tkey(cur()):null;
  document.querySelectorAll(MROWS).forEach(r=>{
    const mine=r.dataset.k===k,pl=r.querySelector(".pl");
    r.classList.toggle("now",mine);icon(pl,mine&&on&&!loading?"pause":"play");pl.classList.toggle("ld",mine&&loading);
    if(!mine)r.querySelector(".fill").style.width="0";
  });
  if(!now)return;
  const t=cur();
  $("pTitle").textContent=t.title;$("pTitle").title=t.title;$("pArt").textContent=loading?"cargando…":artistOf(t,now.al);
  fillCover($("pCover"),t.lib?t.cover:t.iid);$("pFav").hidden=!!t.lib;
  icon($("pPlay"),on&&!loading?"pause":"play");$("pPlay").classList.toggle("ld",loading);
  paintFav($("pFav"),favKeys.has(tkey(t)));
  $("pPrev").disabled=now.n<=0&&player.currentTime<3;$("pNext").disabled=!hasNext();
  progress();
}
function progress(){
  if(!now)return;
  const d=isFinite(player.duration)&&player.duration?player.duration:(cur().dur||0),c=player.currentTime||0,p=d?Math.min(100,c/d*100):0;
  $("pBar").title=`${fmt(c)} / ${fmt(d)}`;
  $("pBar").querySelector("i").style.width=p+"%";$("pBar").querySelector("b").style.left=p+"%";
  const r=nowRow();if(r)r.querySelector(".fill").style.width=p+"%";   // la fila que suena se va llenando de rojo
}
/* la burbuja muestra lo que suena y manda sus botones acá */
let syncT=null;
function syncBubble(){clearTimeout(syncT);syncT=setTimeout(()=>{ready().then(()=>{const t=cur();
  api().now_playing(t?{title:t.title,artist:artistOf(t,now.al),playing:!player.paused,fav:!t.lib&&favKeys.has(tkey(t)),next:hasNext(),prev:now.n>0}:null);});},60);}
/* los dos reproductores escuchan lo mismo, pero solo cuenta el que está sonando */
[player,nextP].forEach(a=>{
  const mine=fn=>e=>{if(e.target===player)fn(e);};
  a.addEventListener("timeupdate",mine(progress));
  a.addEventListener("playing",mine(()=>{loading=false;failStreak=0;clearTimeout(watchT);paintNow();syncBubble();preloadNext();}));
  a.addEventListener("play",mine(()=>{paintNow();syncBubble();}));
  a.addEventListener("pause",mine(()=>{paintNow();syncBubble();}));
  a.addEventListener("ended",mine(()=>{if(!(auto&&goOn())){player.currentTime=0;paintNow();syncBubble();}}));
  a.addEventListener("error",e=>{
    if(e.target!==player){if(e.target.getAttribute("src")){e.target.dataset.k="";}return;}   // falló la precarga: no pasa nada
    if(now&&player.getAttribute("src"))broken(cur());});
});
$("pPlay").onclick=toggle;
$("pPrev").onclick=()=>{if(!now)return;if(player.currentTime>3||now.n<=0){player.currentTime=0;progress();}else playAt(now.al,now.n-1);};
$("pNext").onclick=()=>goOn();
$("pFav").onclick=()=>{if(now&&!cur().lib)favTrack(cur());};
$("pBar").addEventListener("pointerdown",e=>{
  if(!now)return;const bar=$("pBar");
  drag(bar,e,ev=>{const d=player.duration||cur().dur;if(d){player.currentTime=frac(ev,bar)*d;progress();}});
});

/* ---------------------------------------------------------------- música: descargas */
async function grab(t,row,f,nm){
  if(busy)return;
  busy=true;dlCtx={kind:"ia",row};lock(true);
  const get=row.querySelector(".get");get.classList.remove("ok");get.textContent="0%";
  await ready();
  let r;try{r=await api().download({source:"ia",id:t.iid,key:t.key,fmt:f,norm:nm});}catch(e){r=false;}
  if(r!==true){busy=false;dlCtx=null;lock(false);icon(get,"down");toast(r==="nada"?"ya lo tenés en la carpeta.":"no se pudo empezar la descarga.");}
}
/* disco entero o todo lo de favoritos: de a un tema, salteando lo que ya está en la carpeta.
   El avance se ve en una barrita fija arriba del reproductor. */
async function grabMany(job,label){
  if(busy)return;
  busy=true;dlCtx={kind:"batch",label};lock(true);stat(`preparando ${label}…`,0);
  await ready();
  let r;try{r=await api().download(job);}catch(e){r=false;}
  if(r===true)return;
  busy=false;dlCtx=null;lock(false);$("dlStat").hidden=true;
  toast(r==="nada"?"ya tenés todo eso en la carpeta.":"no se pudo empezar la descarga.");
}
function stat(text,p,done){const s=$("dlStat");s.hidden=false;s.querySelector("span").textContent=text;s.querySelector("i").style.width=p+"%";$("statOpen").hidden=!done;}
function iaEvent(name,d){
  const c=dlCtx;
  if(c.kind==="ia"&&c.snd){sndEvent(name,d,c);if(name!=="done"&&name!=="error")return;}
  else if(c.kind==="ia"){
    const get=c.row.querySelector(".get");
    if(name==="progress")get.textContent=Math.floor(d.p)+"%";
    if(name==="done"){icon(get,"have");get.classList.add("ok");get.title="ya está en la carpeta";
      const k=c.row.dataset.k;let tt=null;[...(album?album.tracks:[]),...favData.tracks,...(window.lbSavedTracks?lbSavedTracks():[])].forEach(t=>{if(tkey(t)===k){t.have=true;tt=t;}});
      if(tt&&!c.row.querySelector(".dg"))c.row.insertBefore(gripFor(tt),c.row.querySelector(".pl"));}
    if(name==="error")icon(get,"down");
  }else if(name==="progress"){
    stat(`bajando ${d.k+1} de ${d.n} · ${Math.floor(d.p)}%`,(d.k+d.p/100)/d.n*100);
  }
  if(name==="done"||name==="error"){
    busy=false;dlCtx=null;
    lock(false);
    if(name==="error"){toast(d.msg);if(c.kind==="batch")$("dlStat").hidden=true;}
    else{
      const what=c.snd?"sonidos":"temas";
      const msg=d.failed?`listo: ${d.n} ${what} · ${d.failed} no se pudieron bajar`:d.n>1?`listo: ${d.n} ${what} en tu biblioteca`:"listo: está en tu biblioteca";
      if(window.app.libChanged)app.libChanged();
      toast(msg);
      if(c.kind==="batch"){stat(msg,100,true);clearTimeout(stat._t);stat._t=setTimeout(()=>{if(!busy)$("dlStat").hidden=true;},8000);}
    }
    if(c.kind==="batch")refreshHave();
    if(c.onDone&&name==="done")c.onDone();
  }
}
/* después de bajar en lote o de cambiar la carpeta, se ponen al día los "ya está en la carpeta" */
async function refreshHave(){
  await loadFavs();
  if(view==="favs")renderFavs();
  if(tab==="lib"&&window.lbSavedShown&&lbSavedShown())lbRender();
  if(view==="album"&&album){const a=await fetchAlbum(album);if(a&&view==="album"&&album&&album.id===a.id){album=a;renderAlbum();}}
}

/* ---------------------------------------------------------------- link: tarjeta y escucha */
const lp=$("lplayer");
let stopAt=null,fragPlaying=null;
function setCard(state,o={}){
  const c=$("card"),f=c.querySelector(".fill");
  if(state!==cardState){const t=$("ctx");t.classList.remove("rise");void t.offsetWidth;t.classList.add("rise");}
  cardState=state;c.className="card "+state;$("cDrag").hidden=!(state==="done"&&o.drag);
  $("cPlay").hidden=$("cTl").hidden=!track||state==="empty"||state==="loading";
  if(state==="empty"){$("t1").textContent="el tema aparece acá";$("t1").title="";$("t2").textContent="pegá un link y lo busco solo";$("tm").textContent="";f.style.width="0";}
  if(state==="loading"){$("t1").textContent="buscando…";$("t2").textContent="un segundo";$("tm").textContent="";f.style.width="0";}
  if(state==="ready"){$("t1").textContent=track.name;$("t1").title=track.name;$("t2").textContent=track.ch?`${track.ch} · ${fmtLabel()}`:fmtLabel();$("tm").textContent="";f.style.width="0";}
  if(state==="dl"){f.style.width=o.p+"%";$("tm").textContent=Math.floor(o.p)+"%";$("t2").textContent=o.sub;}
  if(state==="done"){f.style.width="100%";icon($("tm"),"check");
    const a=rich("button","lnk",o.n>1?`${o.n} archivos · abrir carpeta {chev}`:"abrir carpeta {chev}");
    a.onclick=()=>api().open_folder("link");$("t2").replaceChildren(a);}
  if(state==="fail"){f.style.width="0";$("tm").textContent="!";$("t2").textContent=o.msg;}
}
function stopLink(){lp.pause();lp.removeAttribute("src");lp.load();stopAt=null;fragPlaying=null;}
/* pide la dirección del audio una sola vez y escucha desde "from" hasta "to" (en segundos) */
async function linkPlay(from,to,frag){
  const tr=track;if(!tr)return;
  if(!tr.src){
    if(tr.loading)return;tr.loading=true;paintLink();
    await ready();
    let r;try{r=await api().link_audio(tr.id);}catch(e){r={ok:false};}
    tr.loading=false;
    if(track!==tr)return;
    if(!r.ok||!/^https:\/\/[a-z0-9.-]+\.googlevideo\.com\//i.test(r.src||"")){paintLink();toast("no pude cargar el audio para escucharlo.");return;}
    tr.src=r.src;lp.src=r.src;
  }
  player.pause();if(window.sndStop)sndStop();
  if(from!=null)lp.currentTime=from;
  stopAt=to==null?null:to;fragPlaying=frag||null;
  lp.play().catch(()=>{paintLink();});
  paintLink();
}
function paintLink(){
  const on=!lp.paused;
  icon($("cPlay"),on&&!fragPlaying?"pause":"play");$("cPlay").classList.toggle("ld",!!(track&&track.loading));
  document.querySelectorAll("#frags .fw").forEach((w,i)=>{const b=w.querySelector(".pl");if(b)icon(b,on&&fragPlaying===frags[i]?"pause":"play");});
  linkProgress();
}
function linkProgress(){
  if(!track)return;
  const d=track.dur||0,c=lp.currentTime||0,p=d?Math.min(100,c/d*100):0;
  $("cCur").textContent=fmt(c);$("cDur").textContent=fmt(d);
  $("fr").querySelector(".pg").style.width=p+"%";$("fr").querySelector(".ph").style.left=p+"%";
}
lp.addEventListener("timeupdate",()=>{if(stopAt!=null&&lp.currentTime>=stopAt){lp.pause();stopAt=null;}linkProgress();});
lp.addEventListener("play",paintLink);
lp.addEventListener("pause",()=>{fragPlaying=stopAt==null?null:fragPlaying;paintLink();});
lp.addEventListener("ended",()=>{stopAt=null;fragPlaying=null;paintLink();});
lp.addEventListener("error",()=>{if(track&&lp.getAttribute("src")){track.src=null;paintLink();toast("no se pudo escuchar. probá de nuevo.");}});
$("cPlay").onclick=()=>{if(!lp.paused&&!fragPlaying){lp.pause();return;}linkPlay(null,null);};

/* línea de tiempo: tocar para escuchar desde ahí; con fragmentos, arrastrar los bordes blancos marca desde y hasta */
function renderTl(){
  const fr=$("fr");fr.querySelectorAll(".rg,.h").forEach(x=>x.remove());
  if(!track||!isFrag())return;
  const d=track.dur||1;
  frags.forEach((f,i)=>{const r=check(f);if(!r.ok)return;
    const g=el("div",i===sel?"rg sel":"rg");g.style.left=r.a/d*100+"%";g.style.width=(r.b-r.a)/d*100+"%";g.dataset.k=i;fr.insertBefore(g,fr.querySelector(".ph"));});
  const f=frags[sel],r=f&&check(f);
  if(r&&r.ok)["a","b"].forEach(w=>{const h=el("div","h");h.dataset.h=w;h.style.left=r[w]/d*100+"%";h.title=w==="a"?"desde":"hasta";fr.append(h);});
}
$("fr").addEventListener("pointerdown",e=>{
  if(!track||busy)return;const fr=$("fr"),d=track.dur;
  const h=e.target.closest(".h"),g=e.target.closest(".rg");
  if(h){
    const f=frags[sel],w=h.dataset.h;
    drag(fr,e,ev=>{const v=Math.round(frac(ev,fr)*d),r=check(f);if(!r.ok)return;
      if(w==="a")f.a=fmt(Math.min(v,r.b-1));else f.b=fmt(Math.max(v,r.a+1));
      syncFrag(sel);});
    return;
  }
  if(g){sel=+g.dataset.k;renderFrags();return;}
  stopAt=null;fragPlaying=null;
  drag(fr,e,ev=>{const t=frac(ev,fr)*d;if(track.src){lp.currentTime=t;linkProgress();}else linkPlay(t);});
  if(lp.paused&&track.src)lp.play().catch(()=>{});
  paintLink();
});

function onUrlInput(){
  $("urlErr").hidden=true;$("buscar").disabled=!$("url").value.trim()||busy;
  if(track||cardState!=="empty"){stopLink();track=null;frags=[];setCard("empty");$("opts").hidden=true;}
  refresh();
}
/* si lo que se pegó o escribió es un link de video, se busca solo */
let autoT=null;
$("url").addEventListener("input",()=>{onUrlInput();clearTimeout(autoT);if(ytId($("url").value)&&!busy)autoT=setTimeout(buscar,150);});
$("url").addEventListener("keydown",e=>{if(e.key==="Enter"&&!$("buscar").disabled)buscar();});
$("buscar").onclick=buscar;

async function buscar(){
  clearTimeout(autoT);
  const link=$("url").value.trim();
  if(!ytId(link)){$("urlErr").textContent="eso no parece un link de video de youtube.";$("urlErr").hidden=false;return;}
  stopLink();track=null;$("opts").hidden=true;$("urlErr").hidden=true;setCard("loading");$("buscar").disabled=true;refresh();
  await ready();
  let r;try{r=await api().info(link);}catch(e){r={ok:false,error:"no pude leer ese video."};}
  if($("url").value.trim()!==link)return;
  $("buscar").disabled=false;
  if(!r.ok){setCard("empty");$("urlErr").textContent=r.error;$("urlErr").hidden=false;refresh();return;}
  track={id:r.id,name:r.title,ch:r.channel,dur:r.duration,src:null};
  setCard("ready");$("opts").hidden=false;frags=[newFrag(0)];sel=0;renderFrags();paintLink();refresh();
}

/* ---------------------------------------------------------------- link: fragmentos */
function newFrag(from){const d=track.dur;from=Math.min(from,Math.max(0,d-1));return{a:fmt(from),b:fmt(Math.min(from+60,d))};}
function check(f){
  const a=parse(f.a),b=parse(f.b),d=track.dur;
  if(isNaN(a))return{bad:"a",msg:"escribí el inicio como 1:20 o 1:02:30."};
  if(isNaN(b))return{bad:"b",msg:"escribí el final como 1:20 o 1:02:30."};
  if(a>=d)return{bad:"a",msg:`el inicio pasa la duración (${fmt(d)}).`};
  if(b>d)return{bad:"b",msg:`el final pasa la duración (${fmt(d)}).`};
  if(b<=a)return{bad:"b",msg:"el final tiene que ser después del inicio."};
  return{ok:true,a,b};
}
function invalidate(){if(cardState==="done"||cardState==="fail")setCard("ready");}
function renderFrags(){
  const box=$("frags");box.replaceChildren();
  if(sel>=frags.length)sel=frags.length-1;
  frags.forEach((f,i)=>{
    const w=el("div",f.isNew?"fw rise":"fw");f.isNew=false;
    const fr=el("div",i===sel?"frag sel":"frag"),ia=el("input","t"),ib=el("input","t"),ln=el("span","ln"),
      pl=icon(el("button","pl"),"play"),x=icon(el("button","x"),"x"),err=el("div","err");
    ia.value=f.a;ib.value=f.b;ia.spellcheck=ib.spellcheck=false;ia.setAttribute("aria-label","desde");ib.setAttribute("aria-label","hasta");
    pl.title="escuchar este fragmento";x.title="quitar fragmento";x.hidden=frags.length<2;err.hidden=true;
    fr.append(el("span","n",String(i+1)),ia,el("span","s","–"),ib,ln,pl,x);w.append(fr,err);
    const pick=()=>{if(sel!==i){sel=i;box.querySelectorAll(".frag").forEach((q,k)=>q.classList.toggle("sel",k===sel));renderTl();}};
    fr.addEventListener("pointerdown",pick);ia.onfocus=ib.onfocus=pick;
    ia.oninput=()=>{f.a=ia.value;invalidate();paint(w,f);renderTl();refresh();};
    ib.oninput=()=>{f.b=ib.value;invalidate();paint(w,f);renderTl();refresh();};
    ia.onblur=()=>{const v=parse(f.a);if(!isNaN(v))f.a=ia.value=fmt(v);paint(w,f);};
    ib.onblur=()=>{const v=parse(f.b);if(!isNaN(v))f.b=ib.value=fmt(v);paint(w,f);};
    pl.onclick=e=>{e.stopPropagation();
      if(fragPlaying===f&&!lp.paused){lp.pause();return;}
      const r=check(f);if(!r.ok){toast("primero corregí el fragmento.");return;}
      linkPlay(r.a,r.b,f);};
    x.onclick=e=>{e.stopPropagation();if(fragPlaying===f)lp.pause();frags=frags.filter(y=>y!==f);invalidate();renderFrags();refresh();};
    box.append(w);paint(w,f);
  });
  const cur=box.children[sel];if(cur)cur.scrollIntoView({block:"nearest"});
  renderTl();paintLink();
}
/* después de arrastrar en la línea de tiempo, los números del fragmento se ponen al día */
function syncFrag(i){
  const w=$("frags").children[i],f=frags[i];if(!w)return;
  const [ia,ib]=w.querySelectorAll("input");ia.value=f.a;ib.value=f.b;
  invalidate();paint(w,f);renderTl();refresh();
}
function paint(w,f){
  const r=check(f),[ia,ib]=w.querySelectorAll("input"),m=w.querySelector(".err");
  ia.classList.toggle("bad",r.bad==="a");ib.classList.toggle("bad",r.bad==="b");
  m.hidden=!!r.ok;m.textContent=r.msg||"";w.querySelector(".ln").textContent=r.ok?fmt(r.b-r.a):"";
}
$("fragOn").onclick=()=>{const on=!isFrag();$("fragOn").setAttribute("aria-pressed",on);$("fragBox").hidden=$("addFrag").hidden=!on;invalidate();renderTl();refresh();};
$("fragLbl").onclick=()=>$("fragOn").click();
$("addFrag").onclick=()=>{
  const last=frags[frags.length-1],end=parse(last&&last.b);
  frags.push(Object.assign(newFrag(isNaN(end)?0:end),{isNew:true}));sel=frags.length-1;invalidate();renderFrags();refresh();
  const l=$("frags");l.scrollTop=l.scrollHeight;
};
function refresh(){
  const d=$("dl");
  if(busy&&dlCtx&&dlCtx.kind==="link"){d.disabled=true;d.textContent="descargando…";return;}
  const fm=isFrag();
  d.disabled=busy||!(track&&cardState!=="loading"&&(!fm||frags.every(f=>check(f).ok)));
  d.textContent=fm?(frags.length>1?`descargar ${frags.length} fragmentos`:"descargar fragmento"):`descargar ${pref.lfmt}`;
}
/* mientras baja un link se bloquea todo; mientras baja música se sigue navegando y escuchando */
function lock(on){
  const linkDl=on&&dlCtx&&dlCtx.kind==="link";
  document.querySelectorAll(".bd input,.bd button,#upd,.tabs button,#libBtn").forEach(x=>x.disabled=linkDl);
  if(linkDl){document.querySelectorAll("#cPlay,#frags .pl").forEach(x=>x.disabled=false);return;}
  $("buscar").disabled=!$("url").value.trim();$("qGo").disabled=!$("q").value.trim();
  refresh();paintNow();dlLock();
}
function dlLock(){if(busy)document.querySelectorAll("#dl,#upd,#chFolder,#lbAdd").forEach(x=>x.disabled=true);}
/* descargar en link: primero el menú (mp3 · original, normalizar) */
$("dl").onclick=()=>{
  if(busy||!track)return;
  dlMenu($("dl"),{link:true,lossless:false},(f,nm)=>startLink(f,nm));
};
async function startLink(f,nm){
  const fm=isFrag();
  const job={id:track.id,duration:track.dur,fmt:f,norm:nm,frags:fm?frags.map(x=>{const r=check(x);return{a:r.a,b:r.b}}):null};
  busy=true;dlCtx={kind:"link"};lock(true);refresh();setCard("dl",{p:0,sub:fm&&job.frags.length>1?`fragmento 1 de ${job.frags.length}`:"descargando…"});
  await ready();
  if(!await api().download(job)){busy=false;dlCtx=null;lock(false);setCard("ready");refresh();toast("no se pudo empezar la descarga.");}
}
/* cambiar la carpeta YO-Tengo: se elige y después, ¿llevar lo que hay o dejarlo? */
$("chFolder").onclick=async()=>{
  await ready();let r=null;try{r=await api().base_pick();}catch(_){}
  if(!r)return;if(!r.ok){toast(r.msg);return;}
  const go=async mode=>{let x=null;try{x=await api().base_change(mode);}catch(_){}
    if(!x||!x.ok){toast((x&&x.msg)||"no se pudo cambiar la carpeta.");return;}
    $("folder").textContent=x.base;toast(mode==="move"?"llevando tus archivos a la carpeta nueva…":"listo: lo nuevo va a la carpeta nueva");invalidate();refreshHave();};
  menu($("chFolder"),[[null,`llevar lo que hay a ${r.path}`,()=>go("move")],[null,"dejarlo donde está (se sigue viendo)",()=>go("keep")]]);
};
$("upd").onclick=async()=>{const b=$("upd");b.disabled=true;b.textContent="buscando…";await ready();
  const r=await api().update();b.textContent="actualizar";b.disabled=false;toast(r.msg);};
$("wClose").onclick=()=>api().close();
/* ---------------------------------------------------------------- actualizaciones de la app (2.0.2)
   main.py busca la versión nueva en github, la baja y comprueba la firma; acá solo se muestra.
   franja: versión nueva → bajando (con avance) → lista para instalar; "ahora no" la calla hasta la siguiente, "luego" hasta que reabras. */
let upd={cur:"",v:null,phase:null,p:0,auto:true,banner:false},updHide=false;
function paintUpd(){
  const s=upd,again=s.v&&(!s.phase||s.phase==="fail");
  $("updCur").textContent=s.cur;
  $("updSt").textContent=s.phase==="get"?`bajando la ${s.v}… ${s.p}%`:s.phase==="ready"?`la ${s.v} está lista para instalar`:s.v?`la ${s.v} está disponible`:"";
  $("updChk").textContent=s.phase==="ready"?"instalar":again?"actualizar":s.phase==="get"?"bajando…":"buscar";
  $("updChk").disabled=s.phase==="get"||modGet();
  $("updAuto").setAttribute("aria-pressed",s.auto!==false);
  const bar=$("updBar"),L=(t,fn,m)=>{const b=el("button","lnk"+(m?" m":""),t);b.onclick=fn;return b;};
  /* sumar link usa la misma franja, y va primero */
  if(mod.phase){
    const g=mod.phase==="get",end=()=>modCall("mod_cancel");bar.hidden=false;
    icon($("updIc"),g?"down":mod.phase==="fail"?"x":"link");
    $("updT").textContent=g?"bajando link":mod.phase==="wait"?"link está listo: se instala cuando termine tu descarga":mod.phase==="install"?"instalando link… la app se vuelve a abrir sola":"no se pudo sumar link";
    $("updP").hidden=!g;$("updPi").style.width=`${mod.p||0}%`;$("updPn").textContent=`${mod.p||0}%`;
    $("updA").replaceChildren(...(mod.phase==="fail"?[L("reintentar",()=>modPut("link")),L("cerrar",end,1)]:mod.phase==="install"?[]:[L("cancelar",end,1)]));
    return;
  }
  bar.hidden=!(s.banner&&!updHide&&(s.v||s.phase));
  if(bar.hidden)return;
  let ic="up",t=`versión nueva: ${s.v}`,acts=[L("qué trae",updPage),L("actualizar",updGet),L("ahora no",()=>updCall("upd_skip"),1)];
  if(s.phase==="get"){ic="down";t=`bajando la ${s.v}`;acts=[L("cancelar",()=>updCall("upd_cancel"),1)];}
  else if(s.phase==="ready"){ic="check";t=`la ${s.v} está lista`;acts=[L("instalar ahora",updInstall),L("luego",()=>{updHide=true;paintUpd();},1)];}
  else if(s.phase==="fail"){ic="x";t="no se pudo actualizar";acts=[L("bajarla de la página",updPage),L("reintentar",updGet),L("cerrar",()=>updCall("upd_cancel"),1)];}
  icon($("updIc"),ic);$("updT").textContent=t;
  $("updP").hidden=s.phase!=="get";$("updPi").style.width=`${s.p||0}%`;$("updPn").textContent=`${s.p||0}%`;
  $("updA").replaceChildren(...acts);
}
async function updCall(fn){await ready();let r=null;try{r=await api()[fn]();}catch(_){}if(r&&r.cur)upd=r;paintUpd();return r;}
function updGet(){updHide=false;updCall("upd_get");}
async function updPage(){await ready();api().upd_page();}
async function updInstall(){
  await ready();let r=null;try{r=await api().upd_install();}catch(_){}
  if(r&&r.ok){$("updT").textContent="instalando… la app se vuelve a abrir sola";$("updA").replaceChildren();return;}
  toast((r&&r.msg)||"no se pudo actualizar.");upd.phase="fail";updHide=false;upd.banner=true;paintUpd();
}
$("updChk").onclick=async()=>{
  if(upd.phase==="ready"){updInstall();return;}
  if(upd.v&&(!upd.phase||upd.phase==="fail")){updGet();return;}
  const b=$("updChk");b.disabled=true;b.textContent="buscando…";
  const r=await updCall("upd_check");b.disabled=false;
  if(r){if(r.banner)updHide=false;toast(r.msg||"");}paintUpd();
};
$("updAuto").onclick=()=>{upd.auto=upd.auto===false;paintUpd();ready().then(()=>api().set_option("upd_auto",upd.auto));};
window.app.upd=s=>{if(s.phase&&s.phase!==upd.phase)updHide=false;upd=s;paintUpd();optSums();};
async function toBubble(){await ready();closePop();showOpts(false);await api().to_bubble();}
$("toBub").onclick=toBubble;
$("cDrag").innerHTML=GRIP;$("cDrag").addEventListener("pointerdown",e=>dragOut(e,"link"));
/* bordes de la ventana: al apretar, Python sigue el mouse y cambia el tamaño */
document.querySelectorAll(".grip").forEach(g=>g.addEventListener("pointerdown",async e=>{
  if(e.button!==0)return;e.preventDefault();closePop();
  await ready();try{await api().win_resize(g.dataset.e);}catch(_){}
}));

"use strict";
/* Pestaña sonidos: paquetes de Internet Archive y, con la clave de cada uno, sonidos sueltos de Freesound.
   Igual que en window.js: lo que viene de afuera se muestra con textContent; innerHTML solo con dibujos fijos. */
const sp=$("splayer");
const S_TYPES=["impactos","ambientes","whoosh","foley","interfaz","naturaleza","voces","notas sueltas","loops"];
const S_SRC=/^(https:\/\/(([a-z0-9-]+\.)*archive\.org|cdn\.freesound\.org|freesound\.org|lib\d+\.yotengo\.example)\/|http:\/\/127\.0\.0\.1:\d+\/[\w-]{32}\/\d+\/)/;
let sKind="",comOk=true,sFs=false,sItems=[],sView="hint",sBackTo="hint",sPack=null,sFavs=[],sNow=null,sNowRow=null;
let sSrc=["fs","ia"],sHome=null,sHomeItems=[];
const sFavKeys=new Set();
const sKey=x=>x.kind==="fs"?`fs/${x.id}`:`ia/${x.iid}/${x.key}`;

/* ---------------------------------------------------------------- arranque */
function sndInit(s){
  comOk=s.commercial!==false;sFs=!!s.fs;sSrc=Array.isArray(s.ssrc)&&s.ssrc.length?s.ssrc:["fs","ia"];
  $("sCom").setAttribute("aria-pressed",comOk);
  paintFs();paintChips();paintSrc();loadSndFavs();
}
/* la portada de sonidos se pide la primera vez que se abre la pestaña */
function sndShown(){if(sView==="hint"&&!sHome)renderSHome();}
/* algo cambió (fuente, uso comercial, clave): se vuelve a pedir lo que se está mirando */
function sRefresh(){sHome=null;if(sView==="results")sSearch();else if(sView==="hint"&&tab==="snd")renderSHome();}
const sndFavCount=()=>sFavs.length;
function paintFs(){
  $("fsOff").hidden=sFs;$("fsOn").hidden=!sFs;$("fsErr").hidden=true;
  if(sFs)$("fsOff").replaceChildren();else if(!$("fsOff").firstChild)$("fsOff").append(connCard());
  if(window.optSums)optSums();
}
async function loadSndFavs(){
  await ready();
  let r=[];try{r=await api().snd_favs();}catch(e){}
  sFavs=(r||[]).map(x=>Object.assign(x,x.kind==="fs"?{id:+x.id}:{iid:x.id}));
  sFavKeys.clear();sFavs.forEach(x=>sFavKeys.add(sKey(x)));
}

/* ---------------------------------------------------------------- buscar y filtrar */
function paintChips(){
  fhLabel($("sType"),`tipo: ${sKind||"todos"}`,!$("sChips").hidden);
  $("sType").setAttribute("aria-expanded",!$("sChips").hidden);
  $("sChips").replaceChildren(...["todos",...S_TYPES].map(k=>{
    const b=el("button",null,k);b.setAttribute("aria-pressed",(k==="todos"?"":k)===sKind);
    b.onclick=()=>{sKind=k==="todos"?"":k;$("sChips").hidden=true;paintChips();if($("sq").value.trim()||sKind)sSearch();};
    return b;}));
}
$("sType").onclick=()=>{$("sChips").hidden=!$("sChips").hidden;paintChips();};
/* fuente: dos casillas (al menos una marcada); la app recuerda la elección */
const SRC_INFO={fs:["freesound","sonidos sueltos: lo mejor para efectos"],ia:["internet archive","paquetes y grabaciones de campo"]};
function paintSrc(){
  const both=sSrc.length>1;
  fhLabel($("sSrc"),`fuente: ${both?"las dos":sSrc[0]==="fs"?"freesound":"archive"}`,false);
}
$("sSrc").onclick=()=>{
  const box=el("div","srcm");
  ["fs","ia"].forEach(k=>{
    const b=el("button"),i=el("i"),t=el("span",null,SRC_INFO[k][0]);t.append(el("small",null,SRC_INFO[k][1]));
    b.setAttribute("role","menuitemcheckbox");b.setAttribute("aria-checked",sSrc.includes(k));b.append(i,t);
    const paint=()=>{const on=sSrc.includes(k);b.setAttribute("aria-checked",on);i.innerHTML=on?IC.check:"";};paint();
    b.onclick=e=>{
      e.stopPropagation();
      const on=sSrc.includes(k);
      if(on&&sSrc.length===1){toast("dejá al menos una fuente marcada.");return;}
      sSrc=on?sSrc.filter(x=>x!==k):["fs","ia"].filter(x=>x===k||sSrc.includes(x));
      paint();paintSrc();ready().then(()=>api().set_option("ssrc",sSrc));sRefresh();
    };
    box.append(b);});
  openPop($("sSrc"),[box]);
};
$("sCom").onclick=$("sComLbl").onclick=()=>{
  comOk=!comOk;$("sCom").setAttribute("aria-pressed",comOk);ready().then(()=>api().set_option("commercial",comOk));
  toast(comOk?"solo lo que podés usar y editar en videos que monetizás (CC0, BY, BY-SA)":"se ven todas las licencias: fijate cada una");
  sRefresh();
};
$("sq").addEventListener("keydown",e=>{if(e.key==="Enter")sSearch();});
$("sqGo").onclick=sSearch;
function sMsg(t){$("slist").replaceChildren(el("div","hint",t));}
function sHead(on){$("sBack").hidden=!on;}
async function sSearch(){
  const q=$("sq").value.trim();
  if(!q&&!sKind){toast("escribí qué sonido buscás o elegí un tipo.");return;}
  sView="results";sHead(false);sMsg("buscando…");$("sqGo").disabled=true;
  await ready();
  let r;try{r=await api().snd_search(q,sKind,comOk);}catch(e){r={ok:false,error:"no se pudo buscar."};}
  $("sqGo").disabled=false;
  if(sView!=="results")return;
  if(!r.ok){sMsg(r.error);return;}
  sFs=!!r.fs;paintFs();
  if(r.fs_error)toast(r.fs_error);
  sItems=r.items.map(x=>x.kind==="fs"?Object.assign(x,{id:+x.id}):x);
  renderSResults();
}
function renderSResults(){
  const l=$("slist"),rows=sItems.map(x=>x.kind==="fs"?soundRow(x):packRow(x));
  const n=fsNotice();
  if(!rows.length&&!(n&&n.classList.contains("conn")))rows.push(el("div","hint",comOk?"no encontré sonidos libres para uso comercial con eso. probá otras palabras o apagá \"comercial\".":"no encontré sonidos con eso. probá otras palabras."));
  if(n)rows.unshift(n);
  l.replaceChildren(...rows);l.scrollTop=0;paintSNow();
}
/* freesound marcado y sin clave: si es la única fuente, los pasos ahí mismo; si no, un aviso que los abre */
function fsNotice(){
  if(sFs||!sSrc.includes("fs"))return null;
  if(sSrc.length===1)return connCard();
  const s=el("div","strip"),a=rich("button","lnk","conectar {chev}");
  s.append(el("span",null,"freesound no está conectado"),a);
  a.onclick=()=>{const c=connCard();s.replaceWith(c);c.querySelector("input").focus();};
  return s;
}
/* conectar freesound (2.1): arriba la clave; abajo cómo conseguirla en 3 pasos y un prompt para tu IA.
   Mientras la tarjeta se ve, la app mira el portapapeles: si copiaste la clave, la ofrece sola.
   La clave nunca pasa por la página: Python dice solo sus últimos 4 caracteres y conecta él mismo. */
function connCard(){
  const c=el("div","conn"),T=t=>document.createTextNode(t);
  const step=(n,...kids)=>{const s=el("div","st"),d=el("div");d.append(...kids);s.append(el("i",null,String(n)),d);return s;};
  const reg=rich("button","lnk","crear {ext}");reg.onclick=async()=>{await ready();api().fs_register();};
  const form=rich("button","lnk","abrir formulario {ext}");form.onclick=async()=>{await ready();api().fs_apply();};
  const cps=el("div","cps"),cN=el("button",null,"copiar nombre"),cD=el("button",null,"copiar descripción");
  const cp=async w=>{await ready();let ok=false;try{ok=await api().fs_copy(w);}catch(_){}
    toast(!ok?"no se pudo copiar.":w==="prompt"?"copiado: pegáselo a tu asistente de IA":`copiado: pegalo en "${w==="name"?"Name":"Description"}"`);};
  cN.onclick=()=>cp("name");cD.onclick=()=>cp("desc");cps.append(cN,cD);
  const found=el("div","found"),fTxt=el("div"),fGo=el("button","sb","conectar con esta clave"),fRow=el("div","row");
  found.hidden=true;fRow.append(fGo);found.append(fTxt,fRow);
  const row=el("div","row"),inp=el("input","in"),go=el("button","sb","conectar"),err=el("div","err");
  inp.type="password";inp.placeholder="pegá tu clave";inp.autocomplete="off";inp.spellcheck=false;go.disabled=true;err.hidden=true;
  inp.addEventListener("input",()=>{go.disabled=inp.value.trim().length<20;err.hidden=true;});
  inp.addEventListener("keydown",e=>{if(e.key==="Enter"&&!go.disabled)go.click();});
  const fail=m=>{err.textContent=m;err.hidden=false;};
  go.onclick=async()=>{
    go.disabled=true;go.textContent="probando…";
    const r=await fsConnect(inp.value.trim());
    go.textContent="conectar";
    if(r.ok)inp.value="";else{go.disabled=false;fail(r.msg);}
  };
  fGo.onclick=async()=>{
    fGo.disabled=true;fGo.textContent="probando…";await ready();
    let r;try{r=await api().fs_clip_connect();}catch(_){r={ok:false,msg:"no se pudo conectar."};}
    if(r.ok){sFs=true;paintFs();toast("freesound conectado: ya aparece en sonidos");sRefresh();return;}
    fGo.disabled=false;fGo.textContent="conectar con esta clave";fail(r.msg);
  };
  row.append(inp,go);
  const s3=el("div");s3.append(T("copiá la clave larga ("),el("b",null,"Client secret / Api key"),T(") y pegala arriba. si la copiás, la encuentro sola."));
  const ai=el("div","ai"),aiB=el("button",null,"copiar prompt");aiB.onclick=()=>cp("prompt");
  ai.append(el("span",null,"¿te ayuda tu IA? copiale este pedido y te guía paso a paso."),aiB);
  c.append(el("b",null,"conectá freesound"),row,found,err,
    el("div","how","cómo conseguir tu clave (gratis, 2 minutos):"),
    step(1,T("creá tu cuenta · "),reg),
    step(2,T("pedí tu clave · "),form,el("div",null,"completá con estos dos textos y dejá lo demás vacío:"),cps),
    step(3,s3),ai,
    el("small",null,"miro el portapapeles solo mientras esto está abierto y no guardo nada. tu clave queda cifrada en esta compu y solo viaja a freesound.org."));
  /* portapapeles: cada un segundo y medio, y al volver a la ventana; solo si la tarjeta se ve */
  let last="";
  const check=async()=>{
    if(!document.contains(c)||sFs){clearInterval(t);removeEventListener("focus",check);return;}
    if(!c.offsetParent||overlay())return;
    let r={};try{await ready();r=await api().fs_clip();}catch(_){}
    const k=r.kind==="key"?`k${r.tail}`:r.kind==="id"?"id":"";
    if(k===last)return;last=k;
    found.hidden=r.kind!=="key";
    if(r.kind==="key"){fTxt.replaceChildren(T("encontré una clave de freesound en el portapapeles: "),el("code",null,"••••••••"+r.tail));err.hidden=true;}
    else if(r.kind==="id")fail("eso que copiaste es el Client id (el corto). copiá el Client secret / Api key, el largo.");
  };
  const t=setInterval(check,1500);addEventListener("focus",check);setTimeout(check,300);
  return c;
}
/* portada: lo nuevo y lo más bajado de freesound, y los paquetes más bajados de internet archive */
async function renderSHome(){
  sView="hint";sHead(false);
  const l=$("slist");
  if(!sHome){
    sMsg("cargando…");await ready();
    try{sHome=await api().snd_home(comOk);}catch(e){sHome={ok:false};}
    if(sView!=="hint")return;
    if(sHome.fs_error)toast(sHome.fs_error);
  }
  const h=sHome,out=[],n=fsNotice(),fix=a=>(a||[]).map(x=>Object.assign(x,{id:+x.id}));
  if(n)out.push(n);
  const fsNew=fix(h.fs_new),fsTop=fix(h.fs_top);sHomeItems=[...fsNew,...fsTop];
  if(fsNew.length)out.push(secHead("lo nuevo en freesound",comOk?"uso comercial ok":""),...fsNew.map(soundRow));
  if(fsTop.length)out.push(secHead("lo más bajado en freesound"),...fsTop.map(soundRow));
  if((h.ia||[]).length)out.push(secHead("paquetes más bajados","internet archive"),...h.ia.map(packRow));
  if(!out.length)out.push(el("div","hint",h.ok===false?"no hay conexión. buscá un sonido cuando vuelva.":"buscá un sonido o elegí un tipo."));
  if(h.ok===false)sHome=null;
  l.replaceChildren(...out);l.scrollTop=0;paintSNow();
}

/* ---------------------------------------------------------------- filas */
const licShort=l=>(l||"").replace(/^CC /,"").replace(/ [\d.]+$/,"").replace("dominio público","dom. público");
const licFree=l=>/^(CC0|dominio público)$/.test(l||"");
function licBadge(l){const b=el("span","lic"+(licFree(l)?" free":""),licShort(l));b.title=l||"";return b}
/* paquete de Internet Archive: se abre como un disco */
function packRow(it){
  const b=el("div","it click"),disc=el("span","disc"),tx=el("div","tx"),sub=el("div","b");
  disc.innerHTML=DISC;
  /* el aviso va pegado a la licencia: al final del renglón se cortaba */
  sub.append(licBadge(it.lic));
  if(it.community||it.brand){sub.append(rich("span","warn",it.brand?"{warn} nombra una marca · ":"{warn} particular · "));
    b.title=it.brand?"el nombre menciona un estudio o una marca: puede estar subido sin permiso. revisalo antes de usarlo.":WARN_T;}
  else b.title=it.title;
  sub.append(document.createTextNode([it.creator,"archive · paquete"].filter(Boolean).join(" · ")));
  tx.append(el("div","a",it.title),sub);
  b.append(disc,tx,icon(el("span","go"),"chev"));
  b.onclick=()=>openPack(it);
  return b;
}
/* un sonido: ⠿ (si está bajado) · ▶ · nombre · ⊕ · ↓ · ⋯ */
function soundRow(x){
  const row=el("div","it"),fill=el("span","fill"),pl=icon(el("button","pl"),"play"),tx=el("div","tx"),sub=el("div","b");
  sub.append(licBadge(x.lic),document.createTextNode([x.dur?fmtDur(x.dur):"",x.creator].filter(Boolean).join(" · ")+" · "),el("span","src",x.kind==="fs"?"freesound":"archive"));
  tx.append(el("div","a",x.title),sub);
  const fv=sFavKeys.has(sKey(x));
  const fav=ib(fv?"added":"add",fv?"sacar de sonidos guardados":"guardar en sonidos guardados",b=>sFav(x,b),fv?"on":"");
  const get=el("button","get"+(x.have?" ok":""));icon(get,x.have?"have":"down");get.title=x.have?"ya está en la carpeta":"descargar";
  const more=ib("more","más opciones",b=>menu(b,[
    ["copy","copiar créditos",()=>copyCredits(x.kind==="fs"?`fs:${x.id}`:x.iid,x.kind==="fs"?null:x.key)],
    ["ext",x.kind==="fs"?"ver en freesound":"ver en internet archive",()=>x.kind==="fs"?api().fs_open(x.id):api().open_source(x.iid)]]));
  pl.title="escuchar";row.title=x.title;row.dataset.k=sKey(x);
  pl.onclick=()=>sPlay(x,row);
  get.onclick=e=>{e.stopPropagation();if(busy&&!get.classList.contains("ok"))return;
    const cr=licFree(x.lic)?"":` · licencia ${licShort(x.lic)}: nombrá a ${x.creator||"quien lo subió"} ({more} {chev} copiar créditos)`;
    const o=x.kind==="fs"?{only:["mp3"],note:"mp3 128 kbps: la mejor versión que freesound deja bajar sin iniciar sesión. va a tu biblioteca, en sonidos"+cr,have:x.have,folder:"snd"}
      :{lossless:!!x.lossless,ext:x.ext,mp3:x.mp3,have:x.have,folder:"snd",note:"va a tu biblioteca, en sonidos"+cr};
    dlMenu(get,o,(f,nm)=>sGrab(x,row,x.kind==="fs"?{source:"fs",id:x.id,norm:nm,stype:sKind}:{source:"ia",id:x.iid,key:x.key,fmt:f,norm:nm,snd:true,stype:sKind}));};
  row.append(fill,...(x.have?[sGrip(x)]:[]),pl,tx,fav,get,more);
  return row;
}
function fmtDur(d){return d<60?`${String(Math.round(d*10)/10).replace(".",",")} s`:fmt(d)}
function sGrip(x){
  const g=el("span","dg");g.innerHTML=GRIP;g.title="arrastralo a tu programa, al escritorio o a una carpeta";
  g.addEventListener("pointerdown",e=>dragOut(e,x.kind==="fs"?"fs":"ia",x.kind==="fs"?String(x.id):x.iid,x.kind==="fs"?null:x.key));
  return g;
}

/* ---------------------------------------------------------------- paquete y guardados */
async function openPack(it){
  sBackTo=sView;sView="pack";sPack=null;sHead(true);
  $("sName").textContent=it.title;$("sSub").replaceChildren(subLine([it.creator,it.lic],it.community));$("sTools").replaceChildren();
  sMsg("abriendo…");
  let r;try{r=await api().snd_pack(it.id);}catch(e){r={ok:false,error:"no se pudo abrir."};}
  if(sView!=="pack")return;
  if(!r.ok){sMsg(r.error);return;}
  sPack={id:it.id,title:r.title||it.title,creator:r.creator||it.creator,lic:r.lic,community:!!r.community,brand:!!r.brand,
    items:r.tracks.map(t=>({kind:"ia",iid:it.id,key:t.key,title:t.title,creator:t.artist||r.creator||"",lic:r.lic,dur:t.dur,
      preview:t.preview,preview2:t.preview2,have:t.have,lossless:t.lossless,ext:t.ext,mp3:t.mp3}))};
  renderPack();
}
function renderPack(){
  const p=sPack;if(!p)return;
  $("sName").textContent=p.title;
  const sub=subLine([p.creator,p.lic,`${p.items.length} ${p.items.length>1?"sonidos":"sonido"}`],p.community);
  if(p.brand){sub.append(document.createTextNode(" · "));sub.append(rich("span","warn","{warn} nombra un estudio o marca"));}
  $("sSub").replaceChildren(sub);
  $("sTools").replaceChildren(ib("more","más opciones",b=>menu(b,[
    ["copy","copiar créditos",()=>copyCredits(p.id)],["ext","ver en internet archive",()=>api().open_source(p.id)]])));
  const l=$("slist");l.replaceChildren(...p.items.map(soundRow));l.scrollTop=0;paintSNow();
}
async function openSndFavs(){
  showTab("snd");await loadSndFavs();
  if(sView!=="favs")sBackTo=sView==="pack"?"results":sView;
  sView="favs";renderSFavs();
}
function renderSFavs(){
  sHead(true);$("sName").textContent="sonidos guardados";$("sSub").replaceChildren(el("span",null,`${sFavs.length} ${sFavs.length===1?"sonido":"sonidos"}`));
  $("sTools").replaceChildren();
  const l=$("slist");
  l.replaceChildren(...(sFavs.length?sFavs.map(soundRow):[rich("div","hint","todavía no guardaste sonidos. tocá {add} en un sonido para guardarlo acá.")]));
  l.scrollTop=0;paintSNow();
}
$("sBackBtn").onclick=()=>{
  const to=sView==="pack"?sBackTo:sView==="favs"?sBackTo:"hint";
  sView=to==="pack"&&sPack?"pack":to==="results"&&sItems.length?"results":"hint";
  if(sView==="pack")renderPack();else if(sView==="results"){sHead(false);renderSResults();}
  else renderSHome();
};
async function sFav(x,b){
  const on=!sFavKeys.has(sKey(x));
  await ready();
  if(!await api().snd_fav(x.kind,x.kind==="fs"?String(x.id):x.iid,x.kind==="fs"?null:x.key,on)){toast("no se pudo guardar.");return;}
  await loadSndFavs();
  toast(on?"guardado en sonidos guardados":"sacado de sonidos guardados");
  if(sView==="favs")renderSFavs();else{icon(b,on?"added":"add");b.classList.toggle("on",on);b.title=on?"sacar de sonidos guardados":"guardar en sonidos guardados";}
  if(tab==="lib"&&window.lbSavedShown&&lbSavedShown())lbRender();
}

/* ---------------------------------------------------------------- escuchar: un sonido por vez, sin cola */
function sPlay(x,row){
  if(sNow===sKey(x)&&sp.getAttribute("src")){if(sp.paused)sp.play().catch(()=>{});else sp.pause();return;}
  if(!S_SRC.test(x.preview||"")){toast("este sonido no se puede escuchar.");return;}
  player.pause();lp.pause();
  sNow=sKey(x);sNowRow=row;sp.dataset.alt=x.preview2&&S_SRC.test(x.preview2)?x.preview2:"";
  sp.src=x.preview;sp.volume=.8;sp.play().catch(()=>{});paintSNow();
}
function sndToggle(){if(!sNow||!sp.getAttribute("src"))return;if(sp.paused){player.pause();lp.pause();sp.play().catch(()=>{});}else sp.pause();}
function sndStop(){if(!sp.paused)sp.pause();}
const SROWS="#slist .it[data-k],#llist .it[data-s]";
function paintSNow(){
  const on=!sp.paused;
  document.querySelectorAll(SROWS).forEach(r=>{
    const mine=r.dataset.k===sNow,pl=r.querySelector(".pl");
    r.classList.toggle("now",mine);icon(pl,mine&&on?"pause":"play");
    if(!mine)r.querySelector(".fill").style.width="0";
  });
}
function sProgress(){
  if(!sNow)return;const r=[...document.querySelectorAll(SROWS)].find(x=>x.dataset.k===sNow&&x.offsetParent);
  if(r&&sp.duration)r.querySelector(".fill").style.width=Math.min(100,sp.currentTime/sp.duration*100)+"%";
}
sp.addEventListener("timeupdate",sProgress);
sp.addEventListener("play",paintSNow);
sp.addEventListener("pause",paintSNow);
sp.addEventListener("ended",()=>{sp.currentTime=0;paintSNow();sProgress();});
sp.addEventListener("error",()=>{
  if(!sp.getAttribute("src"))return;
  const alt=sp.dataset.alt;if(alt){sp.dataset.alt="";sp.src=alt;sp.play().catch(()=>{});return;}
  toast("ese sonido no está disponible.");paintSNow();
});

/* ---------------------------------------------------------------- bajar */
async function sGrab(x,row,job){
  if(busy)return;
  busy=true;dlCtx={kind:"ia",snd:true,row,x};lock(true);
  const get=row.querySelector(".get");get.classList.remove("ok");get.textContent="0%";
  await ready();
  let r;try{r=await api().download(job);}catch(e){r=false;}
  if(r!==true){busy=false;dlCtx=null;lock(false);icon(get,x.have?"have":"down");if(x.have)get.classList.add("ok");
    toast(r==="nada"?"ya lo tenés en la carpeta.":"no se pudo empezar la descarga.");}
}
function sndEvent(name,d,c){
  const get=c.row.querySelector(".get");
  if(name==="progress")get.textContent=Math.floor(d.p)+"%";
  if(name==="done"){
    c.x.have=true;icon(get,"have");get.classList.add("ok");get.title="ya está en la carpeta";
    [...sItems,...sHomeItems,...(sPack?sPack.items:[]),...sFavs].forEach(y=>{if(sKey(y)===sKey(c.x))y.have=true;});
    if(!c.row.querySelector(".dg"))c.row.insertBefore(sGrip(c.x),c.row.querySelector(".pl"));
  }
  if(name==="error")icon(get,c.x.have?"have":"down");
}

/* ---------------------------------------------------------------- opciones: carpeta y clave de freesound */
/* conectar: desde opciones o desde la pestaña sonidos. la clave va directo a Python y no vuelve */
async function fsConnect(k){
  await ready();
  let r;try{r=await api().fs_connect(k);}catch(e){r={ok:false,msg:"no se pudo conectar."};}
  if(r.ok){sFs=true;paintFs();toast("freesound conectado: ya aparece en sonidos");sRefresh();}
  return r;
}
$("fsOut").onclick=async()=>{await ready();await api().fs_disconnect();sFs=false;$("fsOff").replaceChildren();paintFs();toast("freesound desconectado: la clave se borró de esta compu");sRefresh();};

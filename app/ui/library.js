"use strict";
/* Biblioteca: todo lo que tenés en la compu, ordenado. Música por artista y género; sonidos por tipo.
   Igual que en window.js: lo que viene de afuera (nombres, artistas) se muestra con textContent;
   innerHTML solo con los dibujos fijos. De la página a Python solo viajan números de archivo, nunca rutas. */
/* de dónde se escuchan tus archivos: en Windows, la carpeta virtual de la ventana; en Mac, el servidor de la app, solo en esta compu */
const LB_SRC=/^(https:\/\/lib\d+\.yotengo\.example\/|http:\/\/127\.0\.0\.1:\d+\/[\w-]{32}\/\d+\/)/;
const LB_NOART="sin artista",LB_NOTYPE="sin clasificar";
let lbKind="music",lbView="artists",lbSel=null,lbBackTo=null,lbData={music:null,snd:null},lbLoading=false,lbSavedAl=null;

/* ---------------------------------------------------------------- abrir y cargar */
function libOpen(kind){
  if(kind)lbKind=kind;
  showTab("lib");paintLbKind();
  if(!lbData[lbKind])lbLoad();else lbRender();
}
async function lbLoad(){
  const k=lbKind;lbLoading=true;
  if(!lbData[k])$("llist").replaceChildren(el("div","hint","cargando tu biblioteca…"));
  await ready();
  let r=null;try{r=await api().lib_list(k);}catch(e){}
  lbLoading=false;
  if(!r){if(!lbData[k])$("llist").replaceChildren(el("div","hint","no se pudo leer tu biblioteca."));return;}
  r.items=r.items.filter(x=>LB_SRC.test(x.url||""));
  lbData[k]=r;
  if(tab==="lib"&&lbKind===k)lbRender();
}
/* Python avisa cuando termina de leer las carpetas o después de sumar o mudar archivos */
app.libChanged=()=>{lbData={music:null,snd:null};if(tab==="lib")lbLoad();};
function paintLbKind(){
  $("lbMus").setAttribute("aria-pressed",lbKind==="music");$("lbSnd").setAttribute("aria-pressed",lbKind==="snd");
}
$("lbMus").onclick=()=>{if(lbKind==="music")return;lbKind="music";lbView="artists";lbSel=null;$("lbQ").value="";libOpen();};
$("lbSnd").onclick=()=>{if(lbKind==="snd")return;lbKind="snd";lbView="types";lbSel=null;$("lbQ").value="";libOpen();};
$("lbQ").addEventListener("input",()=>{lbRender();});
$("lbQ").addEventListener("keydown",e=>{if(e.key==="Escape"&&$("lbQ").value){e.stopPropagation();$("lbQ").value="";lbRender();}});

/* ---------------------------------------------------------------- datos */
const lbItems=()=>(lbData[lbKind]&&lbData[lbKind].items)||[];
const artistLabel=x=>x.artist||(x.link?"link":LB_NOART);
const artistKey=x=>artistLabel(x).toLowerCase();
const typeOf=x=>x.type||LB_NOTYPE;
const byText=(a,b)=>a.localeCompare(b,"es",{sensitivity:"base"});
function lbSort(xs){return xs.slice().sort((a,b)=>byText(artistLabel(a),artistLabel(b))||byText(a.album||"",b.album||"")||byText(a.title,b.title));}
function groups(xs,keyOf,labelOf){
  const m=new Map();
  xs.forEach(x=>{const k=keyOf(x);if(!m.has(k))m.set(k,{key:k,label:labelOf(x),items:[]});m.get(k).items.push(x);});
  return[...m.values()];
}
const plural=(n,a,b)=>`${n} ${n===1?a:b}`;
function topGenre(xs){const c={};xs.forEach(x=>{if(x.genre)c[x.genre]=(c[x.genre]||0)+1;});return Object.keys(c).sort((a,b)=>c[b]-c[a])[0]||"";}

/* ---------------------------------------------------------------- vistas */
function lbChips(){
  const views=lbKind==="music"?[["artists","artistas"],["genres","géneros"],["all","todo"],["saved","guardados"]]:[["types","tipos"],["all","todo"],["saved","guardados"]];
  const top=["artists","genres","all","types"].includes(lbView)?lbView:lbSavedShown()?"saved":lbBackTo||"";
  $("lbViews").replaceChildren(...views.map(([k,t])=>{
    const b=el("button",null,t);b.setAttribute("aria-pressed",top===k);
    b.onclick=()=>{if(k==="saved"){lbOpenSaved();return;}lbView=k;lbSel=null;$("lbQ").value="";lbRender();};
    return b;}));
}
function lbHead(name,sub,tools){
  $("lbHead").hidden=!name;if(!name)return;
  $("lbName").textContent=name;$("lbSub").replaceChildren(...(Array.isArray(sub)?sub:[document.createTextNode(sub||"")]));
  $("lbTools").replaceChildren(...(tools||[]));
}
$("lbBk").onclick=()=>{$("lbEdit").hidden=true;if(lbView==="savedAlbum"){lbView="saved";lbSavedAl=null;lbRender();return;}lbView=lbBackTo||(lbKind==="music"?"artists":"types");lbSel=null;lbBackTo=null;lbRender();};
function lbOpenView(v,sel){lbBackTo=["artists","genres","all","types"].includes(lbView)?lbView:lbBackTo;lbView=v;lbSel=sel;$("lbEdit").hidden=true;lbRender();}

function lbRender(){
  const d=lbData[lbKind],l=$("llist");
  lbChips();$("lbEdit").hidden=$("lbEdit").hidden||!["artist"].includes(lbView);
  if(lbSavedShown()&&!$("lbQ").value.trim()){lbSaved();lbPaint();return;}
  if(!d){lbHead(null);return;}
  const xs=lbItems(),q=$("lbQ").value.trim().toLowerCase();
  if(!xs.length&&!q){
    lbHead(null);
    const h=el("div","hint");
    h.append(document.createTextNode(lbKind==="music"?"todavía no hay música en tu biblioteca.":"todavía no hay sonidos en tu biblioteca."),el("br"),
      document.createTextNode("lo que bajes queda acá, ordenado solo."),el("br"),document.createTextNode("también podés arrastrar tus archivos a la ventana."));
    if(d.scanning)h.append(el("br"),document.createTextNode("(leyendo tus carpetas…)"));
    l.replaceChildren(h);return;
  }
  if(q){                                   // buscar en tu biblioteca: título, artista, disco, género o tipo
    const hit=xs.filter(x=>[x.title,x.artist,x.album,x.genre,x.type].some(v=>(v||"").toLowerCase().includes(q)));
    lbHead("buscar",plural(hit.length,"resultado","resultados"));
    const rows=lbKind==="music"?lbSort(hit).slice(0,400):hit.slice(0,400);
    l.replaceChildren(...(rows.length?lbRows(rows,`"${$("lbQ").value.trim()}"`):[el("div","hint","no encontré nada con eso en tu biblioteca.")]));
    l.scrollTop=0;lbPaint();return;
  }
  if(lbKind==="music")lbMusic(xs);else lbSounds(xs);
  lbPaint();
}
function lbMusic(xs){
  const l=$("llist");
  if(lbView==="artists"){
    lbHead(null);
    const gs=groups(xs,artistKey,artistLabel).sort((a,b)=>(a.key===LB_NOART)-(b.key===LB_NOART)||byText(a.label,b.label));
    l.replaceChildren(...gs.map(g=>{
      const b=el("div","it click"),tx=el("div","tx"),ia=(g.items.find(x=>x.ia)||{}).ia||"";
      const gen=topGenre(g.items);
      tx.append(el("div","a",g.label),el("div","b",g.key===LB_NOART?`${plural(g.items.length,"tema","temas")} · editá los datos`:[plural(g.items.length,"tema","temas"),gen].filter(Boolean).join(" · ")));
      b.append(coverEl(ia),tx,icon(el("span","go"),"chev"));b.title=g.label;
      b.onclick=()=>lbOpenView("artist",g.key);
      return b;}));
    l.scrollTop=0;return;
  }
  if(lbView==="genres"){
    lbHead(null);
    const gs=groups(xs.filter(x=>x.genre),x=>x.genre.toLowerCase(),x=>x.genre).sort((a,b)=>b.items.length-a.items.length||byText(a.label,b.label));
    const none=xs.filter(x=>!x.genre).length,box=el("div","tiles");
    gs.forEach(g=>box.append(lbTile(g.label,plural(g.items.length,"tema","temas"),()=>lbOpenView("genre",g.key))));
    if(none)box.append(lbTile("sin género",`${none} · asignar`,()=>lbOpenView("assign",null),true));
    l.replaceChildren(box);l.scrollTop=0;return;
  }
  if(lbView==="all"){
    lbHead(null);
    const rows=lbSort(xs);
    l.replaceChildren(...lbRows(rows.slice(0,400),"todo"),...(rows.length>400?[el("div","after",`se ven 400 de ${rows.length}: buscá para encontrar el resto.`)]:[]));
    l.scrollTop=0;return;
  }
  if(lbView==="artist"){
    const its=lbSort(xs.filter(x=>artistKey(x)===lbSel));
    if(!its.length){lbView=lbBackTo||"artists";lbRender();return;}
    const name=artistLabel(its[0]),gen=topGenre(its);
    const ed=el("button","lnk","editar datos");ed.onclick=()=>lbEditForm(its,{artist:true,genre:true});
    lbHead(name,[plural(its.length,"tema","temas"),gen].filter(Boolean).join(" · "),[ed,ib("playall","reproducir todo",()=>lbPlay(its,0,name))]);
    l.replaceChildren(...lbRows(its,name));l.scrollTop=0;return;
  }
  if(lbView==="genre"){
    const its=lbSort(xs.filter(x=>(x.genre||"").toLowerCase()===lbSel));
    if(!its.length){lbView="genres";lbRender();return;}
    lbHead(its[0].genre,plural(its.length,"tema","temas"),[ib("playall","reproducir todo",()=>lbPlay(its,0,its[0].genre))]);
    l.replaceChildren(...lbRows(its,its[0].genre));l.scrollTop=0;return;
  }
  if(lbView==="assign"){                   // sin género: un toque en el género y listo
    const its=lbSort(xs.filter(x=>!x.genre));
    if(!its.length){lbView="genres";lbRender();toast("listo: todos tienen género");return;}
    lbHead("sin género",`${plural(its.length,"tema","temas")} · tocá el género de cada uno`);
    const gl=(lbData.music&&lbData.music.genres)||[];
    l.replaceChildren(...its.slice(0,200).map(x=>lbPickRow(x,gl,g=>lbSet([x],{genre:g}),"tema")));l.scrollTop=0;return;
  }
}
function lbSounds(xs){
  const l=$("llist"),types=(lbData.snd&&lbData.snd.types)||[];
  if(lbView==="types"){
    lbHead(null);
    const box=el("div","tiles");
    types.forEach(t=>{const n=xs.filter(x=>x.type===t).length;box.append(lbTile(t,String(n),()=>lbOpenView("type",t),false,!n));});
    const none=xs.filter(x=>!x.type).length;
    if(none)box.append(lbTile(LB_NOTYPE,`${none} · clasificar`,()=>lbOpenView("classify",null),true));
    l.replaceChildren(box);l.scrollTop=0;return;
  }
  if(lbView==="all"){
    lbHead(null);
    const rows=xs.slice().sort((a,b)=>byText(typeOf(a),typeOf(b))||byText(a.title,b.title));
    l.replaceChildren(...lbRows(rows.slice(0,400)),...(rows.length>400?[el("div","after",`se ven 400 de ${rows.length}: buscá para encontrar el resto.`)]:[]));
    l.scrollTop=0;return;
  }
  if(lbView==="type"){
    const its=xs.filter(x=>x.type===lbSel).sort((a,b)=>byText(a.title,b.title));
    lbHead(lbSel,plural(its.length,"sonido","sonidos"));
    l.replaceChildren(...(its.length?lbRows(its):[el("div","hint","todavía no hay sonidos de este tipo.")]));l.scrollTop=0;return;
  }
  if(lbView==="classify"){                 // sin clasificar: un toque en el tipo y listo
    const its=xs.filter(x=>!x.type).sort((a,b)=>byText(a.title,b.title));
    if(!its.length){lbView="types";lbRender();toast("listo: todos tus sonidos tienen tipo");return;}
    lbHead(LB_NOTYPE,`${plural(its.length,"sonido","sonidos")} · tocá el tipo de cada uno`);
    l.replaceChildren(...its.slice(0,200).map(x=>lbPickRow(x,types,t=>lbSet([x],{type:t}),"sonido")));l.scrollTop=0;return;
  }
}
/* guardados (música: temas | discos; sonidos): las mismas filas que en música y sonidos, sin salir de la biblioteca */
function lbSavedShown(){return lbView==="saved"||lbView==="savedAlbum";}
function lbSavedTracks(){return lbSavedAl?lbSavedAl.tracks:[];}
async function lbOpenSaved(){
  lbView="saved";lbSel=null;lbBackTo=null;lbSavedAl=null;$("lbQ").value="";$("lbEdit").hidden=true;lbRender();
  if(lbKind==="music")await loadFavs();else await loadSndFavs();
  if(tab==="lib"&&lbView==="saved")lbRender();
}
async function lbOpenSavedAlbum(a){
  lbView="savedAlbum";lbSavedAl=null;lbChips();
  lbHead(a.title,"abriendo…");$("llist").replaceChildren(el("div","hint","abriendo…"));
  const al=await fetchAlbum(a);
  if(lbView!=="savedAlbum")return;
  if(!al){lbView="saved";lbRender();return;}
  lbSavedAl=al;lbRender();
}
function lbSaved(){
  const l=$("llist"),m=r=>{r.dataset.m="1";return r;};
  if(lbKind==="snd"){
    lbHead("guardados",plural(sFavs.length,"sonido","sonidos"));
    l.replaceChildren(...(sFavs.length?sFavs.map(x=>{const r=soundRow(x);r.dataset.s="1";return r;}):
      [rich("div","hint","todavía no guardaste sonidos. tocá {add} en un sonido para guardarlo acá.")]));
    return;
  }
  if(lbView==="savedAlbum"&&lbSavedAl){
    const al=lbSavedAl,af=favAlbums.has(al.id);
    lbHead(al.title,[subLine([al.creator,al.lic,plural(al.tracks.length,"tema","temas")],al.community)],[
      ib(af?"added":"add",af?"sacar el disco de tus favoritos":"agregar el disco a tus favoritos",()=>favAlbum(al),af?"on":""),
      ib("more","más opciones",b=>albumMore(al,b))]);
    l.replaceChildren(...al.tracks.map((t,n)=>m(trackRow(al,n))));
    return;
  }
  lbView="saved";
  const seg=el("span","seg"),bt=el("button",null,`temas ${favData.tracks.length}`),ba=el("button",null,`discos ${favData.albums.length}`);
  bt.setAttribute("aria-pressed",favKind==="tracks");ba.setAttribute("aria-pressed",favKind==="albums");
  bt.onclick=()=>{favKind="tracks";lbRender();};ba.onclick=()=>{favKind="albums";lbRender();};
  seg.append(bt,ba);
  lbHead("guardados",[seg],[ib("more","más opciones",favMore)]);
  if(favKind==="tracks"){
    const al=favAlbumObj();
    l.replaceChildren(...(al.tracks.length?al.tracks.map((t,n)=>m(trackRow(al,n))):[rich("div","hint","todavía no hay temas. tocá {add} en un tema para guardarlo acá.")]));
  }else{
    l.replaceChildren(...(favData.albums.length?favData.albums.map(a=>{
      const r=discRow(a,[ib("added","sacar el disco de tus favoritos",()=>favAlbum(a),"on"),
        ib("more","más opciones",async b=>{const al=await fetchAlbum(a);if(al)albumMore(al,b);})],favData.albums);
      r.onclick=e=>{if(!e.target.closest("button"))lbOpenSavedAlbum(a);};return r;}):
      [rich("div","hint","todavía no hay discos. tocá {add} arriba de un disco para guardarlo acá.")]));
  }
}
function lbTile(name,sub,fn,warn,dim){
  const b=el("button","tile"+(warn?" warn2":"")+(dim?" dim":""));b.append(el("b",null,name),el("small",null,sub));b.onclick=fn;return b;
}

/* ---------------------------------------------------------------- filas */
const lbTk=x=>`lib/${x.id}`;
function lbTrack(x){return{iid:"lib",key:x.id,title:x.title,artist:artistLabel(x)===LB_NOART?"":artistLabel(x),dur:x.dur,preview:x.url,lib:true,cover:x.ia||"",have:true};}
function lbRows(xs,ctxName){
  return xs.map((x,n)=>lbKind==="music"?lbMusicRow(xs,n,ctxName):lbSoundRow(x));
}
function lbGrip(x){
  const g=el("span","dg");g.innerHTML=GRIP;g.title="arrastralo a tu programa, al escritorio o a una carpeta";
  g.addEventListener("pointerdown",e=>dragOut(e,"lib",x.id));return g;
}
function lbMusicRow(xs,n,ctxName){
  const x=xs[n],row=el("div","it"),pl=icon(el("button","pl"),"play"),tx=el("div","tx");
  tx.append(el("div","a",x.title),el("div","b",[lbView==="artist"?(x.album||""):artistLabel(x),x.dur?fmt(x.dur):"",x.own?"tuyo":""].filter(Boolean).join(" · ")));
  pl.title="escuchar";row.title=x.title;row.dataset.k=lbTk(x);row.dataset.m="1";
  pl.onclick=()=>{if(now&&cur().lib&&cur().key===x.id)toggle();else lbPlay(xs,n,ctxName);};
  const more=ib("more","más opciones",b=>menu(b,[
    ["copy","editar datos",()=>lbEditForm([x],{artist:true,album:true,genre:true})],
    ["folder","mostrar en la carpeta",()=>api().lib_show(x.id)],
    ...(x.mine&&!x.artist&&!x.link?[["link","es de link",async()=>{if(await lbSet([x],{link:true}))toast("listo: está en tu carpeta link");}]]:[]),
    ...(x.ia?[["copy","copiar créditos",()=>copyCredits(x.ia,null)],["ext","ver en internet archive",()=>api().open_source(x.ia)]]:[])]));
  row.append(el("span","fill"),lbGrip(x),pl,tx,more);
  return row;
}
function lbSoundRow(x){
  const row=el("div","it"),pl=icon(el("button","pl"),"play"),tx=el("div","tx");
  tx.append(el("div","a",x.title),el("div","b",[lbView==="type"?"":typeOf(x),x.dur?fmtDur(x.dur):"",x.ext,x.own?"tuyo":""].filter(Boolean).join(" · ")));
  const s={kind:"lib",iid:"lib",key:x.id,preview:x.url,title:x.title};
  pl.title="escuchar";row.title=x.title;row.dataset.k=sKey(s);row.dataset.s="1";
  pl.onclick=()=>sPlay(s,row);
  const more=ib("more","más opciones",b=>menu(b,[
    ...((lbData.snd&&lbData.snd.types)||[]).filter(t=>t!==x.type).map(t=>[null,`tipo: ${t}`,()=>lbSet([x],{type:t})]),"-",
    ["folder","mostrar en la carpeta",()=>api().lib_show(x.id)]]));
  row.append(el("span","fill"),lbGrip(x),pl,tx,more);
  return row;
}
/* fila para clasificar: ▶ · nombre · botones de tipo (o de género) */
function lbPickRow(x,opts,fn,what){
  const w=el("div","it pick"),top=el("div","pt"),pl=icon(el("button","pl"),"play"),tx=el("div","tx"),ch=el("div","chips");
  tx.append(el("div","a",x.title),el("div","b",[x.dur?(what==="sonido"?fmtDur(x.dur):fmt(x.dur)):"",what==="tema"?artistLabel(x):x.ext,x.own?"tuyo":""].filter(Boolean).join(" · ")));
  if(what==="sonido"){const s={kind:"lib",iid:"lib",key:x.id,preview:x.url,title:x.title};w.dataset.k=sKey(s);w.dataset.s="1";pl.onclick=()=>sPlay(s,w);}
  else{w.dataset.k=lbTk(x);w.dataset.m="1";pl.onclick=()=>{if(now&&cur().lib&&cur().key===x.id)toggle();else lbPlay([x],0,"sin género");};}
  pl.title="escuchar";
  opts.forEach(o=>{const b=el("button",null,o);b.onclick=async()=>{ch.querySelectorAll("button").forEach(y=>y.disabled=true);
    if(await fn(o))w.remove();else ch.querySelectorAll("button").forEach(y=>y.disabled=false);};ch.append(b);});
  top.append(el("span","fill"),pl,tx);w.append(top,ch);
  return w;
}

/* ---------------------------------------------------------------- escuchar */
/* música: por el reproductor de siempre (con cola y seguir solo dentro de lo que estás mirando) */
function lbPlay(xs,n,name){
  const al={id:`lib:${lbKind}:${lbView}:${lbSel||""}`,title:name||"tu biblioteca",creator:"",lib:true,tracks:xs.map(lbTrack)};
  playAt(al,n);
}
function lbPaint(){paintNow();if(window.paintSNow)paintSNow();}
/* antes de mudar o etiquetar un archivo, la ventana lo suelta (si está sonando, Windows no deja tocarlo) */
function lbRelease(ids){
  const set=new Set(ids);
  [player,nextP].forEach(a=>{const k=(a.dataset.k||"");if(k.startsWith("lib/")&&set.has(k.slice(4))){a.pause();a.removeAttribute("src");a.dataset.k="";a.load();}});
  if(now&&cur().lib&&set.has(cur().key)){now=null;ctx=null;paintNow();syncBubble();}
  if(sNow&&[...set].some(i=>sNow===`ia/lib/${i}`)){sp.pause();sp.removeAttribute("src");sp.load();sNow=null;}
}

/* ---------------------------------------------------------------- editar datos */
async function lbSet(xs,data){
  lbRelease(xs.map(x=>x.id));
  await ready();
  let r;try{r=await api().lib_edit(xs.map(x=>x.id),data);}catch(e){r={ok:false,n:0};}
  if(r.busy)toast(r.busy>1?`${r.busy} archivos están abiertos en otro programa: cerralos y probá de nuevo.`:"el archivo está abierto en otro programa: cerralo y probá de nuevo.");
  else if(!r.ok)toast("no se pudo cambiar.");
  if(r.n){const d=lbData[lbKind];if(d)xs.forEach(x=>Object.assign(x,data));lbData={music:null,snd:null};lbLoad();}
  return !!r.n&&!r.busy&&!r.fail;
}
function lbEditForm(xs,f){
  const box=$("lbEdit"),x=xs[0],mine=xs.every(y=>y.mine);
  const inA=el("input","in"),inD=el("input","in"),sel=el("select","in");
  inA.value=x.artist||"";inA.placeholder=x.link?"link":LB_NOART;inD.value=x.album||"";inD.placeholder="sin disco";
  [inA,inD].forEach(i=>{i.autocomplete="off";i.spellcheck=false;i.maxLength=120;});
  const gl=[...new Set([...((lbData.music&&lbData.music.genres)||[]),...xs.map(y=>y.genre).filter(Boolean)])];
  const g0=xs.every(y=>y.genre===x.genre)?x.genre||"":"";
  [["","sin género"],...gl.map(g=>[g,g])].forEach(([v,t])=>{const o=el("option",null,t);o.value=v;if(v===g0)o.selected=true;sel.append(o);});
  const row=(lab,inp)=>{const r=el("label","edr");r.append(el("span",null,lab),inp);return r;};
  const go=el("button","sb","guardar"),no=el("button","lnk","cancelar");
  box.replaceChildren(el("b",null,xs.length>1?`editar datos · ${plural(xs.length,"tema","temas")}`:"editar datos"),
    ...(f.artist?[row("artista",inA)]:[]),...(f.album?[row("disco",inD)]:[]),...(f.genre?[row("género",sel)]:[]));
  const act=el("div","eda");act.append(no,go);box.append(act,
    el("small",null,mine?"se guarda también adentro del archivo y, si cambia el artista o el disco, se muda solo de carpeta.":"están fuera de tu carpeta YO-Tengo: solo cambia lo que ves en la app."));
  box.hidden=false;inA.focus();
  no.onclick=()=>{box.hidden=true;};
  go.onclick=async()=>{
    const data={};
    if(f.artist&&inA.value.trim()!==(x.artist||""))data.artist=inA.value.trim();
    if(f.album&&inD.value.trim()!==(x.album||""))data.album=inD.value.trim();
    if(f.genre&&sel.value!==g0)data.genre=sel.value;
    if(!Object.keys(data).length){box.hidden=true;return;}
    go.disabled=true;go.textContent="guardando…";
    const ok=await lbSet(xs,data);
    go.disabled=false;go.textContent="guardar";
    if(ok){box.hidden=true;toast("guardado");if(lbView==="artist"&&data.artist!==undefined)lbSel=(data.artist||(x.link?"link":LB_NOART)).toLowerCase();}
  };
  [inA,inD].forEach(i=>i.addEventListener("keydown",e=>{if(e.key==="Enter")go.click();}));
}

/* ---------------------------------------------------------------- sumar archivos tuyos */
/* sumar (2.1): archivos (se copian o mueven a tu carpeta YO-Tengo, ordenados) o vincular una carpeta (queda donde está) */
$("lbAdd").onclick=()=>menu($("lbAdd"),[
  ["plus","sumar archivos",lbAddFiles,{sub:"se copian a tu carpeta y se ordenan"}],
  ["folder","vincular una carpeta",()=>linkFolder(lbKind),{sub:"queda donde está, solo se lee"}]]);
async function lbAddFiles(){
  await ready();
  let r;try{r=await api().lib_add_pick();}catch(e){r=null;}
  if(r&&r.n)sumarAsk(r);
}
/* soltar archivos sobre la ventana: se pasan los archivos a Windows y Python lee sus rutas */
let dropDepth=0;
const hasFiles=e=>e.dataTransfer&&[...(e.dataTransfer.types||[])].includes("Files");
document.addEventListener("dragenter",e=>{if(!hasFiles(e)||overlay()||busy)return;dropDepth++;$("dropZone").hidden=false;});
document.addEventListener("dragleave",e=>{if(!hasFiles(e))return;dropDepth=Math.max(0,dropDepth-1);if(!dropDepth)$("dropZone").hidden=true;});
async function filesDropped(e){
  dropDepth=0;$("dropZone").hidden=true;
  if(overlay()||busy)return;
  const fl=e.dataTransfer.files;if(!fl||!fl.length)return;
  try{window.chrome.webview.postMessageWithAdditionalObjects("YTSumar",fl);}catch(_){toast("no se pudieron leer esos archivos.");return;}
  await ready();
  let r;try{r=await api().lib_add_drop();}catch(_){r=null;}
  if(!r||!r.n){toast("no encontré audios para sumar (mp3, wav, flac, ogg, m4a, aiff).");return;}
  sumarAsk(r);
}
function sumarAsk(r){
  let kind=r.guess==="snd"?"snd":"music",mode="copy";
  $("addT").textContent=`sumar ${plural(r.n,"archivo","archivos")}`;
  $("addNames").textContent=r.names.join(" · ")+(r.n>r.names.length?` y ${r.n-r.names.length} más`:"");
  const paint=()=>{
    $("addMus").setAttribute("aria-pressed",kind==="music");$("addSnd").setAttribute("aria-pressed",kind==="snd");
    $("addCopy").setAttribute("aria-pressed",mode==="copy");$("addMove").setAttribute("aria-pressed",mode==="move");
    $("addNote").textContent=(mode==="copy"?"se copian a tu carpeta YO-Tengo; los originales no se tocan.":"se mueven a tu carpeta YO-Tengo: dejan de estar donde estaban.")+
      (kind==="snd"?" el tipo lo adivino por el nombre; lo que no sepa queda en \"sin clasificar\".":" se ordenan por artista y disco (si el archivo lo dice).");
  };
  $("addMus").onclick=()=>{kind="music";paint();};$("addSnd").onclick=()=>{kind="snd";paint();};
  $("addCopy").onclick=()=>{mode="copy";paint();};$("addMove").onclick=()=>{mode="move";paint();};
  $("addNo").onclick=()=>{$("addQ").hidden=true;};
  $("addGo").onclick=async()=>{
    $("addQ").hidden=true;await ready();
    let ok=false;try{ok=await api().lib_add(r.token,kind,mode);}catch(_){}
    if(!ok){toast("no se pudo sumar. probá de nuevo.");return;}
    lbKind=kind;libOpen(kind);lbStat("sumando…",0);
  };
  paint();$("addQ").hidden=false;
}
/* avance de sumar o de mudar carpetas (lo avisa Python) */
function lbStat(text,p,acts){
  const s=$("lbStat");s.hidden=false;s.querySelector("span").textContent=text;s.querySelector("i").style.width=p+"%";
  $("lbStatActs").replaceChildren(...(acts||[]));
}
app.libMove=d=>{
  if(!d.done){lbStat(`${d.label} · ${d.k+1} de ${d.n}`,d.n?(d.k/d.n*100):0);return;}
  if(d.id){                                             // mudanza: llega también al recargar la ventana; se avisa una vez
    try{if(sessionStorage.lbMove===String(d.id))return;sessionStorage.lbMove=String(d.id);}catch(_){}
  }
  let msg;
  if(d.label==="sumando"){
    msg=d.n?`listo: ${plural(d.n,d.kind==="snd"?"sonido":"tema",d.kind==="snd"?"sonidos":"temas")} en tu biblioteca`:"no se sumó nada";
    if(d.same)msg+=` · ${d.same} ya estaban`;
    if(d.uncl)msg+=` · ${d.uncl} sin clasificar`;
  }else msg=d.n?`listo: ${plural(d.n,"archivo","archivos")} ordenados en tu carpeta YO-Tengo`:"listo";
  if(d.failed)msg+=` · ${d.failed} no se pudieron`;
  const acts=[];
  if(d.uncl){const a=el("button","lnk","clasificar");a.onclick=()=>{lbKind="snd";lbView="classify";lbSel=null;lbBackTo="types";libOpen("snd");};acts.push(a);}
  if(d.copied){const a=el("button","lnk","borrar originales");a.title="manda a la Papelera de reciclaje los archivos que copiaste (se pueden recuperar)";
    a.onclick=async()=>{a.disabled=true;let r=null;try{r=await api().lib_trash();}catch(_){}
      toast(r&&r.n?`${plural(r.n,"original","originales")} a la Papelera de reciclaje`:"no se borró nada.");a.remove();};acts.push(a);}
  lbStat(msg,100,acts);toast(msg);
  clearTimeout(lbStat._t);if(!acts.length)lbStat._t=setTimeout(()=>{$("lbStat").hidden=true;},8000);
  app.libChanged();
};
/* al arrancar (o al recargarse la ventana): si había una mudanza en curso o recién terminada, se avisa */
function lbInit(s){
  if(s.moving)lbStat("ordenando tus archivos…",0);
  if(s.move_done)setTimeout(()=>app.libMove(s.move_done),600);
}

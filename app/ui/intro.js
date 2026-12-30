"use strict";
/* 2.1 · pantallas de inicio animadas: la licencia (los ítems caen y se apilan) y el logo que se arma solo.
   Todo es dibujo: nada de esto se guarda ni usa internet. Tocar la animación la salta; con "reducir
   animaciones" de Windows se ve directo el final. Usa $, el, IC, S, L3, api y ready de window.js. */

const RM=()=>matchMedia("(prefers-reduced-motion: reduce)").matches||document.documentElement.dataset.rm==="1";
const c01=t=>t<0?0:t>1?1:t;
const seg=(t,a,b)=>c01((t-a)/(b-a));
const eo=t=>1-(1-t)**3, ei=t=>t*t, eio=t=>t<.5?4*t*t*t:1-(-2*t+2)**3/2;

/* ------------------------------------------------------------ el logo, por partes
   La mano es un arco alrededor del punto (centro 11.5,15; radio 5.28), igual que en L3; las ondas son arcos
   del mismo centro. Al terminar se pone L3 tal cual, así el último cuadro es exactamente el logo. */
const LR=5.28,LA0=Math.atan2(10.04-15,9.69-11.5),LA1=Math.atan2(17.23-15,6.71-11.5)+2*Math.PI;
function arcD(a0,a1){
  const p=a=>`${(11.5+LR*Math.cos(a)).toFixed(2)} ${(15+LR*Math.sin(a)).toFixed(2)}`;
  return `M${p(a0)}A${LR} ${LR} 0 ${a1-a0>Math.PI?1:0} 1 ${p(a1)}`;
}
function logoParts(host){
  host.innerHTML=`<svg viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" style="overflow:visible">`+
    `<g class="w2" opacity="0"><path d="M20.55 4.21A14.08 14.08 0 0 1 19.58 26.53" stroke-width="1.8" opacity=".32"/></g>`+
    `<g class="w1" opacity="0"><path d="M17.72 7.58A9.68 9.68 0 0 1 17.05 22.93" stroke-width="2.5" opacity=".6"/></g>`+
    `<path class="h" stroke-width="3.2" opacity="0"/><circle class="d" cx="11.5" cy="15" r="2.1" fill="#ff3b30" stroke="none"/></svg>`;
  const q=s=>host.querySelector(s);
  return{w1:q(".w1"),w2:q(".w2"),h:q(".h"),d:q(".d")};
}
/* larga (qué es YO-Tengo): cae desde arriba de la pantalla y rebota dos veces; corta (licencia): un salto chico */
const LOGO_FULL={T1:560,rest:[.26,.07],hS:1500,hD:950,w1:2450,w2:2560,pulses:[2950,3210],end:3450};
const LOGO_SHORT={T1:450,rest:[.18],hS:570,hD:975,w1:1470,w2:1590,pulses:[2025],end:2340};
/* corre el logo en host; drop: cuánto cae el punto, en unidades del dibujo (32 = todo el alto) */
function logoRun(host,cfg,drop,onEnd){
  const P=logoParts(host);
  /* tiempos de cada rebote: cae en T1; cada rebote dura lo que tarda en subir y bajar a su altura */
  const hops=[];let t0=cfg.T1;cfg.rest.forEach(k=>{const D=2*cfg.T1*Math.sqrt(k);hops.push({s:t0,D,k});t0+=D;});
  const impacts=[cfg.T1,...hops.map(h=>h.s+h.D)];
  let raf=0,start=0,done=false;
  function frame(t){
    /* el punto: parábolas; se estira mientras va rápido y se aplasta al tocar (apoyado en su base) */
    let y=0,v=0;
    if(t<cfg.T1){const u=t/cfg.T1;y=-drop*(1-u*u);v=u;}
    else{const h=hops.find(h=>t<h.s+h.D);if(h){const u=(t-h.s)/h.D;y=-drop*h.k*4*u*(1-u);v=Math.abs(1-2*u)*Math.sqrt(h.k);}}
    let sx=1/(1+.22*v),sy=1+.4*v;
    impacts.forEach((ti,i)=>{const d=Math.abs(t-ti),f=d<80?(1-d/80)*[1,.55,.25][Math.min(i,2)]:0;if(f>0){sy=1-.42*f;sx=1+.38*f;}});
    P.d.setAttribute("transform",`translate(0 ${y.toFixed(2)}) translate(11.5 17.1) scale(${sx.toFixed(3)} ${sy.toFixed(3)}) translate(-11.5 -17.1)`);
    /* la mano: aparece girada ~110° y corrida, gira sobre el centro del punto hasta envolverlo;
       la punta de arriba se alarga a mitad de camino y vuelve */
    const p=seg(t,cfg.hS,cfg.hS+cfg.hD),e=eio(p),k=1-e;
    P.h.setAttribute("opacity",eo(seg(t,cfg.hS,cfg.hS+300)).toFixed(3));
    P.h.setAttribute("d",arcD(LA0-.5*Math.sin(Math.PI*p),LA1));
    P.h.setAttribute("transform",`translate(${(6*k).toFixed(2)} ${(-3.5*k).toFixed(2)}) rotate(${(110*k).toFixed(1)} 11.5 15)`);
    /* las ondas salen del punto y laten (tac tac) */
    let pulse=1;cfg.pulses.forEach(ps=>{const u=seg(t,ps,ps+170);if(u>0&&u<1)pulse=1+.09*Math.sin(Math.PI*u);});
    [[P.w1,cfg.w1],[P.w2,cfg.w2]].forEach(([g,ws])=>{const u=eo(seg(t,ws,ws+280));
      g.setAttribute("opacity",u.toFixed(3));
      g.setAttribute("transform",`translate(11.5 15) scale(${((.55+.45*u)*pulse).toFixed(3)}) translate(-11.5 -15)`);});
  }
  function finish(){if(done)return;done=true;cancelAnimationFrame(raf);host.innerHTML=L3;if(onEnd)onEnd();}
  function tick(now){if(done)return;if(!start)start=now;const t=now-start;if(t>=cfg.end){finish();return;}frame(t);raf=requestAnimationFrame(tick);}
  frame(0);raf=requestAnimationFrame(tick);
  return{skip:finish,stop(){done=true;cancelAnimationFrame(raf);}};
}

/* ------------------------------------------------------------ pantalla 1: la licencia
   Cada ítem cae girando; en el medio va en cámara lenta, derecho, con su título y su frase; después cae
   a su lugar en la fila de abajo (el ancho de "empezar" y unos px más). */
const LIC_IC={
  /* mano abierta, palma arriba, que sostiene algo: gratis (un corazón), código abierto (</>), tu propio material (un disco) */
  free:S('<path d="M12 11.6s-3.9-2.2-3.9-5A2.1 2.1 0 0 1 12 5.4a2.1 2.1 0 0 1 3.9 1.2c0 2.8-3.9 5-3.9 5z"/><path d="M3 14v7M3 15h3.2l2.3 1.3h3.7a1.4 1.4 0 0 1 0 2.8H9.4"/><path d="M3 20.3h9.6l6.9-3.6a1.4 1.4 0 0 0-1.3-2.5l-4.4 2.2"/>'),
  open:S('<path d="M9.6 4.6 7.2 7.8l2.4 3.2M14.4 4.6l2.4 3.2-2.4 3.2M12.9 4.2l-1.8 7.2"/><path d="M3 14v7M3 15h3.2l2.3 1.3h3.7a1.4 1.4 0 0 1 0 2.8H9.4"/><path d="M3 20.3h9.6l6.9-3.6a1.4 1.4 0 0 0-1.3-2.5l-4.4 2.2"/>'),
  own:S('<circle cx="12" cy="8.2" r="3.6"/><circle cx="12" cy="8.2" r="1.1" fill="#ff3b30" stroke="none"/><path d="M3 14v7M3 15h3.2l2.3 1.3h3.7a1.4 1.4 0 0 1 0 2.8H9.4"/><path d="M3 20.3h9.6l6.9-3.6a1.4 1.4 0 0 0-1.3-2.5l-4.4 2.2"/>')
};
const LIC_ITEMS=[
  ["free","gratis","sin pagos ni membresías"],
  ["open","código abierto","podés usarla y modificarla · GPL v3"],
  ["cc","licencias libres","música y sonidos creative commons o de dominio público"],
  ["check","hacete cargo","respetá la licencia de cada obra"],
  ["own","tu propio material","lo que ya tengas"],
  ["home","local","todo queda en tu compu"],
  ["nolink","independiente","sin relación con ninguna empresa"]
];
/* tiempos (ms): cada ítem arranca 2050 después del anterior; título y frase se ven ~1.7 s */
const LI={gap:2050,fall:420,slow:1900,drop:460,land:200,capIn:520,capOut:2220};
let lic=null;   // la animación en curso (o null)
let licText=null;
function licItems(){
  return LIC_ITEMS.map(([ic,t,x],i)=>{const e=el("span","lico");e.innerHTML=LIC_IC[ic]||IC[ic];e.title=`${t}: ${x}`;e.setAttribute("aria-label",e.title);e.dataset.i=i;return e;});
}
async function licLoad(){
  if(licText===null){licText="";try{await ready();licText=await api().license_text()||"";}catch(_){}}
  /* los títulos ("1. SOFTWARE LIBRE…") en negrita, los ítems con guion con sangría; todo como texto */
  $("lcText").replaceChildren(...licText.split("\n").filter(l=>!/^=+$/.test(l)).map(l=>el("div",/^\d+\. /.test(l)?"h":/^- /.test(l)?"li":null,l)));
}
function licStart(){
  licStop();
  const st=$("lcStage"),items=licItems(),n=items.length;
  $("lcPile").replaceChildren();$("lcText").hidden=true;$("lcSlot").classList.remove("on");$("lcSlot").replaceChildren();
  $("lcLogo").hidden=true;$("lcSkip").hidden=false;st.classList.remove("end");$("lcWord").style.cssText="opacity:0";
  items.forEach(e=>st.append(e));
  const s={items,raf:0,start:0,logo:null,timers:[],done:false};lic=s;
  licLoad();
  if(RM()){licFinal();return;}
  const T=i=>i*LI.gap, Tw=T(n-1)+LI.fall+LI.slow+LI.drop+LI.land+150;
  const cap=$("lcCap"),word=$("lcWord");
  const words=[["free","música"],["snd","sonidos"]].filter(([k])=>hasMod(k)).map(([,w],i)=>[w,Tw+1050*i]);   // según los módulos
  function frame(t){
    const W=st.clientWidth,H=st.clientHeight,cx=W/2-12,zone=Math.max(40,H*.36),floor=H-24;
    let capI=-1,capO=0;
    items.forEach((e,i)=>{
      const u=t-T(i);
      if(u<0){e.style.opacity="0";return;}
      e.style.opacity="1";
      /* lugar final: centros repartidos como en la fila (space-around), ancho del escenario + 12 */
      const slot=-6+(W+12)*(i+.5)/n-12,dir=i%2?-1:1;
      let x=cx,y,r,k=1;
      const a=LI.fall,b=a+LI.slow,c=b+LI.drop;
      if(u<a){const p=eo(u/a);y=-30+(zone-14+30)*p;r=dir*(1-p)*450;k=1+.4*p;}
      else if(u<b){const p=(u-a)/LI.slow;y=zone-14+28*p;r=dir*6*Math.sin(p*Math.PI*2);k=1.4;}
      else if(u<c){const p=(u-b)/LI.drop;y=zone+14+(floor-zone-14)*ei(p);x=cx+(slot-cx)*eio(p);r=dir*360*ei(p);k=1.4-.4*eio(p);}
      else{const p=c01((u-c)/LI.land);y=floor-6*Math.sin(Math.PI*p);x=slot;r=0;}
      e.style.transform=`translate(${x.toFixed(1)}px,${y.toFixed(1)}px) rotate(${r.toFixed(1)}deg) scale(${k.toFixed(3)})`;
      if(u>=LI.capIn-140&&u<LI.capOut+260){capI=i;capO=Math.min(c01((u-LI.capIn+140)/200),c01((LI.capOut+260-u)/220));}
    });
    if(capI>=0){const [,tt,xx]=LIC_ITEMS[capI];if(cap.dataset.i!==String(capI)){cap.dataset.i=capI;cap.firstChild.textContent=tt;cap.lastChild.textContent=xx;}
      cap.style.top=(zone+48)+"px";}
    cap.style.opacity=capI>=0?capO.toFixed(3):"0";
    /* después: "música" aparece y se va, "sonidos" aparece y se va */
    const wd=words.find(([,w0])=>t>=w0&&t<w0+1000);
    if(wd){const v=t-wd[1];if(word.textContent!==wd[0])word.textContent=wd[0];word.style.opacity=Math.min(c01(v/250),c01((1000-v)/250)).toFixed(3);}
    else word.style.opacity="0";
    return t>=Tw+1050*words.length;
  }
  function tick(now){
    if(s.done)return;if(!s.start)s.start=now;
    if(frame(now-s.start)){licLogo();return;}
    s.raf=requestAnimationFrame(tick);
  }
  s.frame=frame;s.raf=requestAnimationFrame(tick);
}
/* el logo corto en el centro del escenario; abajo aparece "YO-Tengo" un momento; después sube solo el logo
   al lado del título y aparece la licencia */
function licLogo(){
  const s=lic;if(!s||s.done)return;
  const scr=$("terms").getBoundingClientRect(),st=$("lcStage").getBoundingClientRect(),lg=$("lcLogo"),Z=64;
  const x0=st.left-scr.left+st.width/2-Z/2,y0=st.top-scr.top+Math.max(10,(st.height-24)*.42-Z/2);
  Object.assign(lg.style,{left:x0+"px",top:y0+"px",width:Z+"px",height:Z+"px"});lg.hidden=false;
  s.logo=logoRun(lg,LOGO_SHORT,7,()=>{
    if(s.done)return;
    const w=$("lcWord");w.textContent="YO-Tengo";
    Object.assign(w.style,{top:(y0-(st.top-scr.top)+Z+6)+"px",fontSize:"19px",transition:"opacity .3s"});
    w.style.opacity="1";
    s.timers.push(setTimeout(()=>{
      if(s.done)return;
      w.style.opacity="0";
      const sl=$("lcSlot");sl.classList.add("on");
      /* el lugar del título se abre en .3s: se mide al final, cuando ya tiene su ancho */
      s.timers.push(setTimeout(()=>{
        if(s.done)return;
        const r=sl.getBoundingClientRect(),x1=r.left-scr.left,y1=r.top-scr.top,z1=r.height||22,t0=performance.now();
        (function mv(now){
          if(s.done)return;
          const p=eio(c01((now-t0)/550));
          Object.assign(lg.style,{left:(x0+(x1-x0)*p)+"px",top:(y0+(y1-y0)*p)+"px",width:(Z+(z1-Z)*p)+"px",height:(Z+(z1-Z)*p)+"px"});
          if(p<1){s.raf=requestAnimationFrame(mv);return;}
          licFinal();
        })(t0);
      },320));
    },1200));
  });
}
/* el final: fila de íconos, logo junto al título, licencia completa con scroll */
function licFinal(){
  const s=lic;if(!s||s.done)return;
  s.done=true;cancelAnimationFrame(s.raf);s.timers.forEach(clearTimeout);if(s.logo)s.logo.stop();
  s.items.forEach(e=>{e.style.transform="";e.style.opacity="";});
  $("lcPile").replaceChildren(...s.items);
  $("lcCap").style.opacity="0";$("lcWord").style.cssText="opacity:0";$("lcLogo").hidden=true;
  const sl=$("lcSlot");sl.innerHTML=L3;sl.classList.add("on");
  $("lcText").hidden=false;$("lcSkip").hidden=true;$("lcStage").classList.add("end");
}
function licStop(){
  if(!lic)return;
  const s=lic;s.done=true;cancelAnimationFrame(s.raf);s.timers.forEach(clearTimeout);if(s.logo)s.logo.stop();
  s.items.forEach(e=>e.remove());lic=null;
}
$("lcSkip").onclick=e=>{e.stopPropagation();licFinal();};
$("lcStage").onclick=()=>{if(lic&&!lic.done)licFinal();};

/* ------------------------------------------------------------ pantalla 4: qué es YO-Tengo */
let wi=null;
function wiStart(){
  wiStop();
  const host=$("wiLogo"),st=$("wiStage"),txs=[...document.querySelectorAll(".wtxs>*")];
  const s={timers:[],logo:null,done:false};wi=s;
  txs.forEach(x=>x.classList.remove("on"));st.classList.remove("end");
  const end=()=>{s.done=true;host.innerHTML=L3;st.classList.add("end");txs.forEach(x=>x.classList.add("on"));};
  if(RM()){end();return;}
  /* el punto cae desde arriba de la pantalla: la distancia, en unidades del dibujo */
  const scr=$("whatIs").getBoundingClientRect(),r=host.getBoundingClientRect(),u=r.height/32;
  const drop=Math.max(8,(r.top-scr.top+15*u-12)/u);
  s.logo=logoRun(host,LOGO_FULL,drop,()=>{
    st.classList.add("end");
    txs.forEach((x,i)=>s.timers.push(setTimeout(()=>x.classList.add("on"),80+i*420)));
    s.timers.push(setTimeout(()=>{s.done=true;},80+txs.length*420));
  });
  s.skip=()=>{s.timers.forEach(clearTimeout);if(s.logo)s.logo.stop();end();};
}
function wiStop(){if(!wi)return;wi.timers.forEach(clearTimeout);if(wi.logo)wi.logo.stop();wi=null;}
$("wiLogo").innerHTML=L3;
$("wiStage").onclick=()=>{if(wi&&!wi.done)wi.skip();};

/* se prenden cuando su pantalla aparece y se cortan cuando se va (flow() de window.js llama acá) */
function introSync(){
  const t=!$("terms").hidden,w=!$("whatIs").hidden;
  if(t&&!lic)licStart();else if(!t&&lic)licStop();
  if(w&&!wi)wiStart();else if(!w&&wi)wiStop();
}
introSync();

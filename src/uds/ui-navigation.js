/* UDS 2.4: stable draggable selectors, directional motion and swipeable pagers.
   Pointer gestures commit only on release; normal clicks and keyboard remain available. */
(function(g){"use strict";
const U=g.AvanishUI;
const reduced=()=>document.documentElement.dataset.motion==="reduced"||!!g.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
const installed=new WeakMap();
function selector(host,{axis="x",items=()=>Array.from(host.children).filter(n=>n.tagName==="BUTTON"),selected=b=>b.classList.contains("active")||b.getAttribute("aria-selected")==="true"||b.getAttribute("aria-pressed")==="true",choose=b=>b.click()}={}){
 if(installed.has(host)){const old=installed.get(host);old.refresh();return old}
 const marker=document.createElement("i");marker.className="uds-selector";marker.setAttribute("aria-hidden","true");host.prepend(marker);
 host.classList.add("uds-selectable");host.dataset.axis=axis;
 // Android WebView can transfer implicit pointer capture from an SVG/button
 // to its parent, emitting a bubbling lostpointercapture. Horizontal touch
 // gestures use the original touch stream instead, never transfer capture.
 const touchStream=axis==="x"&&("ontouchstart" in g||(g.navigator?.maxTouchPoints||0)>0||typeof g.PointerEvent==="undefined");
 let drag=null,suppress=0,committing=false,frame=0,resizeObserver=null,selectionObserver=null;
 const raf=g.requestAnimationFrame?.bind(g)||(fn=>setTimeout(fn,0)),caf=g.cancelAnimationFrame?.bind(g)||clearTimeout;
 const eligible=()=>items().filter(b=>!b.hidden&&!b.disabled&&b.getClientRects().length);
 function position(b,instant=false){if(!b||!host.getClientRects().length){marker.hidden=true;return}const h=host.getBoundingClientRect(),r=b.getBoundingClientRect();marker.hidden=false;
  marker.classList.toggle("uds-instant",instant);marker.style.setProperty("--selector-x",(r.left-h.left-host.clientLeft+host.scrollLeft)+"px");marker.style.setProperty("--selector-y",(r.top-h.top-host.clientTop+host.scrollTop)+"px");
  marker.style.width=r.width+"px";marker.style.height=r.height+"px";
 }
 function current(){return eligible().find(selected)||null}
 function refresh(instant=false){if(drag?.active)return;position(current(),instant)}
 function schedule(instant=false){
  if(!host.isConnected){resizeObserver?.disconnect();selectionObserver?.disconnect();return}
  if(frame)caf(frame);frame=raf(()=>{frame=0;refresh(instant)})
 }
 function nearest(e){const pos=axis==="x"?e.clientX:e.clientY;return eligible().reduce((best,b)=>{const r=b.getBoundingClientRect(),c=axis==="x"?r.left+r.width/2:r.top+r.height/2;return !best||Math.abs(pos-c)<best.dist?{b,dist:Math.abs(pos-c)}:best},null)?.b}
 function down(e){
  if(e.button!==0||!e.isPrimary||drag)return;
  suppress=0;
  const b=e.target?.closest?.("button"),target=eligible().includes(b)?b:axis==="x"?nearest(e):null;
  if(!target)return;
  drag={id:e.pointerId,x:e.clientX,y:e.clientY,active:false,target,source:e.source||"pointer"};
 }
 function move(e){
  if(!drag||drag.id!==e.pointerId||drag.source!==(e.source||"pointer"))return;
  const dx=e.clientX-drag.x,dy=e.clientY-drag.y,d=axis==="x"?dx:dy,c=axis==="x"?dy:dx;
  if(!drag.active){
   if(Math.abs(c)>10&&Math.abs(c)>Math.abs(d)){drag=null;return}
   if(Math.abs(d)<7||Math.abs(d)<Math.abs(c))return;
   drag.active=true;host.classList.add("uds-dragging");
   if(drag.source==="pointer")try{host.setPointerCapture(e.pointerId)}catch{}
  }
  e.preventDefault();drag.target=nearest(e);
  const bs=eligible(),a=bs[0]?.getBoundingClientRect(),z=bs[bs.length-1]?.getBoundingClientRect(),r=(current()||drag.target)?.getBoundingClientRect(),h=host.getBoundingClientRect();
  if(a&&z&&r){
   const cx=Math.max(a.left,Math.min(z.left,e.clientX-r.width/2)),cy=Math.max(a.top,Math.min(z.top,e.clientY-r.height/2));
   marker.hidden=false;marker.style.width=r.width+"px";marker.style.height=r.height+"px";
   marker.style.setProperty("--selector-x",((axis==="x"?cx:r.left)-h.left-host.clientLeft+host.scrollLeft)+"px");
   marker.style.setProperty("--selector-y",((axis==="y"?cy:r.top)-h.top-host.clientTop+host.scrollTop)+"px");
  }
 }
 function finish(e,commit){
  if(!drag||drag.id!==e.pointerId||drag.source!==(e.source||"pointer"))return;
  const d=drag;drag=null;host.classList.remove("uds-dragging");
  if(d.active){
   suppress=performance.now()+450;
   if(d.source==="touch")e.preventDefault();
   const dest=nearest(e)||d.target;
   if(commit&&dest&&!dest.disabled){committing=true;try{choose(dest)}finally{committing=false}}
   if(d.source==="pointer")try{if(host.hasPointerCapture(e.pointerId))host.releasePointerCapture(e.pointerId)}catch{}
  }
  refresh();schedule();
 }
 const pointerAllowed=e=>!(touchStream&&e.pointerType==="touch");
 host.addEventListener("pointerdown",e=>{if(pointerAllowed(e))down(e)});
 host.addEventListener("pointermove",e=>{if(pointerAllowed(e))move(e)});
 host.addEventListener("pointerup",e=>{if(pointerAllowed(e))finish(e,true)});
 host.addEventListener("pointercancel",e=>{if(pointerAllowed(e))finish(e,false)});
 // A descendant losing implicit capture is not the host losing a gesture.
 host.addEventListener("lostpointercapture",e=>{if(e.target===host&&pointerAllowed(e))finish(e,false)});
 host.addEventListener("pointerleave",e=>{if(pointerAllowed(e)&&drag?.source==="pointer"&&!drag.active)drag=null});
 if(touchStream){
  const wrap=(e,t)=>({source:"touch",pointerId:t.identifier,button:0,isPrimary:true,clientX:t.clientX,clientY:t.clientY,target:t.target||e.target,preventDefault:()=>{if(e.cancelable)e.preventDefault()}});
  const activeTouch=e=>drag?.source==="touch"?Array.from(e.changedTouches||[]).find(t=>t.identifier===drag.id):null;
  host.addEventListener("touchstart",e=>{
   if(e.touches.length!==1){if(drag?.source==="touch")finish({source:"touch",pointerId:drag.id,clientX:drag.x,clientY:drag.y,preventDefault(){}},false);return}
   const t=e.changedTouches[0];if(t)down(wrap(e,t));
  },{passive:true});
  host.addEventListener("touchmove",e=>{const t=activeTouch(e);if(t)move(wrap(e,t))},{passive:false});
  host.addEventListener("touchend",e=>{const t=activeTouch(e);if(t)finish(wrap(e,t),true)},{passive:false});
  host.addEventListener("touchcancel",e=>{const t=activeTouch(e);if(t)finish(wrap(e,t),false)},{passive:false});
 }
 host.addEventListener("click",e=>{
  if(!committing&&e.detail!==0&&performance.now()<suppress){suppress=0;e.preventDefault();e.stopImmediatePropagation();return}
  // A microtask can run before a delegated click handler updates classes.
  // Refresh on the next frame, after the entire event has completed.
  schedule();
 },true);
 host.addEventListener("keydown",e=>{if(e.defaultPrevented)return;const bs=eligible(),b=e.target.closest("button"),i=bs.indexOf(b);if(i<0)return;const prev=axis==="x"?"ArrowLeft":"ArrowUp",next=axis==="x"?"ArrowRight":"ArrowDown";if(![prev,next,"Home","End"].includes(e.key))return;e.preventDefault();suppress=0;const dest=bs[e.key==="Home"?0:e.key==="End"?bs.length-1:Math.max(0,Math.min(bs.length-1,i+(e.key===next?1:-1)))];dest.focus({preventScroll:true});choose(dest);refresh();schedule()});
 if(typeof ResizeObserver==="function"){resizeObserver=new ResizeObserver(()=>schedule(true));resizeObserver.observe(host);items().forEach(b=>resizeObserver.observe(b))}
 // Generic consumers may change active state programmatically or delegate
 // events outside the selector. Keep the card and selected label in sync.
 if(typeof MutationObserver==="function"){selectionObserver=new MutationObserver(records=>{if(records.some(r=>r.target.tagName==="BUTTON"))schedule()});selectionObserver.observe(host,{subtree:true,attributes:true,attributeFilter:["class","aria-pressed","aria-selected","aria-current","disabled","hidden"]})}
 const api={refresh,destroy(){resizeObserver?.disconnect();selectionObserver?.disconnect();if(frame)caf(frame);marker.remove();installed.delete(host)}};installed.set(host,api);refresh(true);return api;
}
function refreshSelector(host){installed.get(host)?.refresh()}
// Native hosts define direction independently of their window width. Browser
// previews use the responsive breakpoint. Android/tablets remain horizontal.
function routeAxis(){
 if(g.AvanishHost==="android"||g.AvanishAndroid||/Android/i.test(g.navigator?.userAgent||""))return "x";
 if(g.AvanishHost==="desktop"||g.AvanishNativePrefs)return "y";
 return (g.innerWidth||0)>=860?"y":"x";
}
function routeDirection(from,to,order){return order.indexOf(to)>=order.indexOf(from)?1:-1}
function routeFramePlan(direction,axis,travel=0,clipBottom=0){
 const dir=direction<0?-1:1;
 if(axis==="y"){
  // Translate by the visible pane height, not an arbitrarily long document.
  const px=Math.max(1,travel),clipPath="inset(0px 0px "+Math.max(0,clipBottom)+"px 0px)";
  return {out:[{transform:"translateY(0)"},{transform:"translateY("+(-dir*px)+"px)"}],
   incoming:[{transform:"translateY("+(dir*px)+"px)",clipPath},{transform:"translateY(0)",clipPath}]};
 }
 return {out:[{transform:"translateX(0)"},{transform:"translateX("+(-dir*100)+"%)"}],
  incoming:[{transform:"translateX("+(dir*100)+"%)"},{transform:"translateX(0)"}]};
}
function routeSlide(screen,oldRect,oldClone,direction,axis=routeAxis()){
 if(!oldClone||reduced()||!screen.animate)return;
 document.querySelectorAll(".uds-route-exit").forEach(n=>n.remove());screen.getAnimations().forEach(a=>a.cancel());
 const shell=document.createElement("div");shell.className="uds-route-exit";shell.setAttribute("aria-hidden","true");shell.inert=true;
 const nextRect=screen.getBoundingClientRect(),vertical=axis==="y";
 const headerBottom=vertical?(document.querySelector(".top")?.getBoundingClientRect().bottom||0):0;
 const paneTop=vertical?Math.max(0,headerBottom,Math.min(oldRect.top,nextRect.top)):Math.max(0,oldRect.top);
 const travel=Math.max(1,innerHeight-paneTop),clipBottom=vertical?Math.max(0,nextRect.height-Math.max(0,innerHeight-nextRect.top)):0;
 Object.assign(shell.style,{left:oldRect.left+"px",top:paneTop+"px",width:oldRect.width+"px",height:travel+"px"});
 oldClone.removeAttribute("id");oldClone.querySelectorAll("[id]").forEach(n=>n.removeAttribute("id"));oldClone.classList.add("uds-old-screen");Object.assign(oldClone.style,{width:oldRect.width+"px",margin:0,position:"absolute",top:(oldRect.top-paneTop)+"px",left:0});
 shell.append(oldClone);document.body.append(shell);
 const opt={duration:250,easing:"cubic-bezier(.2,.75,.25,1)",fill:"both"};
 const frames=routeFramePlan(direction,axis,travel,clipBottom);
 const out=oldClone.animate(frames.out,opt),incoming=screen.animate(frames.incoming,opt);
 let cleaned=false;const cleanup=()=>{if(cleaned)return;cleaned=true;shell.remove();incoming.cancel()};out.onfinish=cleanup;out.oncancel=cleanup;setTimeout(()=>{if(shell.isConnected)cleanup()},320);
}
function pager(items,{label="Pages",initial=0}={}){
 const C=U.Core,h=C.el,stage=h("div",{class:"uds-pager-stage",tabIndex:0,role:"region","aria-label":label}),readout=h("span",{class:"uds-pager-count","aria-live":"polite"}),nav=h("div",{class:"uds-pager-nav",role:"group","aria-label":"Swipe or use arrows to change pages"});
 if(!items.length){stage.append(C.text("No pages"));return stage}
 let index=Math.max(0,Math.min(initial,items.length-1)),drag=null,activeAnimation=null,preview=null;
 const prev=C.iconButton("left","Previous page",()=>go(index-1)),next=C.iconButton("right","Next page",()=>go(index+1));nav.append(prev,readout,next);
 function wrap(i){return h("div",{class:"uds-pager-page"},items[i])}
 let current=wrap(index);stage.append(current);
 function controls(){readout.textContent=(index+1)+" / "+items.length;prev.disabled=index===0;next.disabled=index===items.length-1}
 function resetPreview(){if(preview){preview.node.remove();preview=null}current.style.transform="";stage.style.height=""}
 function go(i,offset=0){
  if(i<0||i>=items.length||i===index){resetPreview();return}
  if(activeAnimation)activeAnimation();
  const dir=i>index?1:-1,old=current;index=i;
  if(preview?.index===i){current=preview.node;current.classList.remove("uds-pager-out");current.inert=false;preview=null}
  else{resetPreview();current=wrap(i);stage.append(current)}
  const width=stage.clientWidth||1;old.style.transform="";current.style.transform="";controls();
  if(reduced()||!current.animate){old.remove();stage.style.height="";return}
  stage.style.height=Math.max(old.offsetHeight,current.offsetHeight)+"px";old.classList.add("uds-pager-out");old.inert=true;
  const opts={duration:230,easing:"cubic-bezier(.2,.75,.25,1)",fill:"both"},a=old.animate([{transform:"translateX("+offset+"px)"},{transform:"translateX("+(-dir*100)+"%)"}],opts),b=current.animate([{transform:"translateX("+(dir*width+offset)+"px)"},{transform:"translateX(0)"}],opts);
  let cleaned=false;const cleanup=()=>{if(cleaned)return;cleaned=true;old.remove();a.cancel();b.cancel();stage.style.height="";activeAnimation=null};activeAnimation=cleanup;a.onfinish=cleanup;
 }
 for(const target of [stage,nav]){
 target.addEventListener("pointerdown",e=>{if(e.button!==0||!e.isPrimary||e.target.closest("button,input,textarea,a,select"))return;if(activeAnimation)activeAnimation();drag={id:e.pointerId,x:e.clientX,y:e.clientY,target,dx:0};});
 target.addEventListener("pointermove",e=>{
  if(!drag||drag.id!==e.pointerId)return;const dx=e.clientX-drag.x,dy=e.clientY-drag.y;
  if(Math.abs(dy)>12&&Math.abs(dy)>Math.abs(dx)&&Math.abs(drag.dx)<8){drag=null;resetPreview();return}
  if(Math.abs(dx)<8)return;
  try{target.setPointerCapture(e.pointerId)}catch{}
  const width=stage.clientWidth||1,dir=dx<0?1:-1,dest=index+dir;drag.dx=Math.max(-width,Math.min(width,dx));
  if(reduced())return;
  if(dest<0||dest>=items.length){resetPreview();current.style.transform="translateX("+(drag.dx*.15)+"px)";return}
  if(preview?.index!==dest){resetPreview();const node=wrap(dest);node.classList.add("uds-pager-out");node.inert=true;stage.append(node);preview={node,index:dest};stage.style.height=Math.max(current.offsetHeight,node.offsetHeight)+"px"}
  current.style.transform="translateX("+drag.dx+"px)";preview.node.style.transform="translateX("+(dir*width+drag.dx)+"px)";
 });
 const end=(e,commit)=>{if(!drag||drag.id!==e.pointerId)return;const dx=drag.dx;drag=null;if(commit&&Math.abs(dx)>35)go(index+(dx<0?1:-1),dx);else resetPreview()};target.addEventListener("pointerup",e=>end(e,true));target.addEventListener("pointercancel",e=>end(e,false));target.addEventListener("lostpointercapture",e=>{if(e.target===target)end(e,false)});
 target.addEventListener("keydown",e=>{if(e.target.closest("button,input,textarea,a,select"))return;if(e.key==="ArrowLeft"||e.key==="ArrowRight"){e.preventDefault();go(index+(e.key==="ArrowLeft"?-1:1))}});
 }
 controls();return C.stack(stage,nav);
}
U.Navigation={selector,refreshSelector,routeSlide,routeAxis,routeDirection,routeFramePlan,pager,reduced};U.Core.SwipePager=pager;
})(window);

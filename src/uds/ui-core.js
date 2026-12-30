/* Avanish UI — dependency-free DOM components shared by Android and Fedora.
   The public modules expose factories; all user data is inserted as text. */
(function(g){"use strict";
const U=g.AvanishUI={version:"2.4.2",catalog:[],Core:{},Forms:{},Data:{},Visual:{},Patterns:{}};
let serial=0;const uid=(p="ui")=>p+"-"+(++serial);
const $=(tag,props={},...kids)=>{
 const n=document.createElement(tag);
 for(const [k,v] of Object.entries(props||{})){
  if(v==null)continue;
  if(k==="class")n.className=v;
  else if(k==="style")for(const [a,b] of Object.entries(v))n.style.setProperty(a,String(b));
  else if(k==="on")for(const [a,b] of Object.entries(v))n.addEventListener(a,b);
  else if(["checked","disabled","readOnly","multiple","required","value","hidden","tabIndex","selected","open","indeterminate","draggable","inert"].includes(k))n[k]=v;
  else if(v!==false)n.setAttribute(k,v===true?"":String(v));
 }
 append(n,kids);return n;
};
function append(n,values){for(const x of values.flat(Infinity)){if(x==null||x===false)continue;n.append(x&&x.nodeType?x:document.createTextNode(String(x)))}return n;}
const clear=(n,...kids)=>{n.replaceChildren();return append(n,kids)};
const stack=(...c)=>$("div",{class:"ui-stack"},c),inline=(...c)=>$("div",{class:"ui-inline"},c),grid=(...c)=>$("div",{class:"ui-grid"},c),panel=(...c)=>$("div",{class:"ui-panel"},c);
const text=(s,cls="ui-help")=>$("p",{class:cls},s),status=(s="")=>$("div",{class:"ui-status",role:"status","aria-live":"polite"},s);
const iconPaths={plus:"M12 5v14M5 12h14",minus:"M5 12h14",check:"m5 12 5 5 9-10",close:"m6 6 12 12M6 18 18 6",down:"m6 9 6 6 6-6",right:"m9 5 7 7-7 7",left:"m15 5-7 7 7 7",search:"M15 15l5 5M17 10.5a6.5 6.5 0 1 1-13 0 6.5 6.5 0 0 1 13 0",more:"M4 12h1m6 0h1m6 0h1",folder:"M3 5h7l2 3h9v12H3z",book:"M12 5C8 2 4 3 2 5v15c4-2 7-2 10 0 3-2 6-2 10 0V5c-4-2-8-3-10 0V20",arrowup:"m5 15 7-7 7 7",eye:"M2 12s4-7 10-7 10 7 10 7-4 7-10 7-10-7-10-7M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6",calendar:"M3 6h18v15H3zM8 3v6m8-6v6M3 11h18",refresh:"M20 7a9 9 0 1 0 1 10M20 3v5h-5",copy:"M7 7h14v14H7zM17 7V3H3v14h4",star:"m12 2 3 6.5 7 .8-5.4 4.8 1.4 7L12 17.7 5.9 21l1.5-7L2 9.3l7-.8Z",trash:"M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15"};
iconPaths.edit="m12 20 9-9-4-4-9 9-1 5 5-1ZM15 9l4 4M4 20h3";
function icon(name,label){const ns="http://www.w3.org/2000/svg",s=document.createElementNS(ns,"svg"),p=document.createElementNS(ns,"path");s.setAttribute("viewBox","0 0 24 24");s.setAttribute(label?"aria-label":"aria-hidden",label||"true");if(label)s.setAttribute("role","img");p.setAttribute("d",iconPaths[name]||iconPaths.more);s.append(p);return s;}
function button(label,onClick,{variant="",icon:ico,disabled=false,type="button",title,attrs={}}={}){
 const b=$("button",{class:"btn "+variant,type,disabled,title,...attrs,on:{click:e=>{if(!b.disabled&&onClick)onClick(e,b)}}},ico?icon(ico):null,label);return b;
}
const ib=(ico,label,fn,opts={})=>button("",fn,{...opts,icon:ico,title:label,attrs:{"aria-label":label,...opts.attrs}});
const editIcon=(label,fn,opts={})=>ib("edit",label,fn,{...opts,variant:"ui-edit-icon "+(opts.variant||"")});
function input({type="text",value="",label,placeholder="",onInput,onChange,...props}={}){
 return $("input",{class:"fieldInput",type,placeholder,value,"aria-label":label,...props,on:{input:e=>onInput?.(e.target.value,e),change:e=>onChange?.(e.target.value,e)}});
}
function field(label,control,{help="",error="",required=false}={}){
 const id=control.id||uid("field");control.id=id;const h=$("div",{class:"ui-help",id:id+"-help"},help),err=$("div",{class:"ui-error",id:id+"-error",role:"status"},error);
 const l=$("label",{class:"ui-label",for:id},label,required?" *":"");control.setAttribute("aria-describedby",h.id+" "+err.id);
 if(error)control.setAttribute("aria-invalid","true");
 const wrap=$("div",{class:"ui-field"},l,control,h,err);
 wrap.setError=v=>{err.textContent=v||"";control.setAttribute("aria-invalid",String(!!v))};return wrap;
}
function checkbox(label,checked=false,change,{type="checkbox",disabled=false,name,value}={}){
 return $("label",{class:"option"},$("span",{},label),$("input",{type:type==="switch"?"checkbox":type,class:type==="switch"?"switch":"",role:type==="switch"?"switch":null,checked,disabled,name,value,on:{change:e=>change?.(e.target.checked,e)}}));
}
function slider(label,{min=0,max=100,step=1,value=50,onChange}={}){
 const id=uid("range"),out=$("output",{for:id},value),r=$("input",{class:"appearanceRange",id,type:"range",min,max,step,value,on:{input:e=>{out.textContent=e.target.value;onChange?.(Number(e.target.value))}}});
 return stack($("label",{class:"row between",for:id},$("b",{},label),out),r);
}
function positionMenu(menu,anchor){
 if(!menu?.isConnected||!anchor?.isConnected)return;
 menu.classList.remove("ui-menu-above");
 menu.style.removeProperty("--menu-max");
 // In a scrollable dialog, expand immediately below the trigger instead of
 // painting an absolute list outside its clipping boundary.
 if(anchor.closest(".overlay-content"))return;
 const r=anchor.getBoundingClientRect(),below=window.innerHeight-r.bottom-12,above=r.top-12;
 const desired=Math.min(260,menu.scrollHeight||260);
 const flip=below<Math.min(desired,160)&&above>below;
 menu.classList.toggle("ui-menu-above",flip);
 menu.style.setProperty("--menu-max",Math.max(88,Math.min(260,flip?above:below))+"px");
}
function select(options,{value=options[0]?.value??options[0]??"",label="Choose",onChange,placeholder="Choose an option",name,disabled=false}={}){
 const items=options.map(x=>typeof x==="string"?{value:x,label:x}:x);let selected=value;
 const id=uid("listbox"),hidden=$("input",{type:"hidden",name,value:selected}),menu=$("div",{class:"ui-menu",id,role:"listbox",hidden:true,"aria-label":label});
 const display=$("span",{},items.find(x=>x.value===selected)?.label||placeholder),trigger=$("button",{class:"fieldInput ui-select-trigger",type:"button",disabled,"aria-label":label,"aria-haspopup":"listbox","aria-expanded":"false","aria-controls":id},display,icon("down"));
 const wrap=$("div",{class:"ui-select"},trigger,menu,hidden);
 const choices=items.map((x,i)=>$("button",{type:"button",role:"option","aria-selected":String(x.value===selected),disabled:!!x.disabled,tabIndex:-1,on:{click:()=>choose(i),keydown:e=>key(e,i)}},x.label));
 menu.append(...choices);
 function outside(e){if(!wrap.isConnected||!wrap.contains(e.target))close()}
 function close(focus=false){menu.hidden=true;trigger.setAttribute("aria-expanded","false");document.removeEventListener("pointerdown",outside,true);if(focus)trigger.focus();}
 function open(){menu.hidden=false;trigger.setAttribute("aria-expanded","true");positionMenu(menu,trigger);document.addEventListener("pointerdown",outside,true);const i=items.findIndex(x=>x.value===selected&&!x.disabled);(choices[i]||choices.find(x=>!x.disabled))?.focus();}
 function choose(i){if(items[i].disabled)return;selected=items[i].value;hidden.value=selected;display.textContent=items[i].label;choices.forEach((b,j)=>b.setAttribute("aria-selected",String(j===i)));trigger.setAttribute("aria-label",label+": "+items[i].label);close(true);onChange?.(selected);}
 function key(e,i){if(e.key==="Escape"){e.preventDefault();e.stopPropagation();close(true);return}if(e.key==="Tab"){close();return}let next=-1;if(e.key==="ArrowDown"||e.key==="ArrowUp"){let d=e.key==="ArrowDown"?1:-1;for(let j=1;j<=items.length;j++){let k=(i+d*j+items.length)%items.length;if(!items[k].disabled){next=k;break}}}else if(e.key==="Home")next=items.findIndex(x=>!x.disabled);else if(e.key==="End")next=items.findLastIndex?items.findLastIndex(x=>!x.disabled):items.length-1;else if(e.key.length===1)next=items.findIndex((x,j)=>j!==i&&!x.disabled&&x.label.toLowerCase().startsWith(e.key.toLowerCase()));if(next>=0){e.preventDefault();choices[next].focus()}}
 trigger.addEventListener("click",()=>menu.hidden?open():close(true));trigger.addEventListener("keydown",e=>{if(["ArrowDown","ArrowUp"].includes(e.key)){e.preventDefault();open()}else if(e.key==="Escape")close()});
 wrap.addEventListener("focusout",e=>{if(e.relatedTarget&&!wrap.contains(e.relatedTarget))close()});
 wrap.value=()=>selected;wrap.setValue=v=>{const i=items.findIndex(x=>x.value===v&&!x.disabled);if(i>=0)choose(i)};
 return wrap;
}
function tabs(items,{label="Tabs",initial=0}={}){
 const id=uid("tabs"),bar=$("div",{class:"ui-tabs",role:"tablist","aria-label":label}),panels=[],bs=[];
 items.forEach(([name,content],i)=>{const p=$("div",{id:id+"-p"+i,role:"tabpanel","aria-labelledby":id+"-t"+i,tabIndex:0,hidden:i!==initial},content),b=$("button",{id:id+"-t"+i,type:"button",role:"tab","aria-controls":p.id,"aria-selected":String(i===initial),tabIndex:i===initial?0:-1,on:{click:()=>choose(i,false),keydown:e=>{let k=({ArrowRight:(i+1)%items.length,ArrowLeft:(i+items.length-1)%items.length,Home:0,End:items.length-1})[e.key];if(k!=null){e.preventDefault();choose(k,true)}}}},name);panels.push(p);bs.push(b);bar.append(b)});
 function choose(i,focus){bs.forEach((b,j)=>{b.tabIndex=j===i?0:-1;b.setAttribute("aria-selected",String(j===i));panels[j].hidden=j!==i});if(focus)bs[i].focus();if(U.Navigation)U.Navigation.selector(bar).refresh()}
 if(U.Navigation)U.Navigation.selector(bar);return stack(bar,...panels);
}
const overlayStack=[];
function modal(title,body,{small=false,mode="dialog",onClose}={}){
 const opener=document.activeElement,heading=uid("dialog"),closeButton=ib("close","Close",()=>close()),
 dialog=$("section",{class:"ui-focus-panel"+(small?" overlay-small":""),role:mode==="confirm"?"alertdialog":"dialog","aria-modal":"true","aria-labelledby":heading,tabIndex:-1},
 ...(mode==="sheet"?[$("div",{class:"overlay-grip","aria-hidden":"true"},$("span",{}))]:[]),
 $("header",{class:"overlay-heading"},$("h2",{id:heading},title),closeButton),$("div",{class:"overlay-content"},body)),
 layer=$("div",{class:"ui-focus", "data-overlay-mode":mode},dialog);
 const prev=overlayStack.at(-1);if(prev){prev.dialog.inert=true;prev.layer.classList.add("ui-overlay-behind")}
 const appRegions=Array.from(document.querySelectorAll("body > #screen,body > main,body > [data-uds-app-root],body > header,body > aside,body > nav"));if(!prev){appRegions.forEach(n=>n.inert=true);document.documentElement.classList.add("avanish-modal-open")}
 function close(){if(overlayStack.at(-1)?.layer!==layer)return;overlayStack.pop();layer.remove();if(prev){prev.dialog.inert=false;prev.layer.classList.remove("ui-overlay-behind")}else{appRegions.forEach(n=>n.inert=false);document.documentElement.classList.remove("avanish-modal-open")}if(opener?.isConnected)opener.focus?.({preventScroll:true});else document.querySelector("#screen")?.focus?.({preventScroll:true});onClose?.()}
 layer.addEventListener("click",e=>{if(e.target===layer)close()});layer.addEventListener("keydown",e=>{if(overlayStack.at(-1)?.layer!==layer)return;if(e.key==="Escape"){e.preventDefault();e.stopPropagation();close()}if(e.key==="Tab"){const focusable=[...dialog.querySelectorAll('button:not(:disabled),input:not(:disabled),select:not(:disabled),textarea:not(:disabled),a[href],[tabindex="0"]')].filter(n=>n.getClientRects().length);if(!focusable.length){e.preventDefault();return}if(e.shiftKey&&(document.activeElement===focusable[0]||document.activeElement===dialog)){e.preventDefault();focusable.at(-1).focus()}else if(!e.shiftKey&&document.activeElement===focusable.at(-1)){e.preventDefault();focusable[0].focus()}}});
 overlayStack.push({layer,dialog,close});document.body.append(layer);dialog.focus();return {dialog,close,layer};
}
function copy(value,out){const str=String(value);const fallback=()=>{const t=$("textarea",{value:str,style:{position:"fixed",left:"-9999px"}});document.body.append(t);t.select();try{const ok=document.execCommand("copy");if(out)out.textContent=ok?"Copied":"Copy unavailable";}catch{if(out)out.textContent="Copy unavailable"}t.remove()};
 if(navigator.clipboard?.writeText)navigator.clipboard.writeText(str).then(()=>{if(out)out.textContent="Copied"}).catch(fallback);else fallback();
}
function register(category,title,iconName,families,make,notes=""){U.catalog.push({id:"demo-"+U.catalog.length,category,title,icon:iconName,families,make,notes})}
function mount(root){for(const node of root.querySelectorAll("[data-ui-demo]")){const entry=U.catalog.find(x=>x.id===node.dataset.uiDemo);if(entry)try{node.replaceChildren(entry.make())}catch(e){node.textContent="Component failed: "+e.message;console.error(entry.title,e)}}}
Object.assign(U.Core,{uid,el:$,append,clear,stack,inline,grid,panel,text,status,icon,button,iconButton:ib,editIcon,input,field,checkbox,slider,select,tabs,modal,copy,register,mount,overlayStack,positionMenu});
U.register=register;U.mount=mount;
})(window);

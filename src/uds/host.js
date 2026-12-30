/* CourseFlow composition and validated host protocol. SDK factories are not
   modified. Application state is authoritative in the existing SQLite store. */
(function(){
"use strict";
const C=AvanishUI.Core,N=AvanishUI.Navigation,T=AvanishTheme,h=C.el;
const root=document.getElementById("courseflow");
const panel=new URLSearchParams(location.search).get("panel")==="nav"?"nav":"settings";
window.AvanishHost="desktop";
document.body.dataset.panel=panel;
const send=(action,payload={})=>window.webkit?.messageHandlers?.courseflow?.postMessage(JSON.stringify({action,...payload}));
const routes=[["Overview","user-home"],["Library","folder-videos"],["Planner","x-office-calendar"],["Tracks","view-list-ordered"],["Search","system-search"],["Notebook","user-bookmarks"],["Flashcards","view-paged"],["Insights","view-sort-ascending"],["History","preferences-system-time"],["Settings","preferences-system"]];
const modeNames=["light","dark","system"];
let themeSignature=null,navRoute=null;
let state=null,rail,navButtons=[],navSelector,modeButtons=[],modeSelector,paletteButtons=[],ranges={},prefs={},speedSelector,nameButton,nameText,goalButton;
const svg=name=>{
 const node=new DOMParser().parseFromString(CourseFlowIcons[name],"image/svg+xml").documentElement;
 const icon=document.importNode(node,true);icon.setAttribute("aria-hidden","true");return icon;
};
function makeRail(){
 rail=h("nav",{class:"sidebar cf-rail","aria-label":"CourseFlow navigation"});
 const toggle=C.iconButton("more","Expand or collapse sidebar",()=>send("toggleRail"),{attrs:{class:"iconBtn rail-toggle"}});
 toggle.replaceChildren(svg("sidebar-show"));rail.append(toggle);
 navButtons=routes.map(([label,path])=>{
  const b=C.button("",()=>{if(state){state.route=label;setRoute(label);send("navigate",{route:label});}},{title:label,attrs:{class:"sideNav","aria-label":label,"aria-pressed":"false"}});
  b.replaceChildren(svg(path),h("span",{},label));
  if(label==="Settings")rail.append(h("div",{class:"rail-fill","aria-hidden":"true"}));
  rail.append(b);return b;
 });
 root.append(rail);navSelector=N.selector(rail,{axis:"y",items:()=>navButtons});
}
function setRoute(route){
 if(navRoute===route)return;navRoute=route;
 navButtons.forEach((b,i)=>{const active=routes[i][0]===route;b.classList.toggle("active",active);b.setAttribute("aria-pressed",String(active));if(active)b.setAttribute("aria-current","page");else b.removeAttribute("aria-current")});
 navSelector?.refresh();
}
function setting(k,v){if(!state)return;state.settings[k]=v;send("setting",{key:k,value:v});}
function changeAppearance(key,value){
 if(!state)return;
 state.appearance[key]=value;
 applyTheme();
 refreshAppearance();
 send("appearance",{key,value});
}
function applyTheme(){
 const a=state.appearance;
 const signature=JSON.stringify([a,state.dark,state.reduce]);
 if(signature===themeSignature)return;
 themeSignature=signature;
 // Use the effective GTK system mode for both WebKit panels, which may have a
 // different media-query result on some desktop environments.
 Object.assign(T.state,{
  theme:T.order.find(k=>T.themes[k].name===a.glassTheme)||"ice",
  mode:a.mode===2?(state.dark?"dark":"light"):modeNames[a.mode],
  color:a.colorIntensity,glass:a.glassIntensity,shadow:a.shadowIntensity,reflection:a.reflectionIntensity,reduce:state.reduce
 });
 T.apply();
 // Read the actual SDK's freshly assigned tokens, not interpolated values
 // during its colour transitions. GTK uses these exact same three stops.
 const style=document.documentElement.style;
 for(const stop of ["top","mid","end"])style.setProperty("--cf-bg-"+stop,style.getPropertyValue("--frost-bg-"+stop));
 document.documentElement.dataset.cfConfigured="true";
}
function refreshAppearance(){
 if(!state)return;
 modeButtons.forEach((b,i)=>{const active=i===state.appearance.mode;b.classList.toggle("active",active);b.setAttribute("aria-pressed",String(active))});
 modeSelector?.refresh();
 paletteButtons.forEach((b,i)=>{
  const key=T.order[i],p=T.swatch(key),active=key===T.state.theme;
  b.classList.toggle("active",active);b.setAttribute("aria-pressed",String(active));
  const sw=b.querySelector(".themeSwatch");sw.style.background="linear-gradient(135deg,"+p.bg+","+p.end+")";sw.style.setProperty("--sample-accent",p.accent);
 });
 for(const [key,control] of Object.entries(ranges)){
  const val=state.appearance[key];const input=control.querySelector("input");input.value=val;input.style.setProperty("--range-fill",val+"%");control.querySelector("output").textContent=val;
 }
}
const button=(label,action,opts={})=>C.button(label,()=>send(action),opts);
const section=(title,...children)=>h("section",{class:"card"},h("div",{class:"cf-card-head"},h("h2",{},title)),...children);
function makeSettings(){
 root.className="cf-settings";root.append(h("h1",{},"Settings"));
 nameButton=C.button("",()=>{
  const field=C.input({label:"Name",value:state.settings.name,required:true,maxlength:512});
  let modal;const save=()=>{const v=field.value.trim();if(!v){field.focus();return}setting("name",v);nameText.textContent=v;modal.close()};
  modal=C.modal("Display name",C.stack(C.field("Name",field,{required:true}),C.inline(C.button("Cancel",()=>modal.close()),C.button("Save",save,{variant:"primary"}))));
  field.addEventListener("keydown",e=>{if(e.key==="Enter"){e.preventDefault();save()}});field.focus();
 },{icon:"edit"});
 nameText=h("span",{},"");nameButton.append(nameText);
 root.append(h("section",{class:"card cf-settings-row"},h("strong",{},"Display name"),nameButton));
 const controls=h("div",{class:"cf-card-head"},h("h2",{},"Appearance"),C.inline(button("Import","importTheme"),button("Export","exportTheme"),button("Reset","resetTheme")));
 const modeGroup=h("div",{class:"seg appearanceGroup",role:"group","aria-label":"Appearance mode"});
 modeButtons=modeNames.map((m,i)=>C.button(m[0].toUpperCase()+m.slice(1),()=>changeAppearance("mode",i),{attrs:{"aria-pressed":"false","data-mode-select":m}}));
 modeGroup.append(...modeButtons);
 const themeGrid=h("div",{class:"themeGrid",role:"group","aria-label":"Colour themes"});
 paletteButtons=T.order.map(key=>{
  const record=T.themes[key];
  // The SDK theme-card markup and classes with the actual theme palette.
  const b=h("button",{class:"themeCard",type:"button","aria-pressed":"false","data-theme-select":key,on:{click:()=>changeAppearance("glassTheme",record.name)}},
   h("div",{class:"themeSwatch"}),h("span",{class:"checkMark"},C.icon("check")),h("div",{class:"themeInfo"},h("div",{},h("strong",{},record.name),h("small",{},record.description))));
  themeGrid.append(b);return b;
 });
 const appearance=h("section",{class:"card"},controls,modeGroup,themeGrid);
 const stack=C.stack();
 for(const [key,label] of [["colorIntensity","Colour intensity"],["glassIntensity","Glass intensity"],["reflectionIntensity","Reflection intensity"],["shadowIntensity","Shadow intensity"]]){
  const control=C.slider(label,{value:50,onChange:v=>changeAppearance(key,v)});control.classList.add("cf-slider");control.querySelector("input").classList.add("timeRange");ranges[key]=control;stack.append(control);
 }
 appearance.append(stack);root.append(appearance);modeSelector=N.selector(modeGroup);
 goalButton=button("","goal");root.append(section("Study dashboard",C.inline(goalButton,button("Customise","customize"))));
 const options=h("div",{class:"cf-options"});
 for(const [key,label] of [["auto","Play next lecture automatically"],["exercises","Pause for unreviewed lecture resources"],["restore","Resume where I left off"],["showcc","Enable captions on new courses"],["hardware","Allow hardware decoding"]]){
  const control=C.checkbox(label,false,v=>setting(key,v),{type:"switch"});prefs[key]=control.querySelector("input");options.append(control);
 }
 const speeds=[.5,.75,1,1.25,1.5,1.75,2];
 speedSelector=C.select(speeds.map(v=>({value:String(v),label:v+"×"})),{label:"Default playback speed",onChange:v=>{if(Number(v)!==state?.settings.rate)setting("rate",Number(v))}});
 options.append(h("div",{class:"cf-settings-row"},h("span",{},"Default playback speed"),speedSelector));
 const rescan=C.checkbox("Rescan watched folders every 45 seconds",false,v=>setting("rescan",v),{type:"switch"});prefs.rescan=rescan.querySelector("input");options.append(rescan);
 root.append(section("Playback",options,C.text("Completion requires 90% unique coverage. A manual tick leaves viewing time unchanged.")));
 root.append(section("Local data",C.inline(button("Storage","storage"),button("Watched folders","sources"),button("Back up database","backup",{icon:"copy"}))));
 root.append(section("About",h("div",{class:"cf-settings-row"},h("strong",{},"CourseFlow by Avanish"),h("span",{class:"badge",id:"version"})),
  h("div",{class:"cf-settings-row"},h("span",{class:"muted"},"Release date"),h("span",{id:"release"})),
  h("div",{class:"cf-settings-row"},h("span",{class:"muted"},"Platform"),h("span",{},"Fedora / Linux")),
  h("p",{class:"cf-about"},"Organise local video courses, track progress, plan study sessions, and practise with timestamped notes and flashcards. Your course files and study records remain on this device.")));
}
function configure(data){
 state=data;applyTheme();
 if(panel==="nav"){
  rail.classList.toggle("expanded",data.expanded);setRoute(data.route);return;
 }
 refreshAppearance();
 nameText.textContent=data.settings.name;goalButton.textContent=data.settings.goal+" min daily";
 for(const [key,control] of Object.entries(prefs))control.checked=!!data.settings[key];
 if(speedSelector.value()!==String(data.settings.rate)){
  // The SDK setValue calls its callback and focuses the trigger. The callback
  // ignores unchanged host values. Restore focus (including first load).
  const focus=document.activeElement;speedSelector.setValue(String(data.settings.rate));if(focus===document.body)document.activeElement?.blur();else focus?.focus({preventScroll:true});
 }
 document.getElementById("version").textContent="Version "+data.version;
 document.getElementById("release").textContent=data.release;
 send("configured");
}
if(panel==="nav")makeRail();else makeSettings();
function setCanvas(w,h,x,y){
 const s=document.documentElement.style;
 s.setProperty("--cf-canvas-width",w+"px");s.setProperty("--cf-canvas-height",h+"px");
 s.setProperty("--cf-offset-x",-x+"px");s.setProperty("--cf-offset-y",-y+"px");
}
window.CourseFlowUI={configure,setCanvas};
let geometryFrame=0;
window.addEventListener("resize",()=>{if(!geometryFrame)geometryFrame=requestAnimationFrame(()=>{geometryFrame=0;send("geometry")})});

document.addEventListener("keydown",e=>{if(e.key==="Escape"&&!e.defaultPrevented&&!C.overlayStack.length&&!document.querySelector(".ui-menu:not([hidden])"))send("back")});
send("ready");
})();

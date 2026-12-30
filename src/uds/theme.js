/* Shared Avanish Liquid Glass colour and appearance tokens, 2.4.2 */
(function(){
  const themes={
    ice:{name:"Ice Blue",description:"Glacial cyan",icon:"snow",light:{bg:"#99EEF4",end:"#2BBBD3",glow:"#D5F8FA",accent:"#006B83",ink:"#082E3B",muted:"#386373",glass:"#D6F6FA",edge:"#C4DDE4",shade:"#144E65"},dark:{bg:"#122D38",end:"#136E81",glow:"#244450",accent:"#77DDE8",ink:"#EDF9FC",muted:"#B4CED5",glass:"#193C48",edge:"#4B707A",shade:"#081B24"}},
    sky:{name:"Sky Blue",description:"Clear atmospheric blue",icon:"cloud",light:{bg:"#C3DFFF",end:"#559BE9",glow:"#E5F0FF",accent:"#205EAD",ink:"#142C50",muted:"#486482",glass:"#DDEEFF",edge:"#C8D8E9",shade:"#234A83"},dark:{bg:"#172641",end:"#2B5B94",glow:"#283E59",accent:"#91BCFF",ink:"#F0F5FF",muted:"#C0D1E9",glass:"#263C59",edge:"#526782",shade:"#0C182D"}},
    snow:{name:"Snow White",description:"Neutral pearl and silver",icon:"sun",light:{bg:"#FFFFFF",end:"#C2C9D1",glow:"#FFFFFF",accent:"#49545E",ink:"#252A30",muted:"#5D646C",glass:"#FFFFFF",edge:"#D8DDE1",shade:"#333C48"},dark:{bg:"#222428",end:"#373C43",glow:"#393D43",accent:"#CED5DE",ink:"#F3F4F5",muted:"#C2C6CB",glass:"#33373D",edge:"#646A72",shade:"#121419"}},
    sage:{name:"Sage Green",description:"Muted sage and forest",icon:"leaf",light:{bg:"#B1DFC0",end:"#6CB48B",glow:"#D3EEDB",accent:"#206645",ink:"#163E2C",muted:"#4C6C59",glass:"#D9F0DF",edge:"#C5DBCC",shade:"#2F6948"},dark:{bg:"#1E352B",end:"#316E4C",glow:"#354D3E",accent:"#93D2AC",ink:"#F0FAF3",muted:"#BBD6C4",glass:"#314C3C",edge:"#5E7A68",shade:"#14251A"}},
    autumn:{name:"Autumn",description:"Warm peach and copper",icon:"sun",light:{bg:"#FFD0A2",end:"#E9954E",glow:"#FFE4C8",accent:"#A44E18",ink:"#462D20",muted:"#7A5845",glass:"#FFE4C8",edge:"#E9D5C1",shade:"#7C472C"},dark:{bg:"#38271F",end:"#92572E",glow:"#514032",accent:"#F3BD87",ink:"#FFF4E7",muted:"#E1C4A8",glass:"#4C382B",edge:"#85684F",shade:"#20160F"}}
,
    lavender:{name:"Lavender",description:"Soft lilac and violet",icon:"flower",light:{bg:"#E1CEFF",end:"#AE86EB",glow:"#EEE3FF",accent:"#6342A7",ink:"#35204E",muted:"#625078",glass:"#F0E5FF",edge:"#CFC0E7",shade:"#554076"},dark:{bg:"#2B203F",end:"#603986",glow:"#443254",accent:"#D4B7FF",ink:"#F8F2FF",muted:"#D7C7E8",glass:"#3A2C51",edge:"#75628C",shade:"#1A1128"}}
  };
  const order=["ice","snow","sage","autumn","sky","lavender"];
  const safe=(k,d)=>{if(window.AvanishNativePrefs&&Object.prototype.hasOwnProperty.call(window.AvanishNativePrefs,k))return String(window.AvanishNativePrefs[k]);try{return localStorage.getItem(k)||d}catch(e){return d}};
  const write=(k,v)=>{try{localStorage.setItem(k,String(v))}catch(e){}if(window.AvanishNativePrefs)window.AvanishNativePrefs[k]=String(v);try{if(window.webkit&&window.webkit.messageHandlers&&window.webkit.messageHandlers.appearance)window.webkit.messageHandlers.appearance.postMessage(JSON.stringify({key:k,value:String(v)}))}catch(e){}};
  const clamp=x=>Math.min(100,Math.max(0,Number.isFinite(+x)?+x:100));
  const rgb=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16));
  const hex=c=>"#"+c.map(n=>Math.min(255,Math.max(0,Math.round(n))).toString(16).padStart(2,"0")).join("").toUpperCase();
  const mix=(a,b,t)=>hex(rgb(a).map((x,i)=>x*t+rgb(b)[i]*(1-t)));
  const rgba=(h,a)=>"rgba("+rgb(h).join(",")+", "+a.toFixed(3)+")";
  const luminance=h=>rgb(h).map(x=>x/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4).reduce((v,x,i)=>v+x*[.2126,.7152,.0722][i],0);
  const contrast=(a,b)=>{const x=luminance(a),y=luminance(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)};
  function readable(foreground,backgrounds,dark){
    for(let i=0;i<=25;i++){const candidate=mix(foreground,dark?"#FFFFFF":"#000000",1-i/25);
      if(backgrounds.every(bg=>contrast(candidate,bg)>=4.5))return candidate}
    return dark?"#FFFFFF":"#000000"
  }
  const root=document.documentElement;
  const query=typeof matchMedia==="function"?matchMedia("(prefers-color-scheme: dark)"):null;
  const modePref=safe("avanish-mode","system");
  const state={theme:themes[safe("avanish-theme","ice")]?safe("avanish-theme","ice"):"ice",mode:["light","dark","system"].includes(modePref)?modePref:"light",color:clamp(safe("avanish-color","70")),glass:clamp(safe("avanish-glass","80")),shadow:clamp(safe("avanish-shadow","70")),reflection:clamp(safe("avanish-reflection","42")),reduce:safe("avanish-reduce","false")==="true"};
  const currentMode=()=>state.mode==="system"?(query&&query.matches?"dark":"light"):state.mode;
  const swatch=(key,mode=currentMode())=>themes[key][mode];
  function apply(){
    const m=currentMode(),p=themes[state.theme][m],c=state.color/100,g=state.glass/100,s=state.shadow/100,r=state.reflection/100,neutral=m==="dark"?"#30353B":"#EEF1F3";
    root.dataset.theme=state.theme;root.dataset.mode=m;root.dataset.modePreference=state.mode;root.dataset.motion=state.reduce?"reduced":"full";
    // The six palette records stay unchanged. Flow's colour atmosphere,
    // Attendance's restrained depth, and Notebook's light checklist material.
    const dark=m==="dark";
    const bg=mix(p.bg,neutral,c),end=mix(p.end,neutral,c),glow=mix(p.glow,neutral,c);
    const atmosphereTop=dark?bg:mix(end,bg,.54);
    const atmosphereEnd=dark?mix(end,bg,.78):mix(glow,bg,.82);
    const solid=mix(dark?mix(p.glass,p.bg,.84):mix(p.glass,"#FFFFFF",.72),neutral,c);
    const cardBase=mix(dark?mix(p.glass,p.bg,.65):mix(p.glass,p.bg,.53),neutral,c);
    const chromeBase=mix(dark?mix(p.glass,p.bg,.56):mix(p.glass,p.bg,.72),neutral,c);
    const controlBase=mix(dark?mix(p.glass,p.bg,.83):mix(p.glass,p.glow,.79),neutral,c);
    const edge=dark?rgba(mix(p.edge,neutral,.40+.60*c),.78):rgba("#FFFFFF",.65);
    const selectionEdge=rgba(p.accent,dark?.62:.53);
    const backgrounds=[atmosphereTop,atmosphereEnd,cardBase,controlBase,chromeBase,solid,
      mix(p.accent,atmosphereTop,.19),mix(p.accent,atmosphereEnd,.19)];
    const muted=readable(p.muted,backgrounds,dark),actionInk=readable(p.accent,backgrounds,dark);
    const barStart=atmosphereTop,barEnd=mix(chromeBase,atmosphereTop,.74);
    const popupStart=mix(solid,cardBase,dark?.76:.68);
    const popupEnd=mix(popupStart,dark?atmosphereEnd:controlBase,dark?.72:.77);
    const controlFill=mix(solid,popupEnd,.64);
    const light=rgba("#FFFFFF",(dark?.065:.12)*r);
    const cardFilm=rgba(cardBase,.98-.53*g),controlFilm=rgba(controlBase,.99-.32*g);
    const checklistFilm=rgba(solid,.99-.22*g);
    const values={"--bar-start":barStart,"--bar-end":barEnd,
      "--frost-bg-top":atmosphereTop,
      "--frost-bg-end":atmosphereEnd,
      "--frost-bg-mid":mix(atmosphereTop,atmosphereEnd,.57),
      "--selection-edge":selectionEdge,
      "--checklist-wash":checklistFilm,
      "--chrome-edge":edge,
      "--check-edge":mix(p.accent,solid,dark?.57:.54),
      "--lens-tint":rgba(p.shade,dark?.22:.13),
      "--lens-wash":cardFilm,
      "--lens-control-wash":controlFilm,
      "--lens-chrome-wash":rgba(chromeBase,.98-.47*g),
      "--lens-light":light,
      "--lens-soft-light":rgba("#FFFFFF",(dark?.035:.055)*r),
      "--lens-shade":rgba(p.shade,0),
      "--lens-accent-light":rgba("#FFFFFF",0),
      "--lens-tint-end":rgba(p.shade,0),
      "--lens-tint-start":rgba(p.shade,0),
      "--lens-control-blur":"0px",
      "--lens-chrome-blur":(14*g).toFixed(1)+"px",
      "--bar-glass-start":rgba(barStart,.99-.27*g),
      "--bar-glass-end":rgba(barEnd,.99-.29*g),
      "--popup-start":popupStart,"--popup-end":popupEnd,"--popup-control":controlFill,
      "--popup-scrim":rgba(p.shade,dark?.48:.25),
      "--popup-divider":rgba(p.accent,dark?.22:.15),
      "--bar-control":rgba(chromeBase,.86),
      "--glass-highlight":light,
      "--glass-glint":rgba("#FFFFFF",0),
      "--glass-ambient":rgba(p.accent,0),
      "--glass-specular":light,
      "--glass-edge-light":light,
      "--glass-edge-dark":rgba(p.shade,0),
      "--glass-depth":cardFilm,
      "--glass-film":controlFilm,
      "--glass-blur":(12*g).toFixed(1)+"px",
      "--glass-saturation":"1",
      "--glass-contrast":"1",
      "--glass-edge-width":"1px",
      "--bg":bg,"--end":end,"--glow":glow,"--ink":p.ink,"--muted":muted,"--action-ink":actionInk,"--accent":p.accent,"--deep":p.accent,
      "--shine":mix(p.accent,solid,.19+.13*c),"--surface":cardFilm,"--upper":controlFilm,"--raised":rgba(solid,.98-.07*g),
      "--solid":solid,"--edge":edge,"--inner":rgba(p.shade,dark?.22:.13),
      "--shadow":rgba(p.shade,(dark?.39:.18)*s),"--shadow-soft":rgba(p.shade,(dark?.22:.095)*s),"--soft":rgba(p.accent,(dark?.13:.075)+c*.11),
      "--dock":rgba(chromeBase,.98-.47*g),"--blur":(14*g).toFixed(1)+"px","--on-accent":dark?"#132326":"#FFFFFF",
      "--good":dark?"#94DAAE":"#206B42","--warn":dark?"#FFD391":"#865112","--bad":dark?"#FFB0A7":"#A13232"};
    for(const [k,v] of Object.entries(values))root.style.setProperty(k,v);
    root.style.setProperty("--uds-system-top",barStart);
    root.style.setProperty("--uds-system-bottom",barEnd);
    const meta=document.querySelector('meta[name="theme-color"]');if(meta)meta.setAttribute("content",barStart);
    try{const handler=window.webkit&&window.webkit.messageHandlers&&window.webkit.messageHandlers.chrome;if(handler)handler.postMessage(JSON.stringify({start:mix("#FFFFFF",barStart,(dark?.025:.055)*r),end:barEnd,ink:p.ink,muted:muted,edge:mix(p.edge,solid,.75),accent:p.accent,control:mix(solid,bg,.65)}))}catch(e){}
    if(window.AvanishAndroid&&typeof window.AvanishAndroid.setBars==="function"){try{window.AvanishAndroid.setBars(barStart,barEnd,m==="dark")}catch(e){}}
    else if(typeof navigator!=="undefined"&&/Android.*wv/i.test(navigator.userAgent))document.title="UDS"+barStart+barEnd+(dark?"D":"L");
  }
  function set(key,value){
    if(key==="theme"&&!themes[value])return;
    if(key==="mode"&&!["light","dark","system"].includes(value))return;
    if(key==="color"||key==="glass"||key==="shadow"||key==="reflection")value=clamp(value);
    if(key==="reduce")value=Boolean(value);
    if(!Object.prototype.hasOwnProperty.call(state,key))return;
    state[key]=value;write("avanish-"+key,value);apply();
  }
  function reset(){Object.assign(state,{theme:"ice",mode:"system",color:70,glass:80,shadow:70,reflection:42,reduce:false});for(const k in state)write("avanish-"+k,state[k]);apply()}
  if(query){const listener=()=>{if(state.mode==="system"){apply();document.dispatchEvent(new Event("avanish-mode-change"))}};if(query.addEventListener)query.addEventListener("change",listener);else if(query.addListener)query.addListener(listener)}
  const fields={colorIntensity:"color",glassIntensity:"glass",reflectionIntensity:"reflection",shadowIntensity:"shadow"};
  function exportJSON(){return JSON.stringify({schema:2,theme:themes[state.theme].name,mode:state.mode,colorIntensity:state.color,glassIntensity:state.glass,reflectionIntensity:state.reflection,shadowIntensity:state.shadow,wallpaper:"Theme only"},null,2)}
  function importJSON(json){
    const x=typeof json==="string"?JSON.parse(json):json;
    if(!x||typeof x!=="object"||![1,2].includes(x.schema)||!["light","dark","system"].includes(x.mode)||!(x.wallpaper==="Theme only"||x.schema===1&&x.wallpaper===undefined))throw new Error("Unsupported theme file");
    const key=order.find(k=>k===x.theme||themes[k].name.toLowerCase()===String(x.theme).toLowerCase())||(String(x.theme).toLowerCase()==="auto"?"ice":null);
    if(!key)throw new Error("Unknown theme");
    const defaults={reflectionIntensity:42,shadowIntensity:70};
    const result={theme:key,mode:x.mode};
    for(const [k,v] of Object.entries(fields)){const val=x[k]??defaults[k];if(!Number.isInteger(val)||val<0||val>100)throw new Error("Invalid "+k);result[v]=val}
    Object.assign(state,result);for(const [k,v] of Object.entries(result))write("avanish-"+k,v);apply();return result
  }
  function downloadJSON(){
    const text=exportJSON();
    const native=window.webkit?.messageHandlers?.themeExport;
    if(native){native.postMessage(text);return}
    if(window.AvanishAndroid?.shareTheme){window.AvanishAndroid.shareTheme(text);return}
    if(typeof navigator!=="undefined"&&/Android.*wv/i.test(navigator.userAgent)){document.title="UDS_EXPORT:"+Date.now()+":"+text;return}
    const url=URL.createObjectURL(new Blob([text],{type:"application/json"})),a=document.createElement("a");a.href=url;a.download="Avanish-Theme.json";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1500);
  }
  window.AvanishTheme={themes,order,state,currentMode,swatch,apply,set,reset,exportJSON,importJSON,downloadJSON};apply();
})();

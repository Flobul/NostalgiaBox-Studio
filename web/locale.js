const messages=__NBX_MESSAGES__;
const localeSelect=document.getElementById('uiLocale');
const browserLanguage=(navigator.language||'').split('-')[0].toLowerCase();
let locale=Object.hasOwn(messages,browserLanguage)?browserLanguage:'fr';
try{
 const saved=localStorage.getItem('nbx.ui.locale');
 if(Object.hasOwn(messages,saved))locale=saved;
}catch{ /* The language selector still works when storage is disabled. */ }
function t(source,params={}){
 const catalog=messages[locale];
 const s=Object.hasOwn(catalog,source)?catalog[source]:source;
 return s.replace(/\{(\w+)\}/g,(token,key)=>Object.hasOwn(params,key)?String(params[key]):token);
}
// Translate only known API messages. Never substitute arbitrary user-supplied values.
function apiError(message){
 if(typeof message!=='string')return '';
 const overlap=/^Deux programmes se chevauchent à (\d{2}:\d{2})\.$/.exec(message);
 if(overlap)return t('Deux programmes se chevauchent à {time}.',{time:overlap[1]});
 const empty=/^Chaîne (\d+) : aucune vidéo après filtrage\.$/.exec(message);
 if(empty)return t('Chaîne {number} : aucune vidéo après filtrage.',{number:empty[1]});
 const filtered=/^Chaîne (\d+) : des épisodes choisis sont exclus par les filtres\.$/.exec(message);
 if(filtered)return t('Chaîne {number} : des épisodes choisis sont exclus par les filtres.',{number:filtered[1]});
 const field=/^(Valeur hors limites|Choix inconnu) : (\w+)$/.exec(message);
 if(field)return field[1]==='Choix inconnu'?t('Choix inconnu : {key}',{key:field[2]}):t('Valeur hors limites : {key}',{key:field[2]});
 // Command output is never a translation key. Only the server's fixed labels and suffixes are localised.
 const command=/^(.+?)(?: \(code (-?\d+)\)\.| : (délai dépassé, vérifier l’état local|programme absent ou impossible à lancer)\.)$/.exec(message);
 if(command){
  const label=messages[locale]['command:'+command[1]];
  if(!label)return message;
  if(command[2])return t('{label} (code {code}).',{label,code:command[2]});
  return command[3].startsWith('délai')?t('{label} : délai dépassé, vérifier l’état local.',{label}):t('{label} : programme absent ou impossible à lancer.',{label});
 }
 return message.endsWith('.')||message==='Partage non monté'||message==='Source hors catalogue'?t(message):message;
}
// Register only static text and attributes, before any user or device data arrives.
const localized=[];
for(const el of document.querySelectorAll('[data-i18n]')){
 const source=el.textContent;localized.push(()=>{el.textContent=t(source)});
}
for(const attr of ['aria-label','placeholder'])for(const el of document.querySelectorAll('['+attr+']')){
 const source=el.getAttribute(attr);localized.push(()=>el.setAttribute(attr,t(source)));
}
function renderLanguage(){
 document.documentElement.lang=locale;localeSelect.value=locale;
 for(const render of localized)render();
}
localeSelect.addEventListener('change',()=>{
 if(!Object.hasOwn(messages,localeSelect.value))return;
 locale=localeSelect.value;renderLanguage();
 try{localStorage.setItem('nbx.ui.locale',locale)}catch{}
 if(location.protocol!=='https:')localOnly();
 else document.getElementById('loginError').textContent='';
});
renderLanguage();
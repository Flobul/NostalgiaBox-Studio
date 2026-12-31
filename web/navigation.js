// Only UI strings are localized. Channel names, folders and hardware IDs are opaque.
const tabs=[...document.querySelectorAll('nav [data-view]')];
const pages=tabs.map(b=>b.dataset.view);
const editorPages=[...document.querySelectorAll('#editFields > section')].map(e=>e.id);
const pageName=id=>$(id+'Tab').textContent;
const settingsByPage={
 programmes:{
  shuffle_seed:'Ordre du mélange (graine)',
  mixed_channels:'Création de chaînes mixtes',
  intermissions:'Publicités et jingles'
 },
 analysis:{
  scan_recursive:'Inclure les sous-dossiers',
  video_extensions:'Formats vidéo acceptés',
  auto_scan:'Détection des nouvelles vidéos'
 },
 playback:{
  start_channel:'Chaîne au démarrage',
  remember_last:'Retrouver la dernière chaîne',
  tune_in:'Comportement au changement de chaîne',
  start_offset_min:'Décalage minimum (s)',
  start_offset_max:'Décalage maximum (s)',
  save_interval:'Sauvegarde des positions (s)',
  cache_secs:'Durée du cache (s)',
  cache_mib:'Limite du cache (Mio)',
  preload:'Précharger l’épisode suivant',
  watchdog:'Relance après blocage (s)'
 },
 soundtrack:{
  audio_device:'Sortie audio',
  initial_volume:'Volume au démarrage (%)',
  volume_step:'Pas de volume (%)',
  language:'Piste audio préférée',
  subtitles:'Sous-titres'
 },
 image:{
  force_4_3:'Cadrer en 4:3',
  brightness:'Luminosité',
  contrast:'Contraste',
  saturation:'Saturation',
  gamma:'Gamma',
  hue:'Teinte',
  crt_enabled:'Effets du tube',
  crt_curvature:'Courbure',
  crt_corner_radius:'Coins arrondis',
  crt_vignette:'Vignettage',
  crt_scanlines:'Lignes de balayage',
  crt_scanline_intensity:'Intensité des lignes',
  crt_phosphor_mask:'Masque de phosphores RVB',
  crt_phosphor_intensity:'Intensité du masque',
  crt_glow:'Halo lumineux',
  crt_blur:'Flou',
  crt_noise:'Grain',
  crt_chromatic_aberration:'Aberration chromatique',
  crt_remote:'Profils CRT à distance'
 },
 display:{
  channel_bug_seconds:'Bandeau de chaîne (s)',
  osd_duration:'Volume et messages (s)',
  ui_font:'Police',
  ui_color:'Couleur du texte',
  ui_dim_color:'Segments éteints',
  ui_glow:'Halo du texte',
  now_next:'À suivre au zapping',
  art_guide:'Guide illustré',
  live_guide:'En ce moment',
  episode_browser:'Choix d’épisode sur la TV',
  transition:'Effet de transition',
  transition_duration:'Durée de l’effet (s)',
  bridge_seconds:'Maintien de l’image sans effet (s)'
 },
 sleep:{
  power_off_on_min_volume:'Veille à volume minimum',
  bedtime:'Mode coucher'
 },
 integrations:{
  google_home:'Commande vocale à distance'
 }
};
const settingNames=Object.assign({},...Object.values(settingsByPage));
const settingLabel=k=>t(settingNames[k]);
const selectedGroup=()=>$(view+'Tab').dataset.family;
let jumpTarget='';
function dirtyPages(){
 if(!draft||!data)return [];
 const changed=(a,b)=>JSON.stringify(a)!==JSON.stringify(b),out=new Set();
 // Renumbering and its schedule references are committed together on change.
 // Protect unfinished input from a scan refresh before the field loses focus.
 const number=$('chNumber');
 const editingNumber=number&&number===document.activeElement&&number.valueAsNumber!==draft.channels[focusIndex]?.number;
 if(editingNumber||changed(draft.channels,data.channels))out.add('programmes');
 if(changed(draft.schedule,data.schedule))out.add('schedule');
 for(const [id,settings] of Object.entries(settingsByPage)){
  if(Object.keys(settings).some(k=>changed(draft.options[k],data.options[k])))out.add(id);
 }
 return [...out];
}
function draftScope(){
 const ids=new Set(dirtyPages());if(cataloguePending)ids.add('analysis');
 return [...ids].map(pageName).join(', ');
}
function pendingText(){
 const parts=[];
 if(dirty||cataloguePending)parts.push(t('Brouillon : {pages}',{pages:draftScope()}));
 if(featureDirty())parts.push(t('Options TV : {pages}',{pages:featureScope()}));
 return parts.join(' · ');
}
// The directory and shortcuts open existing pages, never a second set of controls.
const shortcuts=[...$('quick').querySelectorAll('[data-shortcut]')];
const filters=[...$('filters').querySelectorAll('button')];
const descriptions=()=>({
 remote:t('Changer de chaîne, régler le volume et capturer l’image de la TV'),
 programmes:t('Composition des chaînes, ordre et sélection des épisodes'),
 schedule:t('Programmer des changements de chaîne au fil de la semaine'),
 catalogue:t('Parcourir les vidéos indexées et retrouver un épisode'),
 analysis:t('Recherche des vidéos et formats acceptés'),
 storage:t('Sources vidéo, disques et partages réseau'),
 playback:t('Démarrage, reprise et lecture réseau'),
 soundtrack:t('Sortie audio, volume et langues'),
 image:t('Format, couleurs et effets du tube'),
 display:t('Bandeaux, menus et transitions'),
 infra:t('Identifier une touche et modifier son affectation'),
 sleep:t('Mise en veille et mode coucher'),
 access:t('Gérer la session et changer de clé'),
 integrations:t('Pilotage externe du lecteur'),
 updates:t('Consulter les versions du lecteur et du système'),
 information:t('Vérifier le lecteur, le réseau et les périphériques'),
 backups:t('Revenir à la configuration précédente')
});
let studioAccess=false,category='',indexError='';
function resetDirectory(){
 studioAccess=false;category='';
 $('quick').hidden=$('logout').hidden=true;
 $('uiLocale').hidden=false;text('playerStatus',t('Accès local'));
 $('directory').replaceChildren();text('count','');text('pendingSummary','');
}
function syncNavigation(){
 const busy=locked||featureBusy,index=view==='menus',group=index?'':selectedGroup();
 $('quick').hidden=$('navigation').hidden=!studioAccess;
 $('indexIntro').hidden=$('filters').hidden=$('count').hidden=$('directory').hidden=!index;
 $('destinations').hidden=index||view==='remote';$('jump').disabled=busy;
 // A language change never rebuilds an active edit, an IR listener or a maintenance form.
 $('uiLocale').hidden=!!state&&!index&&view!=='access';
 $('uiLocale').disabled=busy||!!key&&!state||!!$('captureFrame')?.dataset.busy;
 for(const b of shortcuts){
  b.disabled=busy;
  b.classList.toggle('active',b.dataset.shortcut===view);
  if(index&&b.id==='menusTab')b.setAttribute('aria-current','page');else b.removeAttribute('aria-current');
 }
 for(const b of tabs){
  b.disabled=busy;b.hidden=b.dataset.family!==group;
  if(b.dataset.view===view)b.setAttribute('aria-current','page');else b.removeAttribute('aria-current');
 }
 const summary=pendingText();$('pendingSummary').hidden=!summary;text('pendingSummary',summary);
}
function clearSearch(){
 $('jump').value='';$('matches').replaceChildren();$('matches').hidden=true;
}
function resetNavigation(){indexError='';jumpTarget='';category='';clearSearch()}
function focusSetting(){
 if(!jumpTarget)return;
 const el=$(jumpTarget);
 if(!el||!el.closest('#editor')||el.matches(':disabled'))return;
 for(let node=el.parentElement;node;node=node.parentElement)if(node.tagName==='DETAILS')node.open=true;
 jumpTarget='';el.focus({preventScroll:true});el.scrollIntoView({block:'center'});
}
function goToSetting(id,k){
 openView(id);
 if(view!==id)return;
 jumpTarget=featureKeys.includes(k)?'feature_'+k:k==='video_extensions'?'formats':k;
 focusSetting();
}
function settingValue(k){
 const value=featureKeys.includes(k)?featureDraft?.[k]:draft?.options[k];
 if(value===undefined)return '—';
 if(typeof value==='boolean')return value?t('Activé'):t('Désactivé');
 if(Array.isArray(value))return value.join(', ');
 if(value===null)return k==='shuffle_seed'?t('Aléatoire'):k==='start_channel'?t('Première chaîne'):'—';
 if(k==='start_channel'){
  const channel=draft.channels.find(c=>c.number===value);if(channel)return channelLabel(channel);
 }
 if(typeof value==='number')return value.toLocaleString(locale,{maximumFractionDigits:4});
 if(value==='auto')return t('Automatique');
 if(k==='language'||k==='subtitles')return ({fr:t('Français'),en:t('Anglais'),de:t('Allemand'),it:t('Italien'),es:t('Espagnol'),ja:t('Japonais'),no:t('Désactivés')})[value]??value;
 if(k==='tune_in')return ({resume:t('Reprise par chaîne'),random:t('Départ décalé'),broadcast:t('Diffusion continue simulée')})[value]??value;
 if(k==='transition')return ({none:t('Sans effet'),static:t('Neige'),glitch:t('Parasites numériques')})[value]??value;
 return String(value);
}
const fold=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLocaleLowerCase(locale);
const fieldName=k=>k==='google_home'?'voice_control':k;
function matchedPages(query,filter){
 const q=fold(query.trim()),info=descriptions(),out=[];
 for(const tab of tabs){
  const {view:id,family}=tab.dataset;
  if(filter&&family!==filter)continue;
  const group=filters.find(b=>b.dataset.group===family).textContent;
  const keys=Object.keys(settingsByPage[id]||{});
  const hit=fold([group,pageName(id),info[id]].join(' ')).includes(q);
  const matches=keys.filter(k=>hit||fold(settingLabel(k)+' '+fieldName(k)).includes(q));
  if(hit||matches.length)out.push({id,group,info:info[id],keys:matches});
 }
 return out;
}
function drawDirectory(){
 if(view!=='menus'||!studioAccess)return;
 const query=$('jump').value,root=$('directory');root.replaceChildren();
 for(const b of filters)b.setAttribute('aria-pressed',String((b.dataset.group||'')===category));
 const rows=matchedPages(query,category);let count=0;
 for(const {id,group,info,keys} of rows){
  const card=E('article','indexCard');
  const link=btn(pageName(id),()=>openView(id),'pageLink');link.dataset.open=id;
  put(card,E('div','kicker',group),put(E('h2'),link),E('p',keys.length?'subhead':'hint',info));
  for(const k of keys){
   const row=btn('',()=>goToSetting(id,k),'indexRow');row.dataset.opt=k;
   const label=put(E('span','',settingLabel(k)),E('small','',fieldName(k)));
   put(row,label,E('bdi','value',settingValue(k)),E('span','editLink',t('Modifier')+' →'));
   card.append(row);count++;
  }
  root.append(card);
 }
 const counts={count,total:Object.keys(settingNames).length,pages:rows.length};
 text('count',rows.length===1?t('{count} / {total} réglages · 1 page',counts):t('{count} / {total} réglages · {pages} pages',counts));
 if(indexError)directoryError(indexError);
 if(!rows.length)root.append(note(t('Aucun réglage trouvé.')));
 if(query||category)root.append(btn(t('Tout afficher'),()=>{resetNavigation();drawDirectory();$('jump').focus()}));
}
function directoryError(message){
 indexError=message;$('indexError')?.remove();
 const retry=btn(t('Réessayer'),()=>openView('menus'));
 const box=block('indexCard',E('p','notice',message),retry);box.id='indexError';$('directory').prepend(box);
}
function searchSettings(){
 if(view==='menus'){drawDirectory();return}
 const q=$('jump').value.trim(),root=$('matches');root.hidden=!q;root.replaceChildren();if(!q)return;
 for(const {id,keys} of matchedPages(q,'')){
  const prefix=pageName(id);
  if(!keys.length||fold(prefix).includes(fold(q)))root.append(btn(prefix,()=>openView(id)));
  for(const k of keys)root.append(btn(prefix+' › '+settingLabel(k),()=>goToSetting(id,k)));
 }
 if(!root.childElementCount)root.append(note(t('Aucun réglage trouvé.')));
}
$('jump').addEventListener('input',searchSettings);
$('jump').addEventListener('keydown',e=>{
 if(e.key==='Escape'){e.preventDefault();clearSearch();drawDirectory()}
 if(e.key==='Enter'){
  const first=$('directory').querySelector('article');
  if(view==='menus'&&$('jump').value.trim())(first?.querySelector('[data-opt]')||first?.querySelector('[data-open]'))?.click();
  else $('matches').querySelector('button')?.click();
 }
});
for(const b of filters)b.addEventListener('click',()=>{category=b.dataset.group||'';drawDirectory()});
for(const b of shortcuts)b.addEventListener('click',()=>{
 const id=b.dataset.shortcut;if(id!==view||id==='menus')openView(id);
});
for(const b of tabs)b.addEventListener('click',()=>{if(b.dataset.view!==view)openView(b.dataset.view)});
function mediaName(ep){
 const m=ep?.meta;
 return m?.title?[m.title,m.episode,m.subtitle].filter(Boolean).join(' · '):ep?.title;
}
function mediaText(ep){
 const m=ep.meta||{};
 return [ep.title,mediaName(ep),m.year,m.genre,m.quality,m.original].filter(Boolean).join(' ').toLocaleLowerCase(locale);
}
function mediaFilters(videos,refresh){
 const choices=(key,caption)=>[['',caption],...[...new Set(videos.flatMap(e=>(e.meta?.[key]||'').split(',').map(s=>s.trim())).filter(Boolean))].sort((a,b)=>a.localeCompare(b,locale)).map(s=>[s,s])];
 const genre=pick('filterGenre','',choices('genre',t('Tous les genres')),refresh);
 const year=pick('filterYear','',choices('year',t('Toutes les années')),refresh);
 return {node:block('split',label(t('Genre'),genre),label(t('Année'),year)),
  test:ep=>(!year.value||ep.meta?.year===year.value)&&(!genre.value||ep.meta?.genre?.split(',').some(g=>g.trim()===genre.value))};
}
function automaticMetadata(apply){
 const status=hint(t('Chargement')),toggle=btn(t('Activer'),()=>update(true),'primary','metadataSwitch');
 const credit=hint('');
 function link(name,url){
  const a=E('a','',name);a.href=url;a.target='_blank';a.rel='noopener noreferrer';return a;
 }
 credit.append(link('Wikidata · CC0','https://www.wikidata.org/'),' / ',link('TVmaze','https://www.tvmaze.com/'),
   ' · ',link('CC BY-SA 4.0','https://creativecommons.org/licenses/by-sa/4.0/'),
   ' · ',t('Textes TVmaze sans balises, parfois abrégés.'));
 const box=sheet(t('Fiches automatiques'),hint(t('Sans compte ni clé. Les nouvelles vidéos et les fiches vierges sont traitées en arrière-plan. Les corrections sont conservées.')),
   block('buttons',toggle),status,credit);
 status.setAttribute('role','status');toggle.disabled=true;
 let enabled=false,timer,serial=0;
 async function update(change=false){
  if(change&&!enabled&&!confirm(t('Autoriser les recherches automatiques ? Studio envoie le titre déduit, l’année et le numéro d’épisode à TVmaze ou Wikimedia et, si une clé est enregistrée, à TMDB. Aucun fichier vidéo n’est transmis.')))return;
  const request=++serial;
  clearTimeout(timer);if(change)toggle.disabled=true;
  try{
   const r=await api('metadata',change?{enabled:!enabled}:{op:'status'});
   if(!box.isConnected||request!==serial)return;
   enabled=r.enabled;toggle.disabled=false;toggle.setAttribute('aria-pressed',String(enabled));
   toggle.textContent=enabled?t('Désactiver'):t('Activer');
   status.textContent=enabled?[r.running?t('Recherche en cours'):t('Activé'),
    t('À traiter : {pending} · Sans correspondance sûre : {unmatched} · Erreurs : {errors}',r)].join(' · '):t('Désactivé');
   if(r.saved!==data.metadataSaved&&!$('mediaDialog')&&(r.saved||data.metadataSaved!=null)){
    const result=await api('studio');
    if(!box.isConnected||request!==serial||$('mediaDialog'))return;
    if(result.revision===data.revision){
     const changes=Object.create(null);
     for(const ep of Object.values(result.library).flat())if(ep.meta?.automatic)changes[ep.id]=ep.meta;
     apply(changes,true);data.metadataSaved=r.saved;
    }
   }
  }catch(e){if(!e.obsolete&&request===serial){status.textContent=e.message;toggle.disabled=false}}
  finally{if(request===serial&&box.isConnected)timer=setTimeout(()=>{if(box.isConnected)update()},enabled?5000:30000)}
 }
 update();return box;
}
function tmdbSettings(){
 const box=E('details','sheet'),summary=E('summary'),status=hint('');
 box.id='tmdbSettings';status.setAttribute('role','status');box.append(summary);
 const field=input('password','tmdbKey','',value=>{save.disabled=!value.trim()},
   {autocomplete:'new-password',maxLength:1024,spellcheck:false,autocapitalize:'none'});
 const save=btn(t('Enregistrer la clé'),()=>change(false),'primary','tmdbSave');
 const clear=btn(t('Retirer la clé'),()=>change(true),'flat','tmdbClear');
 const controls=block('stack',label(t('Clé API v3 ou jeton de lecture TMDB'),field),
   hint(t('Facultatif. Si vous activez les fiches automatiques, Studio essaie TMDB en priorité.')),
   block('buttons',save,clear));
 box.append(controls,status);
 function render(){
  summary.textContent=data.lookup?t('TMDB · clé configurée'):t('TMDB · ajouter une clé API');
  field.value='';save.disabled=true;clear.hidden=!data.lookup;controls.hidden=!!data.tmdb_managed;
  if(data.tmdb_managed)status.textContent=t('Cette clé est gérée par le système.');
 }
 async function change(remove){
  if(remove&&!confirm(t('Retirer la clé TMDB ? Les fiches seront conservées.')))return;
  const payload=remove?{op:'clear',confirm:true}:{op:'save',key:field.value.trim()};
  field.value='';save.disabled=true;controls.inert=true;status.textContent=t('Chargement');
  try{
   const result=await api('tmdb',payload);
   if(!data)return;
   data.lookup=result.lookup;data.tmdb_managed=result.tmdb_managed;
   render();status.textContent=data.lookup?t('Clé enregistrée.'):t('Clé retirée.');
  }catch(e){if(!e.obsolete)status.textContent=e.status===503?t('Stockage de la clé indisponible sur ce lecteur.'):e.message}
  finally{controls.inert=false}
 }
 box.addEventListener('toggle',()=>{if(!box.open){field.value='';save.disabled=true}});
 render();return box;
}
function drawCatalogue(){
 const list=block('list'),counter=hint(''),notice=hint('');let limit=50;
 const source=Object.keys(data.cached_library||{}).length?data.cached_library:data.library;
 const entries=Object.entries(source).flatMap(([folder,rows])=>rows.map(ep=>({folder,ep})));
 const reset=()=>{limit=50;list.scrollTop=0;render()};
 const search=input('search','catalogueQuery','',reset,{placeholder:t('Titre, saison, numéro…'),autocomplete:'off'});
 const stateFilter=pick('mediaFilter','',[['',t('Toutes les vidéos')],['missing',t('Fiches incomplètes')],['automatic',t('Fiches automatiques')],['manual',t('Fiches enregistrées')],['sample',t('Extraits')]],reset);
 const filters=mediaFilters(entries.map(x=>x.ep),reset);
 notice.setAttribute('role','status');
 function row({folder,ep}){
  const m=ep.meta||{},name=mediaName(ep);
  const line=put(E('article','catalogueRow'),block('mediaMain',E('bdi','mediaName',name),
    E('bdi','hint',[folder,m.year,m.quality,m.genre,m.minutes?m.minutes+' min':'',m.sample?t('Extrait'):''].filter(Boolean).join(' · '))));
  const open=btn(t('Fiche'),()=>editMedia(ep,folder,apply),'mediaEdit');
  open.setAttribute('aria-label',t('Fiche')+' · '+name);line.append(open);
  if(m.art){
   const image=E('img','mediaThumb');image.alt='';image.hidden=true;line.prepend(image);
   const watch=new IntersectionObserver(events=>{
    if(!events.some(e=>e.isIntersecting))return;watch.disconnect();
    mediaThumbQueue=mediaThumbQueue.then(async()=>{
     if(!image.isConnected)return;
     const r=await api('media',{op:'get',id:ep.id});
     if(r.image&&image.isConnected){image.src='data:image/jpeg;base64,'+r.image;image.hidden=false}
    }).catch(()=>{});
   },{root:list});watch.observe(image.parentElement);
  }
  return line;
 }
 function apply(changes,background=false){
  for(const {ep} of entries)if(Object.hasOwn(changes,ep.id)&&(!background||changes[ep.id].revision>(ep.meta?.revision||0)))ep.meta=changes[ep.id];
  notice.textContent=background?t('Fiches automatiques : {count}',{count:entries.filter(({ep})=>ep.meta?.automatic).length}):t('Fiche enregistrée sur la box.');
  const newer=mediaFilters(entries.map(x=>x.ep),reset);
  for(const select of newer.node.querySelectorAll('select')){
   const current=filters.node.querySelector('#'+select.id);const wanted=current.value;
   current.replaceChildren(...select.options);current.value=wanted;if(current.selectedIndex<0)current.selectedIndex=0;
  }
  render();
 }
 function render(){
  const q=search.value.trim().toLocaleLowerCase(locale),mode=stateFilter.value;
  const rows=entries.filter(({folder,ep})=>filters.test(ep)&&(!mode||(mode==='missing'?!ep.meta?.complete:ep.meta?.[mode]))&&
    (!q||folder.toLocaleLowerCase(locale).includes(q)||mediaText(ep).includes(q)));
  counter.textContent=t('Vidéos : {count} / {total}',{count:rows.length,total:entries.length});
  list.replaceChildren(...rows.slice(0,limit).map(row));
  if(!rows.length)list.append(hint(t('Aucune vidéo trouvée.')));
  if(rows.length>limit)list.append(btn(t('Voir la suite'),()=>{limit+=50;render()}));
 }
 const purge=btn(t('Vider le cache des affiches'),async()=>{
  if(!confirm(t('Supprimer les affiches locales ? Les fiches et les vidéos seront conservées.')))return;
  purge.disabled=true;
  try{await api('media',{op:'purge',confirm:true});for(const {ep} of entries)if(ep.meta)ep.meta.art=false;
   render();notice.textContent=t('Cache des affiches vidé.')}
  catch(e){if(!e.obsolete)notice.textContent=e.message}finally{purge.disabled=false}
 },'flat');
 render();$('catalogue').replaceChildren(heading(t('Catalogue'),data.scan_error||source!==data.library?t('Source indisponible. Le dernier catalogue connu est affiché.'):t('Vidéos indexées, y compris les dossiers sans chaîne.')),
  automaticMetadata(apply),tmdbSettings(),sheet(t('Vidéos'),block('split',label(t('Rechercher une vidéo'),search),label(t('Afficher'),stateFilter)),filters.node,
   block('bar',counter,notice),list,block('buttons',btn(t('Analyser les dossiers'),()=>openView('analysis')),btn(t('Modifier les chaînes'),()=>openView('programmes')),purge)));
}
let mediaThumbQueue=Promise.resolve();
async function editMedia(ep,folder,apply){
 if($('mediaDialog'))return;
 const dialog=E('dialog'),status=hint(t('Chargement')),form=block('stack');dialog.id='mediaDialog';
 dialog.setAttribute('aria-labelledby','mediaHeading');status.setAttribute('role','status');
 const title=E('h3','',mediaName(ep));title.id='mediaHeading';
 let changed=false,busy=false;
 function canClose(){return !busy&&(!changed||confirm(t('Abandonner les modifications de cette fiche ?')))}
 const close=btn(t('Fermer'),()=>{if(canClose())dialog.close()},'flat');
 dialog.addEventListener('cancel',e=>{if(!canClose())e.preventDefault()});
 dialog.addEventListener('close',()=>dialog.remove());
 dialog.addEventListener('click',e=>{if(e.target===dialog&&canClose())dialog.close()});
 dialog.append(block('sheet',block('bar',title,close),put(E('details','mediaPath'),E('summary','',t('Fichier')),E('bdi','hint',folder+' / '+ep.title)),form,status));
 document.body.append(dialog);dialog.showModal();
 try{
  const current=await api('media',{op:'get',id:ep.id});if(!dialog.open)return;
  const fields={},grid=block('split'),preview=E('img','mediaPoster'),results=block('stack');
  let image,series=false;
  function display(raw){preview.hidden=!raw;if(raw)preview.src='data:image/jpeg;base64,'+raw;else preview.removeAttribute('src')}
  preview.alt=t('Affiche');display(current.image);
  const properties=[['title',t('Titre'),160],['original',t('Titre original'),160],['year',t('Année'),4],['episode',t('Épisode (S01E01)'),10],['subtitle',t('Titre de l’épisode'),160],['genre',t('Genres'),128],['date',t('Date (AAAA-MM-JJ)'),10],['minutes',t('Durée (min)'),4],['cast',t('Distribution'),400],['rating',t('Note et source'),48],['certificate',t('Classification'),64],['reference',t('Référence'),64],['overview',t('Résumé'),2500]];
  for(const [key,name,maxLength] of properties){
   const el=key==='overview'?E('textarea'):E('input');el.id='media-'+key;el.maxLength=maxLength;el.value=current.fields[key]||'';
   fields[key]=el;el.oninput=()=>{changed=true};grid.append(label(name,el));
  }
  async function transact(action){
   if(busy)return;busy=true;close.disabled=true;form.inert=true;status.textContent=t('Chargement');
   try{await action();status.textContent=''}catch(e){if(!e.obsolete){status.textContent=e.message;status.scrollIntoView({block:'nearest'})}}
   finally{form.inert=false;close.disabled=false;busy=false}
  }
  form.append(hint(t('Vous pouvez corriger les informations proposées. Vos modifications ont priorité.')));
  if(data.lookup){
   const provider=pick('mediaKind',fields.episode.value?'tv':'movie',[['movie',t('Film')],['tv',t('Série')]],()=>results.replaceChildren());
   const find=btn(t('Rechercher sur TMDB'),()=>transact(async()=>{
    const kind=provider.value,query=fields.title.value.trim(),year=fields.year.value,episode=kind==='tv'?fields.episode.value:'';
    if(!confirm(t('Envoyer à TMDB uniquement ces critères : {q} ?',{q:[query,year,episode].join(' ')})))return;
    results.replaceChildren();const r=await api('lookup',{op:'search',kind,title:query,year});
    if(!r.results.length)results.append(hint(t('Aucun résultat.')));
    for(const entry of r.results)results.append(btn([entry.title,entry.date].join(' · '),()=>transact(async()=>{
     const match=await api('lookup',{op:'details',kind,id:entry.id,episode});
     if(!dialog.open||!confirm(t('Remplir la fiche avec ce résultat ? Vérifiez-la avant de l’enregistrer.')))return;
     for(const [k,v] of Object.entries(match.fields))if(Object.hasOwn(fields,k))fields[k].value=v;
     if(match.image){image=match.image;display(image)}changed=true;results.replaceChildren();
    })));
   }));
   form.append(block('buttons',provider,find),results,hint('This product uses the TMDB API but is not endorsed or certified by TMDB.'));
  }else form.append(hint(t('TMDB non configuré. Les fiches automatiques fonctionnent aussi sans clé.')));
  const upload=E('input');upload.type='file';upload.accept='image/jpeg';
  upload.onchange=()=>transact(async()=>{
   const file=upload.files[0];upload.value='';if(!file)return;
   if(file.size>65536||file.type!=='image/jpeg')throw Error(t('Sélectionnez un JPEG de 64 Kio maximum.'));
   image=btoa(Array.from(new Uint8Array(await file.arrayBuffer()),n=>String.fromCharCode(n)).join(''));display(image);changed=true;
  });
  form.append(block('buttons',preview,label(t('Affiche JPEG · 64 Kio max.'),upload),btn(t('Retirer l’affiche'),()=>{image=null;display(null);changed=true},'flat')),grid);
  if(current.meta.episode)form.append(flag(t('Appliquer les informations communes aux autres épisodes de cette série dans ce dossier'),false,v=>{series=v}));
  const save=btn(t('Enregistrer la fiche'),()=>transact(async()=>{
   const values=Object.fromEntries(Object.entries(fields).map(([k,el])=>[k,el.value.trim().replace(/\s+/g,' ')]));
   if(!values.title)throw Error(t('Indiquez un titre.'));
   const r=await api('media',{op:'save',id:ep.id,revision:current.meta.revision,fields:values,scope:series?'series':'one',image});
   apply(r.changes);dialog.close();
  }),'primary','mediaSave');
  save.disabled=!data.media_ready;status.textContent=save.disabled?t('Base locale indisponible.') : '';
  form.append(block('buttons',save,btn(t('Annuler'),()=>{if(canClose())dialog.close()})));
 }catch(e){if(!e.obsolete)status.textContent=e.message}
}
// The catalog is already localized when this handler runs. Keep drafts and captured images.
localeSelect.addEventListener('change',()=>{
 if(!state||!studioAccess)return;
 startExtensions();maintenanceStop?.localize();
 $('information').replaceChildren();text('commandError','');
 if($('jump').value)searchSettings();
 accept(state);drawDirectory();
});

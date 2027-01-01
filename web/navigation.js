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
 if(stDirty)parts.push(pageName('policies'));
 if(dirty||cataloguePending)parts.push(t('Brouillon : {pages}',{pages:draftScope()}));
 if(featureDirty())parts.push(t('Options TV : {pages}',{pages:featureScope()}));
 return parts.join(' · ');
}
const categories=[...$('quick').querySelectorAll('[data-group]')];
const categorySelect=$('categorySelect');
function localizeCategories(){
 categorySelect.replaceChildren(...categories.map(b=>new Option(b.textContent,b.dataset.group)));
}
localizeCategories();
localeSelect.addEventListener('change',localizeCategories);
const descriptions=()=>({
 epg:t('Guide des programmes sur trois heures'),
 policies:t('Rotation, jingles, logo, commandes, temps d’écran'),
 watch:t('Historique et statistiques de visionnage'),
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
 infra:t('Touches IR')+' · '+t('Identifier une touche et modifier son affectation'),
 sleep:t('Mise en veille et mode coucher'),
 access:t('Gérer la session et changer de clé'),
 network:t('Interfaces réseau, configuration IPv4 et accès HTTPS'),
 integrations:t('Pilotage externe du lecteur · API locale'),
 updates:t('Consulter les versions du lecteur et du système'),
 information:t('Vérifier le lecteur, le réseau et les périphériques'),
 backups:t('Exporter, importer ou restaurer la configuration')
});
let studioAccess=false;
function resetStudioAccess(){
 studioAccess=false;
 $('toolbar').hidden=$('navigation').hidden=$('logout').hidden=true;
 $('uiLocale').hidden=false;text('playerStatus',t('Accès local'));text('pendingSummary','');
}
function syncNavigation(){
 const busy=locked||featureBusy||stBusy,group=selectedGroup();
 $('toolbar').hidden=!studioAccess;
 $('navigation').hidden=!studioAccess||view==='remote';
 $('jump').disabled=categorySelect.disabled=busy;
 // A language change never rebuilds an active edit, an IR listener or a maintenance form.
 $('uiLocale').hidden=!!state&&(!studioAccess||view!=='remote'&&view!=='access');
 $('uiLocale').disabled=busy||!!key&&!state||!!$('captureFrame')?.dataset.busy;
 categorySelect.value=group;
 for(const b of categories){
  b.disabled=busy;
  if(b.dataset.group===group)b.setAttribute('aria-current','true');else b.removeAttribute('aria-current');
 }
 for(const b of tabs){
  b.disabled=busy;b.hidden=b.dataset.family!==group;
  if(b.dataset.view===view)b.setAttribute('aria-current','page');else b.removeAttribute('aria-current');
 }
 const summary=pendingText();$('pendingSummary').hidden=!summary;text('pendingSummary',summary);
}
function clearSearch(){
 clearTimeout(searchDelay);
 $('jump').value='';$('matches').replaceChildren();$('matches').hidden=true;
}
function resetNavigation(){jumpTarget='';clearSearch()}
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
const fold=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLocaleLowerCase(locale);
const fieldName=k=>k==='google_home'?'voice_control':k;
function searchSettings(){
 clearTimeout(searchDelay);
 const q=fold($('jump').value.trim()),root=$('matches'),info=descriptions();
 root.hidden=!q;root.replaceChildren();if(!q||!studioAccess)return;
 const pageHits=[],settingHits=[],hit=s=>q.split(/\s+/).every(word=>fold(s).includes(word));
 for(const tab of tabs){
  const {view:id,family}=tab.dataset;
  const group=categories.find(b=>b.dataset.group===family).textContent;
  const prefix=pageName(id);
  if(hit([group,prefix,info[id]].join(' '))){
   pageHits.push(btn(group+' › '+prefix,()=>openView(id)));
  }
  for(const k of Object.keys(settingsByPage[id]||{})){
   if(hit(settingLabel(k)+' '+fieldName(k))){
    settingHits.push(btn(prefix+' › '+settingLabel(k),()=>goToSetting(id,k)));
   }
  }
 }
 if(pageHits.length)root.append(note(t('Pages')),...pageHits);
 if(settingHits.length)root.append(note(t('Réglages')),...settingHits);
 const extra=block('searchExtra',hint(t('Recherche…')));root.append(extra);
 searchDelay=setTimeout(()=>searchMedia(extra,$('jump').value.trim()),220);
}
const jumpBox=$('jump').closest('.jump');
$('jump').addEventListener('input',searchSettings);
jumpBox.addEventListener('keydown',e=>{
 if(e.key==='Escape'){e.preventDefault();clearSearch();$('jump').focus()}
 if(e.target===$('jump')&&e.key==='Enter'){e.preventDefault();$('matches').querySelector('button')?.click()}
});
document.addEventListener('pointerdown',e=>{if(!$('matches').hidden&&!jumpBox.contains(e.target))clearSearch()});
document.addEventListener('focusin',e=>{if(!$('matches').hidden&&!jumpBox.contains(e.target))clearSearch()});
function openCategory(group){
 if(group!==selectedGroup())openView(tabs.find(b=>b.dataset.family===group).dataset.view);
}
for(const b of categories)b.addEventListener('click',()=>openCategory(b.dataset.group));
categorySelect.addEventListener('change',()=>openCategory(categorySelect.value));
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
 const language=pick('tmdbLanguage','fr',Array.from(localeSelect.options,o=>[o.value,o.textContent]),v=>update(false,v));
 language.disabled=true;
 function link(name,url){
  const a=E('a','',name);a.href=url;a.target='_blank';a.rel='noopener noreferrer';return a;
 }
 credit.append(link('Wikidata · CC0','https://www.wikidata.org/'),' / ',link('TVmaze','https://www.tvmaze.com/'),
   ' · ',link('CC BY-SA 4.0','https://creativecommons.org/licenses/by-sa/4.0/'),
   ' · ',t('Textes TVmaze sans balises, parfois abrégés.'));
 const box=sheet(t('Fiches automatiques'),hint(t('Sans compte ni clé. Les nouvelles vidéos et les fiches vierges sont traitées en arrière-plan. Les corrections sont conservées.')),
   block('buttons',toggle),status,credit,
   label(t('Langue des fiches TMDB'),language),hint(t('Pour les prochaines recherches manuelles et automatiques sur ce lecteur. Les fiches existantes restent inchangées.')));
 status.setAttribute('role','status');toggle.disabled=true;
 let enabled=false,timer,serial=0,previous='fr';
 async function update(change=false,selected=null){
  if(change&&!enabled&&!confirm(t('Autoriser les recherches automatiques ? Studio envoie le titre déduit, l’année et le numéro d’épisode à TVmaze ou Wikimedia et, si une clé est enregistrée, à TMDB. Aucun fichier vidéo n’est transmis.')))return;
  const request=++serial;
  clearTimeout(timer);if(change||selected)toggle.disabled=language.disabled=true;
  try{
   const r=await api('metadata',selected?{tmdb_language:selected}:change?{enabled:!enabled}:{op:'status'});
   if(!box.isConnected||request!==serial)return;
   previous=r.tmdb_language;language.value=previous;language.disabled=false;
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
  }catch(e){if(!e.obsolete&&request===serial){status.textContent=e.message;language.value=previous;toggle.disabled=language.disabled=false}}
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
function localApi(){
 const code=(text,cls='')=>E('pre',cls,text);
 const example=(name,...body)=>put(E('details'),E('summary','',name),block('stack',...body));
 const volume='{"action":"volume","value":25}';
 const feedback=hint('');feedback.setAttribute('role','status');
 const kit=btn(t('Télécharger le kit Jeedom'),async()=>{
  kit.disabled=true;feedback.textContent=t('Chargement');
  try{
   const {zip}=await api('jeedom-kit');if(!kit.isConnected)return;
   const link=E('a');link.download='NostalgiaBox-Jeedom.zip';
   link.href=URL.createObjectURL(new Blob([Uint8Array.from(atob(zip),c=>c.charCodeAt(0))],{type:'application/zip'}));
   try{link.click()}finally{setTimeout(()=>URL.revokeObjectURL(link.href),1000)}
   feedback.textContent='';
  }catch(e){report(e,feedback)}finally{kit.disabled=false}
 },'primary','jeedomKit');
 return sheet(t('API locale'),note(t('Consultez l’état du lecteur et pilotez la lecture depuis votre serveur domotique, sans service vocal.')),code(location.origin),
  example(t('1 · Autoriser le serveur domotique'),note(t('NBX_ALLOW est la liste des adresses IP autorisées à joindre le lecteur. Si le serveur y figure déjà, ne changez rien. Sinon, ajoutez son IP suivie de /32, séparée des autres par une virgule. Gardez les adresses existantes.')),hint(t('Sur le lecteur, ce réglage se trouve dans /etc/nostalgiabox/studio.env ou dans la configuration du service nbxweb. Une modification nécessite de redémarrer ce service.'))),
  example(t('2 · Trouver la clé de pilotage'),note(t('Cette clé appartient au lecteur. Ce n’est ni la clé API de Jeedom, ni la clé d’administration, ni le code à six chiffres. Elle permet de consulter l’état et de piloter la lecture.')),note(t('Sur le mini-PC, la ligne LoadCredential=automation: indique le fichier à transférer. Cette commande affiche son chemin, pas son contenu.')),code("systemctl cat nbxweb.service | grep '^LoadCredential=automation:/'"),hint(t('Selon l’installation : /etc/nbxweb/jeedom.token ou /etc/nostalgiabox/automation. Ne créez pas de nouvelle clé.'))),
  block('buttons',kit),feedback,hint(t('Le ZIP contient le client PHP et le certificat public de ce lecteur. Il ne contient aucune clé secrète. Vérifiez le certificat auprès du lecteur avant de lui faire confiance.')),
  example(t('Accès et commandes HTTP'),
   note(t('Pour chaque requête, remplacez <AUTOMATION> par le contenu du fichier de clé, jamais par son chemin. Gardez la vérification HTTPS active. Ne mettez pas la clé dans une URL ou un journal.')),
   code('Authorization: Bearer <AUTOMATION>'),
   code('GET /api/state'),note(t('Lisez d’abord l’état JSON : status, standby (veille), channel (chaîne), volume et muted (son coupé).')),
   code('POST /api/command\nContent-Type: application/json\n\n'+volume),note(t('Cette commande règle le volume à 25 % et réactive le son. En cas de succès, le lecteur renvoie son état (HTTP 200).')),
   hint(t('Avec value : volume (entier de 0 à 100) ou channel (numéro de chaîne existant). Sans value : up, down, last, info, mute ou standby.')),code('{"action":"info"}'),hint(t('Les commandes mute et standby inversent l’état actuel. En veille, seule standby est acceptée (sinon HTTP 409). Après un délai dépassé, relisez l’état avant de réessayer.'))),
  example(t('Jeedom · bloc code de scénario'),
   note(t('Sur le serveur Jeedom, créez /etc/jeedom/nostalgiabox/ hors du site web. Décompressez-y NostalgiaBox.php et NostalgiaBox.crt.')),note(t('Copiez séparément le fichier de clé du mini-PC par SSH dans ce même dossier sous le nom automation. Seuls le compte PHP de Jeedom et son administrateur doivent pouvoir le lire.')),hint(t('Dans un bloc code de scénario, commencez par lire l’état. Le dernier bloc est facultatif : il règle le volume et réactive le son.')),
   code(`$dir = '/etc/jeedom/nostalgiabox';
require_once $dir . '/NostalgiaBox.php';
$key = trim(file_get_contents($dir . '/automation'));
$tv = new NostalgiaBox($key, '${location.hostname}', ${location.port||443});
$state = $tv->state();
$scenario->setLog('NostalgiaBox : ' . $state['status']);

// if (!$state['standby']) { $tv->command('volume', 25); }`,'apiPHP')),
  example(t('Home Assistant · commande REST'),
   note(t('Dans secrets.yaml, remplacez uniquement <AUTOMATION>. Gardez ce fichier privé.')),code('nbx_authorization: "Bearer <AUTOMATION>"'),
   note(t('Ajoutez la commande dans configuration.yaml. Après redémarrage de Home Assistant, lancez l’action rest_command.nbx_volume lorsque le lecteur est allumé.')),
   code(`rest_command:
  nbx_volume:
    url: "${location.origin}/api/command"
    method: post
    verify_ssl: true
    headers:
      Authorization: !secret nbx_authorization
    content_type: application/json
    payload: '${volume}'`,'apiYAML')));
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
 const mounted=new Map();
 function row({folder,ep}){
  const m=ep.meta||{},art=m.art?m.art_id:null;
  if(targetEpisode===ep.id)targetEpisode=null;
  const prior=mounted.get(ep);
  if(prior&&prior.art===art){
   if(prior.meta!==m){prior.update(m);prior.meta=m}
   return prior.line;
  }
  prior?.watch?.disconnect();prior?.line.remove();
  const title=E('bdi','mediaName'),details=E('bdi','hint');
  const open=btn(t('Fiche'),()=>editMedia(ep,folder,apply),'mediaEdit');
  const line=put(E('article','catalogueRow'),block('mediaMain',title,details),open);
  function update(meta){
   title.textContent=mediaName(ep);open.setAttribute('aria-label',t('Fiche')+' · '+title.textContent);
   details.textContent=[folder,meta.year,meta.quality,meta.genre,meta.minutes?meta.minutes+' min':'',meta.sample?t('Extrait'):''].filter(Boolean).join(' · ');
  }
  update(m);
  let watch;
  if(m.art){
   const image=E('img','mediaThumb');image.alt='';image.hidden=true;line.prepend(image);
   watch=new IntersectionObserver(events=>{
    if(!events.some(e=>e.isIntersecting))return;watch.disconnect();
    mediaThumbQueue=mediaThumbQueue.then(async()=>{
     if(!image.isConnected)return;
     const r=await api('media',{op:'get',id:ep.id});
     if(r.image&&image.isConnected){image.src='data:image/jpeg;base64,'+r.image;image.hidden=false}
    }).catch(()=>{});
   },{root:list});watch.observe(image.parentElement);
  }
  if(watchEnabled)line.append(watchActions(ep.id,watchById.get(ep.id)));
  mounted.set(ep,{line,art,meta:m,update,watch});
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
  const q=search.value.trim().toLowerCase(),mode=stateFilter.value;
  const rows=entries.filter(({folder,ep})=>(!targetEpisode||targetEpisode===ep.id)&&filters.test(ep)&&(!mode||(mode==='missing'?!ep.meta?.complete:ep.meta?.[mode]))&&
    (!q||folder.toLocaleLowerCase(locale).includes(q)||mediaText(ep).includes(q)));
  counter.textContent=t('Vidéos : {count} / {total}',{count:rows.length,total:entries.length});
  // Filtering preserves catalogue order. Leave retained nodes and pending reads in place.
  const visible=rows.slice(0,limit),wanted=new Set(visible.map(item=>item.ep));
  for(const [ep,item] of mounted)if(!wanted.has(ep)){
   item.watch?.disconnect();item.line.remove();mounted.delete(ep);
  }
  const lines=visible.map(row);
  for(const [i,line] of lines.entries())if(list.children[i]!==line)list.insertBefore(line,list.children[i]||null);
  while(list.children.length>lines.length)list.lastElementChild.remove();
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
  const edited=new Set();
  let image,series=false;
  function display(raw){preview.hidden=!raw;if(raw)preview.src='data:image/jpeg;base64,'+raw;else preview.removeAttribute('src')}
  preview.alt=t('Affiche');display(current.image);
  const properties=[['title',t('Titre'),160],['original',t('Titre original'),160],['year',t('Année'),4],['episode',t('Épisode (S01E01)'),10],['subtitle',t('Titre de l’épisode'),160],['genre',t('Genres'),128],['date',t('Date (AAAA-MM-JJ)'),10],['minutes',t('Durée (min)'),4],['cast',t('Distribution'),400],['rating',t('Note et source'),48],['certificate',t('Classification'),64],['reference',t('Référence'),64],['overview',t('Résumé'),2500]];
  for(const [key,name,maxLength] of properties){
   const el=key==='overview'?E('textarea'):E('input');el.id='media-'+key;el.maxLength=maxLength;el.value=current.fields[key]||'';
   fields[key]=el;el.oninput=()=>{edited.add(key);changed=true};grid.append(label(name,el));
  }
  async function transact(action){
   if(busy)return;busy=true;close.disabled=true;form.inert=true;status.textContent=t('Chargement');
   let focus;
   try{focus=await action();status.textContent=''}catch(e){if(!e.obsolete){status.textContent=e.message;status.scrollIntoView({block:'nearest'})}}
   finally{form.inert=false;close.disabled=false;busy=false}
   if(focus&&dialog.open){focus.focus();focus.select?.()}
  }
  form.append(hint(t('Vous pouvez corriger les informations proposées. Vos modifications ont priorité.')));
  if(data.lookup){
   let generation=0;
   const feedback=hint('');feedback.setAttribute('aria-live','polite');
   function clear(){generation++;results.replaceChildren();feedback.textContent=''}
   const provider=pick('mediaKind',fields.episode.value?'tv':'movie',[['movie',t('Film')],['tv',t('Série')]],clear);
   const query=input('text','mediaQuery',fields.title.value,clear,{maxLength:160,autocomplete:'off'});
   const year=input('text','mediaQueryYear',fields.year.value,clear,{maxLength:4,inputMode:'numeric',autocomplete:'off'});
   fields.episode.addEventListener('input',clear);
   const find=btn(t('Rechercher sur TMDB'),()=>transact(async()=>{
    const kind=provider.value,episode=kind==='tv'?fields.episode.value.trim():'';
    clear();
    const request=generation,active=()=>dialog.open&&request===generation;
    if(!query.value.trim()){results.append(hint(t('Indiquez un titre.')));return query}
    if(year.value&&!/^[12][0-9]{3}$/.test(year.value)){results.append(hint(t('Indiquez une année à quatre chiffres ou laissez ce champ vide.')));return year}
    let response;
    try{response=await api('lookup',{op:'search',kind,title:query.value.trim(),year:year.value})}
    catch(e){if(!e.obsolete&&active()){feedback.textContent=e.message;return query}return}
    if(!active())return;
    const rows=response?.results;
    if(!Array.isArray(rows)){feedback.textContent=t('Opération impossible.');return query}
    if(!rows.length){feedback.textContent=t('Aucun résultat. Modifiez le titre ou retirez l’année, puis appuyez sur Entrée pour réessayer.');return query}
    async function details(entry){
     if(!active())return;
     feedback.textContent=t('Chargement');
     let match;
     try{match=await api('lookup',{op:'details',kind,id:entry.id,episode})}
     catch(e){if(e.obsolete)return}
     if(!active())return;
     if(typeof match?.fields?.title!=='string'||!match.fields.title.trim()){
      feedback.textContent=t('Détails TMDB indisponibles. Choisissez un autre résultat ou relancez la recherche.');
      return rows.length===1?query:results.firstElementChild;
     }
     for(const [k,v] of Object.entries(match.fields)){
      if(Object.hasOwn(fields,k)&&!edited.has(k)&&typeof v==='string'&&v.trim())fields[k].value=v;
     }
     if(match.image&&!edited.has('image')){image=match.image;display(image)}
     changed=true;clear();feedback.textContent=t('Fiche préremplie. Vérifiez-la avant de l’enregistrer.');
    }
    if(rows.length===1)return details(rows[0]);
    for(const entry of rows)results.append(btn([entry.title,entry.date].filter(Boolean).join(' · '),()=>transact(()=>details(entry))));
    return results.firstElementChild;
   }));
   for(const el of [query,year])el.addEventListener('keydown',e=>{
    if(e.key==='Enter'&&!e.isComposing){e.preventDefault();if(!e.repeat)find.click()}
   });
   form.append(label(t('Titre de recherche TMDB'),query),block('split',label(t('Année (facultative)'),year),label(t('Type de vidéo'),provider),find),
    hint(t('La recherche transmet le titre et l’année à TMDB, puis le numéro d’épisode si nécessaire. Vérifiez la fiche avant de l’enregistrer.')),feedback,results,hint('This product uses the TMDB API but is not endorsed or certified by TMDB.'));
  }else form.append(hint(t('TMDB non configuré. Les fiches automatiques fonctionnent aussi sans clé.')));
  const upload=E('input');upload.type='file';upload.accept='image/jpeg';
  upload.onchange=()=>transact(async()=>{
   const file=upload.files[0];upload.value='';if(!file)return;
   if(file.size>65536||file.type!=='image/jpeg')throw Error(t('Sélectionnez un JPEG de 64 Kio maximum.'));
   edited.add('image');image=btoa(Array.from(new Uint8Array(await file.arrayBuffer()),n=>String.fromCharCode(n)).join(''));display(image);changed=true;
  });
  form.append(block('buttons',preview,label(t('Affiche JPEG · 64 Kio max.'),upload),btn(t('Retirer l’affiche'),()=>{edited.add('image');image=null;display(null);changed=true},'flat')),grid);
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
 accept(state);
});
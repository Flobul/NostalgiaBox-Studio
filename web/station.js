// Studio-only features. No local browser persistence of media or playback history.
let stDirty=false, stBusy=false, searchDelay, targetEpisode=null, watchEnabled=false,
    watchById=new Map(), stSeq=0, epgTimer, stChannel=null;
const stationRequest=(op,args={})=>api('station',{op,...args});
function stationError(e){if(!e.obsolete)text('networkError',e.message)}
function clearStation(){
 ++stSeq; clearInterval(epgTimer); clearTimeout(searchDelay);
 stDirty=stBusy=watchEnabled=false;watchById.clear();targetEpisode=stChannel=null;
 for(const id of ['directExtras','watch','epg','policies'])$(id).replaceChildren();
}
function leaveStation(name){
 if(stBusy||stDirty&&!confirm(t('Abandonner les réglages de diffusion ?')))return false;
 stDirty=false;clearInterval(epgTimer);if(name!=='catalogue')targetEpisode=null;
 return true;
}
function zap(n){openView('remote');if(view==='remote')command('channel',n)}
function openEpisode(id){targetEpisode=id;openView('catalogue');if(view!=='catalogue')targetEpisode=null}
async function searchMedia(root,q){
 try{
  const d=await stationRequest('search',{q});if(!root.isConnected)return;
  root.replaceChildren();
  function group(title,rows,fn){if(rows.length)root.append(note(title),...rows.map(fn))}
  group(t('Chaînes'),d.channels,c=>btn(channelLabel(c),()=>zap(c.number)));
  group(t('Programmes en cours'),d.live,c=>btn(channelLabel(c)+' · '+c.title,()=>zap(c.number)));
  group(t('Médiathèque'),d.media,m=>btn(m.folder+' · '+m.title+' · '+m.file,()=>openEpisode(m.id),'searchMedia'));
  if(!$('matches').querySelector('button'))root.append(hint(t('Aucun résultat.')));
 }catch(e){if(!e.obsolete)root.replaceChildren(hint(e.message))}
}
const transportLabels=()=>({pause:t('Pause / Reprise'),skip_back:t('Reculer'),skip_forward:t('Avancer'),
 restart_episode:t('Recommencer'),previous_episode:t('Épisode précédent'),next_episode:t('Épisode suivant'),
 audio_minus:t('Audio −50 ms'),audio_plus:t('Audio +50 ms')});
async function showStation(name){
 const seq=++stSeq;
 if(!studioAccess||!['remote','watch','epg','policies','catalogue'].includes(name))return;
 const root=$(name==='remote'?'directExtras':name);
 if(name==='remote'){root.hidden=true;root.replaceChildren()}
 else if(name!=='catalogue')root.replaceChildren(note(t('Chargement…')));
 if(name==='epg'){loadGuide(0,0);return}
 try{
  const d=await stationRequest('read');if(seq!==stSeq)return;
  if(name==='policies'){drawPolicies(d);return}
  const previous=watchEnabled;watchEnabled=d.values.history;
  const h=watchEnabled?await stationRequest('history'):{items:[]};if(seq!==stSeq)return;
  watchById=new Map(h.items.map(r=>[r.id,r]));
  if(name==='catalogue'){if((previous||watchEnabled)&&draft&&view===name&&!$('mediaDialog'))drawCatalogue();return}
  if(name==='watch'){drawHistory(root,d,h.items);return}
  if(d.values.controls){
   const keys=block('buttons');
   for(const [action,title] of Object.entries(transportLabels())){
    const b=btn(title,async()=>{
     if(actionPending)return;actionPending=true;controls();
     try{await stationRequest('control',{action});await showStation('remote');await refresh()}
     catch(e){stationError(e)}finally{actionPending=false;controls()}
    },'','ctl-'+action);
    if(action==='pause')b.setAttribute('aria-pressed',String(d.paused));keys.append(b);
   }
   root.append(sheet(t('Lecture')+' · '+d.values.jump+' s · '+d.values.delay+' ms',keys));
  }
  if(d.values.budget){const remaining=note(t('Temps restant')+' · '+clock(d.remaining));remaining.id='stTime';root.append(remaining)}
  const recent=h.items.filter(r=>!r.seen&&r.position>0&&r.channel!=null).slice(0,6);
  if(recent.length)root.append(sheet(t('Continuer à regarder'),...recent.map(historyRow)));
  root.hidden=!root.childElementCount;controls();
 }catch(e){if(seq===stSeq)stationError(e)}
}
function watchActions(id,r){
 const box=block('watchActions',hint(r?.seen?t('Vu'):r?.position?t('En cours'):t('Non vu')));
 if(r?.duration){const p=E('progress');p.max=r.duration;p.value=r.seen?r.duration:r.position;box.append(p)}
 const toggle=btn(r?.seen?t('Marquer non vu'):t('Marquer vu'),async()=>{
  toggle.disabled=true;
  try{await stationRequest('mark',{id,seen:!r?.seen});if(box.isConnected)showStation(view)}
  catch(e){stationError(e)}finally{toggle.disabled=false}
 },'flat');box.append(toggle);return box;
}
function historyRow(r){
 const row=block('watchRow',block('stack',E('bdi','',r.series+' · '+r.title),hint(r.file+' · '+new Date(1000*r.date).toLocaleString(locale))),watchActions(r.id,r));
 if(r.channel!=null&&r.position>0&&!r.seen)row.append(btn(t('Reprendre')+' · '+clock(r.position),async()=>{
  try{await stationRequest('resume',{id:r.id});openView('remote');refresh()}catch(e){stationError(e)}
 }));return row;
}
function drawHistory(root,d,items){
 const purge=btn(t('Effacer l’historique'),async()=>{
  if(!confirm(t('Effacer toutes les progressions et statistiques locales ?')))return;
  try{await stationRequest('purge',{confirm:true});showStation(view)}catch(e){stationError(e)}
 });
 root.replaceChildren(heading(pageName('watch'),watchEnabled?t('Enregistré uniquement sur le lecteur.'):t('Suivi désactivé. Activez-le dans Diffusion.')),
  block('buttons',btn(pageName('policies'),()=>openView('policies')),purge));
 if(!watchEnabled)return;
 const series=new Map(),channels=new Map();
 for(const r of items)for(const [n,secs] of Object.entries(r.seconds)){
  series.set(r.series,(series.get(r.series)||0)+secs);channels.set(n,(channels.get(n)||0)+secs);
 }
 const stats=(title,m,fmt)=>sheet(title,...[...m].map(([k,v])=>note(fmt(k)+' · '+clock(v))));
 root.append(block('split',stats(t('Par série'),series,k=>k),stats(t('Par chaîne'),channels,k=>d.channels.find(c=>c.number===+k)?.name||k)));
 const list=block('stack');let limit=0;
 function more(){list.append(...items.slice(limit,limit+30).map(historyRow));limit+=30;next.hidden=limit>=items.length}
 const next=btn(t('Voir la suite'),more);more();root.append(list,next);
}

function drawPolicies(d,saved=false){
 const root=$('policies'),v=clone(d.values),status=note(''),body=E('fieldset','stack'),single=block('stack');
 status.setAttribute('role','status');
 function edit(model,k,x){model[k]=x;stDirty=true;status.removeAttribute('id');status.textContent=t('Modifications non enregistrées');syncNavigation()}
 const check=(o,k,title,detail)=>flag(title,o[k],x=>edit(o,k,x),'st-'+k,detail),
 field=(o,k,title,min,max)=>label(title,input(min==null?(k==='reset'?'time':'text'):'number','st-'+k,o[k],(x,el)=>edit(o,k,min==null?x.trim():el.valueAsNumber),min==null?{required:true}:{required:true,min,max,step:1})),
 select=(o,k,title,options)=>label(title,pick('st-'+k,o[k],options,x=>edit(o,k,x)));
 function channel(n){
  stChannel=n;const c=d.channels.find(x=>x.number===n),r=v.channels[n]??=clone(d.defaults);
  const choices=list=>[['',t('Par défaut')],...list.map(x=>[x.id,x.name])];
  const upload=E('input'),logo=hint('');upload.type='file';upload.accept='image/png';
  async function sendLogo(png){
   try{await stationRequest('logo',{channel:n,png});c.logo=!!png;channel(n)}catch(e){stationError(e)}
  }
  upload.onchange=()=>{
   const f=upload.files[0];if(!f)return;
   if(f.size>67500){logo.textContent=t('Image trop volumineuse.');return}
   const reader=new FileReader();reader.onload=()=>sendLogo(reader.result.split(',')[1]);reader.readAsDataURL(f);
  };
  single.replaceChildren(sheet(channelLabel(c),select(r,'mode',t('Rotation'),[
   ['legacy',t('Ordre existant')],['renew',t('Aléatoire renouvelé')],['balanced',t('Rotation équilibrée')],
   ['blocks',t('Par blocs')],['chronological',t('Chronologique mélangé')],['antirepeat',t('Anti-répétition')]]),
   block('split',field(r,'block',t('Épisodes par bloc'),1,10),field(r,'avoid',t('Épisodes à éviter'),0,50)),
   check(r,'unseen',t('Privilégier les non vus'),t('Avec historique et rotation personnalisée.'))),
   sheet(t('Publicités et jingles'),check(r,'breaks',t('Coupures personnalisées'),t('Sinon, le réglage général des interludes reste applicable.')),
   check(r,'suppress',t('Ignorer les interludes généraux sur cette chaîne')),
   block('split',field(r,'every',t('Tous les X épisodes'),1,100),field(r,'count',t('Nombre maximal de clips'),1,12),
   field(r,'minimum',t('Durée cible minimale (s)'),0,300),field(r,'maximum',t('Durée limite (s)'),1,300)),
   select(r,'folder',t('Dossier sous _breaks'),choices(d.folders)),select(r,'intro',t('Jingle d’ouverture'),choices(d.clips)),select(r,'outro',t('Jingle de fermeture'),choices(d.clips))),
   sheet(t('Habillage'),check(r,'badge',t('Afficher le logo ou le nom')),
   block('split',select(r,'corner',t('Position'),[['tl',t('Haut gauche')],['tr',t('Haut droite')],['bl',t('Bas gauche')],['br',t('Bas droite')]]),field(r,'opacity',t('Opacité (%)'),1,100)),
   label(t('Logo PNG · 640 × 360 max. · 67 ko · envoi immédiat'),upload),logo,
   c.logo?btn(t('Supprimer le logo'),()=>{if(confirm(t('Supprimer le logo ?')))sendLogo(null)}):null));
 }
 if(d.channels.length){
  const n=d.channels.some(c=>c.number===stChannel)?stChannel:d.channels[0].number;
  body.append(label(t('Chaîne'),pick('st-channel',n,d.channels.map(c=>[c.number,channelLabel(c)]),x=>channel(+x))),single);channel(n);
 }
 const extra=async minutes=>{
  try{const x=await stationRequest('extra',{minutes});text('stRemaining',clock(x.remaining))}catch(e){stationError(e)}
 };
 const left=note(clock(d.remaining));left.id='stRemaining';
 body.append(sheet(t('Lecture et suivi'),check(v,'controls',t('Commandes de lecture'),t('Direct et touches à associer dans Télécommande. En diffusion continue, revenir sur la chaîne rejoint le direct.')),
  block('split',field(v,'jump',t('Saut (s)'),1,600),field(v,'delay',t('Décalage audio (ms)'),-5000,5000)),
  check(v,'history',t('Historique local et reprise'))),
  sheet(t('Temps d’écran'),check(v,'budget',t('Limiter le temps de visionnage')),
   block('split',field(v,'weekday',t('Semaine (min/jour)'),0,1440),field(v,'weekend',t('Week-end (min/jour)'),0,1440),
    field(v,'reset',t('Remise à zéro')),field(v,'warning',t('Avertir avant (min)'),0,60)),
   hint(t('Plages autorisées sur le lecteur, par exemple 08:00-11:00,16:30-20:00.')),
   field(v,'weekdays',t('Horaires semaine')),field(v,'weekends',t('Horaires week-end')),check(v,'finish',t('Terminer l’épisode commencé')),
   d.values.budget?block('buttons',note(t('Temps restant')),left,btn('+15 min',()=>extra(15)),btn('+60 min',()=>extra(60)),btn(t('Annuler la dérogation'),()=>extra(0))):null));
 const save=btn(t('Enregistrer la diffusion'),async()=>{
  for(const field of body.querySelectorAll('input'))if(!field.reportValidity())return;
  stBusy=save.disabled=body.disabled=true;
  try{
   const updated=await stationRequest('save',{revision:d.revision,values:v});stDirty=false;drawPolicies(updated,true);syncNavigation();
  }catch(e){if(!e.obsolete)status.textContent=e.message}finally{stBusy=save.disabled=body.disabled=false}
 },'','stSave');
 if(saved){status.id='stSaved';status.textContent=t('Modifications enregistrées.')}
 root.replaceChildren(heading(pageName('policies'),t('Réglages par numéro de chaîne, puis options communes à tout le lecteur.')),body,block('bar stSave',save,status));
}

const tvTime=x=>new Date(x*1000).toLocaleTimeString(locale,{hour:'2-digit',minute:'2-digit',hour12:false});
async function loadGuide(offset,page){
 clearInterval(epgTimer);const seq=++stSeq,root=$('epg');
 try{
  const d=await stationRequest('guide',{offset,page});if(seq!==stSeq)return;
  const grid=block('epgGrid'),detail=block('stack'),scale=block('epgLane'),cursor=E('i','epgNow'),base=Date.now();
  detail.id='epgDetail';detail.setAttribute('aria-live','polite');
  const x=s=>100*(s-d.start)/(d.end-d.start),marks=[];
  for(let n=0;n<6;n++)scale.append(E('strong','',tvTime(d.start+1800*n)));
  grid.append(block('epgLine',E('b','',new Date(d.start*1000).toLocaleDateString(locale)),scale),cursor);
  async function inspect(c,r,b){
   for(const e of grid.querySelectorAll('.epgSlot'))e.setAttribute('aria-pressed',String(e===b));
   const content=block('epgInfo');
   detail.replaceChildren(sheet(r.title,note(channelLabel(c)+' · '+tvTime(r.start)+' – '+tvTime(r.end)),content,
    block('buttons',btn(t('Regarder la chaîne'),()=>zap(c.number)),r.id?btn(t('Fiche'),()=>openEpisode(r.id)):null)));
   if(!r.id)return;
   try{
    const m=await api('media',{op:'get',id:r.id});if(!content.isConnected)return;
    if(m.image){const img=E('img','mediaThumb');img.alt='';img.src='data:image/jpeg;base64,'+m.image;content.append(img)}
    content.append(block('stack',note([m.fields.episode,m.fields.subtitle,m.fields.genre].filter(Boolean).join(' · ')),hint(m.fields.overview||t('Résumé indisponible.'))));
   }catch(e){if(!e.obsolete)content.append(hint(e.message))}
  }
  for(const c of d.rows){
   const lane=block('epgLane'),short=[],head=block('epgName',btn(channelLabel(c),()=>zap(c.number),'flat'));
   for(const r of c.items){
    const title=(r.estimated?'≈ ':'')+tvTime(r.start)+' · '+r.title+(r.interlude?' ◆':'');
    const left=Math.max(0,x(r.start)),width=Math.max(0,Math.min(100,x(r.end))-left);
    // Keep short clips on the time axis without overlapping neighbouring buttons.
    const compact=width<6;
    if(compact)short.push([r,title]);
    const b=compact?E('span','epgTick'):btn(title,()=>inspect(c,r,b),'epgSlot');
    b.title=title;b.style.left=left+'%';b.style.width=width+'%';
    const p=E('progress');p.max=1;b.append(p);marks.push([p,r]);lane.append(b);
   }
   if(short.length){
    const list=pick('','',[['',t('Programmes')+' ('+short.length+')'],...short.map((pair,i)=>[i,pair[1]])],i=>{
     if(i!=='')inspect(c,short[+i][0],list);
    });
    list.setAttribute('aria-label',channelLabel(c)+' · '+t('Programmes'));head.append(list);
   }
   grid.append(block('epgLine',head,lane));
  }
  function update(){
   const now=d.now+(Date.now()-base)/1000;
   cursor.hidden=x(now)<0||x(now)>100;cursor.style.left='calc(var(--name) + (100% - var(--name)) * '+Math.max(0,x(now)/100)+')';
   for(const [p,r] of marks)p.value=Math.max(0,Math.min(1,(now-r.start)/(r.end-r.start)));
  }
  update();epgTimer=setInterval(update,10000);
  const go=(label,h,p)=>btn(label,()=>loadGuide(h,p));
  root.replaceChildren(heading(pageName('epg'),t('Prévision selon la lecture actuelle. ≈ horaire estimé · ◆ coupure prévue, hors durée de la grille.')),
   block('buttons',offset?go('−3 h',offset-3,page):null,go(t('Maintenant'),0,page),offset<72?go('+3 h',offset+3,page):null,
    page?go('‹ '+t('Chaînes'),offset,page-1):null,d.more?go(t('Chaînes')+' ›',offset,page+1):null),
   block('epgScroll',grid),detail);
  if(d.events.length)root.append(sheet(t('Programmations prioritaires'),...d.events.map(e=>note(tvTime(e.time)+' · '+pad(e.channel)+' · '+e.title))));
 }catch(e){if(seq===stSeq)stationError(e)}
}
// Studio-only features. No local browser persistence of media or playback history.
let stDirty=false, stBusy=false, searchDelay, targetEpisode=null, watchEnabled=false,
    watchById=new Map(), stSeq=0, epgTimer, stClockTick, stChannel=null;
const stationRequest=(op,args={})=>api('station',{op,...args});
function stationError(e){if(!e.obsolete)text('networkError',e.message)}
function clearStation(){
 ++stSeq; clearInterval(epgTimer); clearTimeout(searchDelay);clearTimeout(stClockTick);
 stDirty=stBusy=watchEnabled=false;watchById.clear();targetEpisode=stChannel=null;
 for(const id of ['directExtras','watch','epg','policies'])$(id).replaceChildren();
}
function leaveStation(name){
 if(stBusy||stDirty&&!confirm(t('Abandonner les réglages de diffusion ?')))return false;
 stDirty=false;clearInterval(epgTimer);clearTimeout(stClockTick);if(name!=='catalogue')targetEpisode=null;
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
  if(name==='watch'){drawHistory(root,d,h.items);if(watchEnabled)await replayList(root,seq,true);return}
  if(watchEnabled)await replayList(root,seq,false);
  if(seq!==stSeq)return;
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
async function replayList(root,seq,full){
 const data=await stationRequest('replays');if(seq!==stSeq||!data.enabled)return;
 async function play(button,op,args){
  if(actionPending)return;
  button.disabled=actionPending=true;
  try{
   await stationRequest(op,args);
   if(seq===stSeq)openView('remote');
  }catch(e){stationError(e)}finally{button.disabled=actionPending=false;refresh()}
 }
 if(data.replaying)root.prepend(btn(t('Retour au direct'),e=>play(e.currentTarget,'live',{}),'','stLive'));
 if(!full||!data.items.length)return;
 const list=block('stack');let offset=0;
 function more(){
  for(const item of data.items.slice(offset,offset+20)){
   const label=pad(item.channel)+' · '+new Date(1000*item.date).toLocaleString(locale)+' · '+item.title;
   list.append(btn(label,e=>play(e.currentTarget,'replay',{id:item.id,channel:item.channel}),'stReplay'));
  }
  offset+=20;next.hidden=offset>=data.items.length;
 }
 const next=btn(t('Voir la suite'),more);more();
 root.children[0].after(sheet(t('Revoir une émission'),list,next));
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

function rotationHelp(){return {
 legacy:t('Respecte le réglage de la chaîne : ordre de la liste ou mélange.'),
 sequential:t('Une série à la fois, par saison puis épisode. Les autres fichiers suivent l’ordre naturel des noms (2 avant 10).'),
 renew:t('Chaque fichier passe une fois par tour. Le mélange est renouvelé au tour suivant.'),
 balanced:t('Un épisode de chaque série à tour de rôle : A1 → B1 → A2 → B2.'),
 blocks:t('Plusieurs épisodes de suite par série. Par blocs de deux : A1 → A2 → B1 → B2.'),
 chronological:t('Toutes les séries partagent la même chronologie : les épisodes 1, puis les 2, puis les 3 de la saison.'),
 antirepeat:t('Le mélange espace deux passages du même fichier, dans la limite du nombre de titres disponibles.')
}}
// Older drafts may not yet have any of the optional channel identity keys.
const identityDefaults={theme:'off',accent:'#42D9FF',face:'auto',motion:false,clock:false,
 banner:false,announce:false,seasonal:false,effect:'off',startup:'',idle:'off',caption:''};
const stationThemes={off:['white','sans'],vintage:['#F2BA72','serif'],vhs:['#74FFD1','mono'],
 tv90:['#FFD640','sans'],satellite:['#69BDFF','sans'],modern:['#F5F7FA','sans'],custom:[identityDefaults.accent,'sans']};
function stationCaption(value){
 // Count Unicode characters, not UTF-16 code units; keep the same printable set as the player.
 const chars=[];
 for(const ch of value){
  if(ch===' '||!/[\p{C}\p{Z}]/u.test(ch))chars.push(ch);
  if(chars.length===48)break;
 }
 return chars.join('');
}
function stationRule(defaults,values){
 const r={...identityDefaults,...defaults,...values};
 if(!Object.hasOwn(stationThemes,r.theme))r.theme='off';
 if(typeof r.accent!=='string'||!/^#[0-9a-f]{6}$/i.test(r.accent))r.accent=identityDefaults.accent;
 r.caption=typeof r.caption==='string'?stationCaption(r.caption):'';
 return r;
}
function stationPreview(c,r,v){
 const order=block('sampleOrder'),explain=note(''),caption=hint('');
 const sample=block('sampleBox',explain,order,caption);sample.id='stSample';sample.setAttribute('aria-live','polite');
 const screen=block('badgeScreen'),mark=E('span','sampleMark',c.name.slice(0,30)),picture=E('img','sampleMark');
 const time=E('time','stClock'),now=E('bdi'),next=E('bdi'),bar=block('stBanner',E('bdi','',channelLabel(c)),now,next);
 const sign=E('bdi'),idle=block('stIdle',sign,E('span','',t('Fin des programmes'))),transition=block('stTransition');
 const liveBtn=btn(t('Zapper'),()=>show('live'),'','stLivePreview'),
  nextBtn=btn(t('À suivre'),()=>show('announce'),'','stAnnouncePreview'),
  idleBtn=btn(t('Sans signal'),()=>show(r.idle),'','stIdlePreview');
 const scenes=block('stepper',liveBtn,nextBtn,idleBtn),swatch=E('output');
 const monitor=block('stMonitor',block('bar',E('strong','',t('Aperçu de la chaîne')),swatch),screen,scenes);
 scenes.setAttribute('role','group');scenes.setAttribute('aria-label',t('Exemple affiché'));
 picture.alt=c.name;screen.id='stBadge';screen.append(mark,picture,time,bar,idle,transition);
 let imageReady=false,timer,seq=0,scene='live';
 function titles(items){
  const title=i=>items[i]?.title||items[i]?.file;
  now.textContent=title(0)||t('Exemple · épisode 3');
  next.textContent=t('À suivre')+' · '+(title(1)||title(0)||t('Exemple · épisode 4'));
 }
 function show(name){scene=name;paint(name==='live')}
 function paint(replay=false){
  const theme=r.theme,active=theme!=='off';
  const [color,face]=stationThemes[theme],date=new Date();
  const season=['#8AD8FF','#94E77A','#FFD23F','#FF914D'][Math.floor((date.getMonth()+1)%12/3)];
  const accent=r.seasonal?season:theme==='custom'?r.accent:color;
  swatch.hidden=!active;swatch.value=accent;swatch.style.setProperty('--swatch',accent);
  if(!active)scene='live';
  const signal=scene==='live'||scene==='announce',badge=r.badge&&signal;
  screen.dataset.theme=theme;screen.dataset.scene=scene;screen.dataset.corner=r.corner;
  screen.dataset.face=active&&r.face!=='auto'?r.face:face;
  screen.style.setProperty('--st-accent',active?accent:'white');
  screen.style.setProperty('--alpha',Math.min(100,Math.max(1,r.opacity||1))/100);
  screen.classList.toggle('stMotion',!!(active&&r.motion&&badge));
  mark.hidden=!badge||imageReady;picture.hidden=!badge||!imageReady;
  idle.hidden=signal;sign.textContent=r.caption.trim()||c.name;
  bar.hidden=!active||!signal||!(scene==='announce'||r.banner);now.hidden=scene==='announce';
  scenes.hidden=!active;nextBtn.hidden=!r.announce;idleBtn.hidden=r.idle==='off';
  for(const [button,on] of [[liveBtn,scene==='live'],[nextBtn,scene==='announce'],[idleBtn,!signal]])
   button.setAttribute('aria-pressed',String(on));
  clearTimeout(stClockTick);time.hidden=!active||!signal||!r.clock;
  if(!time.hidden){
   time.textContent=pad(date.getHours())+':'+pad(date.getMinutes());
   stClockTick=setTimeout(()=>{if(screen.isConnected)paint()},60000-date.getTime()%60000);
  }
  // Restart a one-shot transition only for a simulated channel change.
  if(replay&&active&&r.effect!=='off'){
   screen.dataset.effect='off';void transition.offsetWidth;
   screen.dataset.effect=r.effect;
  }else if(!active||scene!=='live'||r.effect==='off')screen.dataset.effect='off';
 }
 if(c.logo)stationRequest('logo',{channel:c.number}).then(({png})=>{
  if(!png||!screen.isConnected)return;
  picture.onload=()=>{if(screen.isConnected){imageReady=true;paint()}};picture.src='data:image/png;base64,'+png;
 }).catch(e=>{if(screen.isConnected)stationError(e)});
 function update(k){
  if(k==='idle'||k==='caption')show(r.idle==='off'?'live':r.idle);
  else if(k==='announce')show(r.announce?'announce':'live');
  else if(!k||['theme','effect','startup','banner','badge','clock','motion','corner','opacity'].includes(k))show('live');
  else paint();
  if(k&&!['mode','block','avoid','history','unseen'].includes(k))return;
  const requestId=++seq;clearTimeout(timer);order.replaceChildren();titles([]);caption.textContent='';
  explain.textContent=rotationHelp()[r.mode];
  const params={channel:c.number,mode:r.mode,block:r.block,avoid:r.avoid,unseen:!!(v.history&&r.unseen)};
  if(!Number.isInteger(r.block)||r.block<1||r.block>10||!Number.isInteger(r.avoid)||r.avoid<0||r.avoid>50)return;
  caption.textContent=t('Chargement…');
  timer=setTimeout(async()=>{
   if(!sample.isConnected)return;
   try{
    const d=await stationRequest('sample',params);
    if(!sample.isConnected||requestId!==seq)return;
    if(!d.total){caption.textContent=t('Aucune vidéo sur cette chaîne.');return}
    titles(d.items);
    for(const i of d.items){
     const row=block('sampleItem',E('b','',String(i.number)),E('bdi','',i.title||i.file));
     row.title=i.file;order.append(row);
    }
    caption.textContent=(r.mode==='legacy'?(d.shuffle?t('Mélange activé. '):t('Mélange désactivé. ')):'')+
     t('Exemple sur {total} vidéos : les numéros renvoient à la liste de la chaîne. Le direct et la reprise peuvent démarrer ailleurs.',{total:d.total});
   }catch(e){if(!e.obsolete&&requestId===seq)caption.textContent=e.message}
  },120);
 }
 return {sample,monitor,update};
}
function watchExample(box,v){
 const p=E('progress');p.max=1800;p.value=750;
 const jump=Number.isFinite(v.jump)?v.jump:0;
 const trail=block('sampleTrack',E('b','',t('Exemple · épisode 3')),E('span','','12:30 / 30:00'),p);
 box.replaceChildren(trail);
 if(v.controls)box.append(block('chips',E('span','','−'+jump+' s → '+clock(750-jump)),E('span','','+'+jump+' s → '+clock(750+jump)),E('span','',t('Audio')+' '+(v.delay>0?'+':'')+(v.delay||0)+' ms')));
 else box.append(hint(t('Commandes désactivées : aucun saut ni décalage audio.')));
 box.append(note(v.history?t('Après une pause, « Continuer à regarder » permettra de reprendre à 12:30.'):t('Suivi désactivé : pas de progression enregistrée dans l’historique.')));
}
function drawPolicies(d,saved=false){
 let example,refreshIdentity;
 const watch=block('sampleBox');watch.id='stWatch';watchExample(watch,d.values);
 function illustrate(k){
  example?.update(k);watchExample(watch,v);
  if(!example)return;
  refreshIdentity();
  const r=v.channels[stChannel],mode=r.mode;
  single.querySelector('#st-block').closest('label').hidden=mode!=='blocks';
  single.querySelector('#st-avoid').closest('label').hidden=mode!=='antirepeat';
  single.querySelector('#st-unseen').closest('label').hidden=['sequential','legacy'].includes(mode);
 }
 const root=$('policies'),v=clone(d.values),status=note(''),body=E('fieldset','stack'),single=block('stack');
 for(const n of Object.keys(v.channels))v.channels[n]=stationRule(d.defaults,v.channels[n]);
 status.setAttribute('role','status');
 function edit(model,k,x){model[k]=x;illustrate(k);stDirty=true;status.removeAttribute('id');status.textContent=t('Modifications non enregistrées');syncNavigation()}
 const check=(o,k,title,detail)=>flag(title,o[k],x=>edit(o,k,x),'st-'+k,detail),
 field=(o,k,title,min,max)=>label(title,input(min==null?(k==='reset'?'time':'text'):'number','st-'+k,o[k],(x,el)=>edit(o,k,min==null?x.trim():el.valueAsNumber),min==null?{required:true}:{required:true,min,max,step:1})),
 select=(o,k,title,options)=>label(title,pick('st-'+k,o[k],options,x=>edit(o,k,x)));
 function channel(n){
  stChannel=n;const c=d.channels.find(x=>x.number===n),r=v.channels[n]??=stationRule(d.defaults);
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
  const theme=select(r,'theme',t('Thème de la chaîne'),[
   ['off',t('Désactivé')],['vintage',t('Rétro')],['vhs',t('Cassette VHS')],['tv90',t('TV des années 90')],
   ['satellite',t('Satellite')],['modern',t('Moderne')],['custom',t('Personnalisé')]]);
  const accent=label(t('Couleur personnalisée'),input('color','st-accent',r.accent,x=>edit(r,'accent',x.toUpperCase())));
  const caption=label(t('Texte sans signal · 48 caractères max.'),input('text','st-caption',r.caption,(x,el)=>{
   const clean=stationCaption(x);if(clean!==x)el.value=clean;
   edit(r,'caption',clean);
  },{placeholder:c.name}));
  const openings=[...d.clips,...(d.sounds||[])];
  const clips=[['',t('Aucun jingle')],...openings.map(x=>[x.id,x.name])];
  if(r.startup&&!openings.some(x=>x.id===r.startup))clips.push([r.startup,t('Jingle indisponible')]);
  const motion=check(r,'motion',t('Faire pulser le logo ou le nom'));
  const options=block('stack',
   select(r,'face',t('Police'),[['auto',t('Automatique')],['sans',t('Sans empattement')],
    ['mono',t('Chasse fixe')],['serif',t('Avec empattements')]]),
   check(r,'seasonal',t('Adapter la couleur à la saison')),accent,motion,
   check(r,'clock',t('Afficher l’heure')),
   check(r,'banner',t('Bandeau au changement de chaîne et sur Info'),t('Programme en cours et suivant.')),
   check(r,'announce',t('Annoncer le programme suivant'),t('Pendant les 30 dernières secondes si la durée est connue.')),
   select(r,'effect',t('Effet de transition'),[['off',t('Sans effet')],['wipe',t('Balayage')],['tuning',t('Recherche de fréquence')]]),
   select(r,'startup',t('Jingle au démarrage, au réveil et au changement de chaîne · 15 s max.'),clips),
   select(r,'idle',t('Écran sans signal'),[['off',t('Désactivé')],['pattern',t('Mire')],['closed',t('Fin des programmes')]]),caption);
  refreshIdentity=()=>{
   options.hidden=r.theme==='off';accent.hidden=r.theme!=='custom'||r.seasonal;
   motion.hidden=!r.badge;caption.hidden=r.idle==='off';
  };
  example=stationPreview(c,r,v);
  single.replaceChildren(sheet(channelLabel(c),select(r,'mode',t('Rotation'),[
   ['legacy',t('Ordre existant')],['sequential',t('Ordre chronologique')],['renew',t('Aléatoire renouvelé')],['balanced',t('Rotation équilibrée')],
   ['blocks',t('Par blocs')],['chronological',t('Chronologie entrelacée')],['antirepeat',t('Anti-répétition')]]),example.sample,
   block('split',field(r,'block',t('Épisodes par bloc'),1,10),field(r,'avoid',t('Épisodes à éviter'),0,50)),
   check(r,'unseen',t('Privilégier les non vus'),t('Avec historique et rotation personnalisée.'))),
   sheet(t('Publicités et jingles'),check(r,'breaks',t('Coupures personnalisées'),t('Sinon, le réglage général des interludes reste applicable.')),
   check(r,'suppress',t('Ignorer les interludes généraux sur cette chaîne')),
   block('split',field(r,'every',t('Tous les X épisodes'),1,100),field(r,'count',t('Nombre maximal de clips'),1,12),
   field(r,'minimum',t('Durée cible minimale (s)'),0,300),field(r,'maximum',t('Durée limite (s)'),1,300)),
   select(r,'folder',t('Dossier sous _breaks'),choices(d.folders)),select(r,'intro',t('Jingle d’ouverture'),choices(d.clips)),select(r,'outro',t('Jingle de fermeture'),choices(d.clips))),
   sheet(t('Habillage'),block('split stIdentity',example.monitor,block('stack',theme,check(r,'badge',t('Afficher le logo ou le nom')),
   block('split',select(r,'corner',t('Position'),[['tl',t('Haut gauche')],['tr',t('Haut droite')],['bl',t('Bas gauche')],['br',t('Bas droite')]]),field(r,'opacity',t('Opacité (%)'),1,100)),
   label(t('Logo PNG · 640 × 360 max. · 67 ko · envoi immédiat'),upload),logo,
   c.logo?btn(t('Supprimer le logo'),()=>{if(confirm(t('Supprimer le logo ?')))sendLogo(null)}):null,options))));
  illustrate();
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
  check(v,'history',t('Historique local et reprise')),watch),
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
function exportGuide(rows,seq){
 const channel=pick('epgChannel',rows[0].number,rows.map(c=>[c.number,channelLabel(c)]),()=>{});
 const days=pick('epgDays',7,[[7,t('7 jours')],[14,t('14 jours')]],()=>{});
 const status=hint('');status.setAttribute('role','status');
 channel.setAttribute('aria-label',t('Chaînes'));days.setAttribute('aria-label',t('Durée de la prévision'));
 const save=btn(t('Exporter en XMLTV'),async()=>{
  save.disabled=channel.disabled=days.disabled=true;status.textContent=t('Chargement…');
  try{
   const d=await stationRequest('forecast',{days:+days.value,channel:+channel.value});
   if(seq!==stSeq)return;
   if(!d.complete){status.textContent=t('Prévision incomplète. Essayez une période plus courte.');return}
   const xml=document.implementation.createDocument(null,'tv');
   function node(parent,name,attributes,value){
    const el=xml.createElement(name);
    for(const [k,v] of Object.entries(attributes))el.setAttribute(k,v);
    if(value!=null)el.textContent=value.replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\ufffe\uffff]/g,' ');
    parent.append(el);return el;
   }
   const id='nbx.'+d.channel,utc=x=>new Date(x*1000).toISOString().slice(0,19).replace(/\D/g,'')+' +0000';
   node(node(xml.documentElement,'channel',{id}),'display-name',{},d.name);
   for(const r of d.items){
    const start=utc(r.start),stop=utc(r.end);if(start===stop)continue;
    node(node(xml.documentElement,'programme',{channel:id,start,stop}),'title',{},r.pause?t('Interlude'):r.title);
   }
   const link=E('a');link.download='studio-'+d.channel+'-'+days.value+'.xml';
   link.href=URL.createObjectURL(new Blob([new XMLSerializer().serializeToString(xml)],{type:'application/xml'}));
   link.click();setTimeout(()=>URL.revokeObjectURL(link.href),30000);status.textContent='';
  }catch(e){if(!e.obsolete)status.textContent=e.message}
  finally{save.disabled=channel.disabled=days.disabled=false}
 },'','epgExport');
 return block('stack',block('buttons',channel,days,save),status);
}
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
    const title=(r.estimated?'≈ ':'')+tvTime(r.start)+' · '+r.title+(r.interlude?' ◆ '+(r.break_seconds?clock(r.break_seconds):''):'');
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
  const day=pick('epgDay',Math.floor(offset/24),Array.from({length:14},(_,i)=>[i,new Date(1000*(d.now+i*86400)).toLocaleDateString(locale,{weekday:'short',day:'numeric',month:'short'})]),i=>loadGuide(24*Number(i)+offset%24,page));
  day.setAttribute('aria-label',t('Jour de diffusion'));root.dataset.offset=String(offset);
  root.replaceChildren(heading(pageName('epg'),t('≈ Horaire estimé · ◆ Coupure prévue, durée connue incluse.')),
   block('buttons',day,offset?go('−3 h',offset-3,page):null,go(t('Maintenant'),0,page),offset<333?go('+3 h',offset+3,page):null,
    page?go('‹ '+t('Chaînes'),offset,page-1):null,d.more?go(t('Chaînes')+' ›',offset,page+1):null),
   block('epgScroll',grid),detail);
  if(d.events.length)root.append(sheet(t('Programmations prioritaires'),...d.events.map(e=>note(tvTime(e.time)+' · '+pad(e.channel)+' · '+e.title))));
  if(d.rows.length)root.append(exportGuide(d.rows,seq));
 }catch(e){if(seq===stSeq)stationError(e)}
}

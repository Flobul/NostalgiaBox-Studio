// These functions share the authenticated panel session. No credentials in browser storage.
let extraFeatures=null,learnTimer,learner=0,maintenanceStop=null,featureBusy=false;
const guideFields={
 art_guide:['guide_size','guide_summary'],
 mosaic:['mosaic_size','mosaic_labels'],
 teletext:['teletext_palette','teletext_large']
};
const guideViews=Object.keys(guideFields);
const pageDefaults={guide_size:6,guide_summary:true,mosaic_size:6,mosaic_labels:'channel',teletext_palette:'classic',teletext_large:false};
const pageValue=v=>typeof v==='boolean'?Number(v):v;
function pageControls(id,pages,onChange){
 const sizes=[[4,'4 (2 × 2)'],[6,'6 (3 × 2)']];
 const choices={guide_size:sizes,guide_summary:[[1,t('Afficher')],[0,t('Masquer')]],
  mosaic_size:sizes,mosaic_labels:[['channel',t('Chaîne')],['program',t('Programme')]],
  teletext_palette:[['classic',t('Classique')],['amber',t('Ambre')]],teletext_large:[[0,t('Taille normale')],[1,t('Grands caractères')]]};
 const row=block('pageControls');
 for(const field of guideFields[id]){
  const name='page_'+field;
  const select=pick(name,pageValue(pages[field]),choices[field],v=>{
   const type=typeof pageDefaults[field];
   pages[field]=type==='boolean'?v==='1':type==='number'?Number(v):v;
   onChange();
  });
  row.append(label(settingLabel(name),select));
 }
 return row;
}
const featureHelp=()=>({
 art_guide:t('Parcourez les chaînes avec les flèches. Le guide affiche leurs images tile.jpg ou tile.png.'),
 mosaic:t('Comparez les programmes en cours et leurs affiches. Utilisez les flèches pour choisir une vignette.'),
 teletext:t('Lisez les résumés du programme en cours et du suivant. ↑ ↓ pour parcourir les chaînes, ← → pour tourner les pages.'),
 live_guide:t('Liste des programmes à l’antenne sur chaque chaîne.'),
 now_next:t('Affiche le programme actuel et le suivant.'),
 episode_browser:t('Parcourez les chaînes et lancez un épisode avec OK.'),
 intermissions:t('Un clip local du dossier _breaks entre deux épisodes.'),
 crt_remote:t('Alternez les profils sans remplacer les réglages enregistrés.'),
 bedtime:t('Une touche pour préparer la veille, une autre pression pour annuler.'),
 mixed_channels:t('Ajoute l’assistant de répartition dans Programmes.'),
 auto_scan:t('Deux scans stables à une minute d’intervalle. Ne change pas les sélections manuelles.'),
 google_home:t('Connexion sortante facultative. Nécessite le module voix et des clés locales.')
});
const featureKeys=Object.keys(featureHelp());
const actionLabels=()=>({...transportLabels(),channel_up:t('Chaîne +'),channel_down:t('Chaîne −'),volume_up:t('Volume +'),volume_down:t('Volume −'),mute:t('Son coupé'),enter:t('OK / Valider'),info:t('Informations'),last_channel:t('Chaîne précédente'),power:t('Veille / réveil'),quit:t('Quitter le lecteur'),guide:t('Guide'),live_guide:t('En ce moment'),browse:t('Épisodes'),nav_up:t('Haut'),nav_down:t('Bas'),nav_left:t('Gauche'),nav_right:t('Droite'),back:t('Retour'),crt:t('Profil CRT'),bedtime:t('Coucher'),none:t('Désactiver')});
const actionLabel=v=>actionLabels()[v]??(t('Chiffre ')+v);
function report(err,node){if(!err?.obsolete&&key)node.textContent=err?.message||t('Action indisponible.')}
function startExtensions(){
 const previous=$('shotPanel')?.querySelector('img.frame');
 $('shotPanel')?.remove();
 const dest=$('remotePlus'),msg=E('p','notice'),keys=block('tvKeys');msg.setAttribute('role','status');
 const shot=E('img','frame'),savePic=E('a','captureLink',t('Télécharger le JPEG'));shot.alt=t('Image prise sur le lecteur');savePic.download='nostalgiabox.jpg';shot.hidden=savePic.hidden=true;
 const caption=E('p','captureHint',t('Capture sur demande. Aucune image n’est conservée sur la box.'));
 if(previous&&!previous.hidden){
  savePic.href=shot.src=previous.src;savePic.hidden=shot.hidden=false;
  caption.textContent=t('Image prise sur le lecteur');
 }
 const captureFrame=btn(t('Capturer l’image'),async()=>{
   if(captureFrame.dataset.busy)return;captureFrame.dataset.busy='1';syncNavigation();caption.textContent=t('Capture…');shot.hidden=savePic.hidden=true;
   try{const r=await api('capture',{});savePic.href=shot.src='data:image/jpeg;base64,'+r.jpeg;shot.hidden=savePic.hidden=false;
    caption.textContent=(r.mode==='window'?t('Fenêtre du lecteur'):t('Vidéo seule · sans les menus'))+' · '+new Date().toLocaleTimeString(locale);
   }catch(e){report(e,caption)}finally{delete captureFrame.dataset.busy;if(key)syncNavigation()}
 },'primary','captureFrame');
 for(const [action,title] of [['guide',t('Guide')],['live_guide',t('En cours')],['browse',t('Épisodes')],['back',t('Retour')],['nav_up','↑'],['crt','CRT'],['nav_left','←'],['enter','OK'],['nav_right','→'],['bedtime',t('Coucher')],['nav_down','↓']]){
  const b=btn(title,async()=>{msg.textContent='';try{await api('tv',{action})}catch(e){report(e,msg)}},action==='enter'?'primary':'','tv_'+action);
  b.setAttribute('aria-label',actionLabel(action));keys.append(b);
 }
 // Keep one preview and one pending capture across Zapper and Mises à jour.
 const panel=sheet(t('Image de la TV'),shot,caption,block('buttons',captureFrame,savePic));panel.id='shotPanel';
 const dock=block('stack',panel);dock.id='remoteShot';
 dest.replaceChildren(block('split',sheet(t('Navigation TV'),keys,hint(t('Les raccourcis se règlent dans Lecteur et Programmes.')),msg),dock));

}
function stopExtensions(){
 cancelLearn();if(maintenanceStop)maintenanceStop();maintenanceStop=null;extraFeatures=featureDraft=null;featureBusy=featureLoading=false;featureConflict=false;
 for(const k of ['featuresContent','infraContent','remotePlus','updatesShot','updatesContent','storageContent','explorer'])$(k).replaceChildren();
}
function cancelLearn(){
 clearTimeout(learnTimer);learner++;if(key&&$('irLearn')?.dataset.listening==='yes')api('ir',{op:'cancel'}).catch(()=>{});
}
async function showExtra(name){
 const root=$(name+'Content');
 if(name==='updates'||name==='storage'){
   if(!maintenanceStop)maintenanceStop=window.initMaintenance({api,t,apiError,notice:(message,error)=>{const box=$('maintenanceMsg');box.textContent=message;box.className=error?'notice':'subtitle'}});
   else maintenanceStop.refresh();
   return;
 }
 root.replaceChildren(note(t('Chargement…')));
 try{
   const d=await api('ir',{});if(view===name)drawIR(d);
 }catch(e){if(!e.obsolete)root.replaceChildren(E('p','notice',e.message))}
}
// Local examples only: no TV command, screenshot, programme lookup or voice connection.
// Demonstration frames: same renderer as the TV. No screen capture or remote assets.
const tvFrames=new Map();
function tvImage(source,canvas){
 let image=tvFrames.get(source);
 if(!image){image=new Image();tvFrames.set(source,image);image.src=source}
 if(image.complete&&image.naturalWidth)return image;
 canvas.setAttribute('aria-busy','true');
 image.onload=()=>{if(canvas.isConnected)previewFeature(canvas,$('featureExample').value)};
 return null;
}
function demoScene(g,old=false){
 const sky=g.createLinearGradient(0,0,0,720);
 sky.addColorStop(0,old?'#293d56':'#101d35');sky.addColorStop(.64,old?'#cb8977':'#44898d');sky.addColorStop(1,'#17243b');
 g.fillStyle=sky;g.fillRect(0,0,1280,720);
 g.fillStyle=old?'#fff5ce':'#ffd691';g.beginPath();g.arc(old?880:345,310,88,0,2*Math.PI);g.fill();
 for(let j=0;j<3;j++){
  g.fillStyle=['#31516b','#1d3d51','#0f2333'][j];g.beginPath();g.moveTo(0,720);
  for(let i=0;i<17;i++)g.lineTo(i*80,388+j*80+Math.sin(j*4+i*.8)*61+Math.cos(i*5)*22);
  g.lineTo(1280,720);g.fill();
 }
}
function displayDemo(g,canvas,elapsed,action){
 const o=draft?.options;if(!o)return;
 const noEffect=o.transition==='none',duration=Number(noEffect?o.bridge_seconds:o.transition_duration)||0;
 const switching=action==='zap'&&elapsed<duration,delay=action==='zap'&&noEffect?duration:0;
 demoScene(g,switching&&noEffect);
 if(switching&&!noEffect){
  const seed=Math.floor(elapsed*12),glitch=o.transition==='glitch';
  if(glitch){
   for(let y=0;y<720;y+=28){
    const dx=Math.round(90*Math.sin(y+seed));g.drawImage(canvas,0,y*.4,512,11,dx,y,1280,28);
    g.fillStyle=y%84?'#42f2f331':'#ff396e66';g.fillRect(0,y,1280,9);
   }
  }else{
   const noise=g.createImageData(256,144);
   for(let i=0;i<noise.data.length;i+=4){
    const n=(Math.imul(i+seed*119,1597334677)>>>21)&255;
    noise.data.set([n,n,n,255],i);
   }
   const tmp=E('canvas');tmp.width=256;tmp.height=144;tmp.getContext('2d').putImageData(noise,0,0);
   g.imageSmoothingEnabled=false;g.drawImage(tmp,0,0,1280,720);g.imageSmoothingEnabled=true;
  }
 }
 const channel=action!=='message'&&elapsed>=delay&&(!o.channel_bug_seconds||elapsed-delay<o.channel_bug_seconds);
 const volume=(!action||action==='message')&&(!o.osd_duration||elapsed<o.osd_duration);
 const sample=data?.font_samples?.[o.ui_font],source=sample||tvSamples[o.ui_font];
 const mask=source&&tvImage(source,canvas);
 if(mask){
  const flat=E('canvas');flat.width=1280;flat.height=720;
  const a=flat.getContext('2d');a.drawImage(mask,0,0);a.globalCompositeOperation='source-in';a.fillStyle=o.ui_color;a.fillRect(0,0,1280,720);
  const glyph=(x,y,w,h,top=y,left=x)=>{
   g.shadowColor=o.ui_glow?o.ui_color:'#000';g.shadowBlur=o.ui_glow?8:2;
   g.drawImage(flat,x,y,w,h,left,top,w,h);g.shadowBlur=0;
  };
  if(channel)glyph(0,0,1280,250);
  if(volume){
   // tv_fonts.sample_mask packs Lautstärke and Volumen on either side of the digits.
   if(locale==='de')glyph(0,300,490,150,524,259);
   else if(locale==='es')glyph(790,300,490,150,524,259);
   else glyph(0,510,700,110);
  }
  if(action==='message'&&volume)glyph(500,300,280,150,0);
 }
 if(volume){
  for(let i=0;i<20;i++){
   const x=271+i*38;
   if(i<14){g.fillStyle=o.ui_color;g.fillRect(x,629,16,48)}
   else{g.fillStyle=o.ui_dim_color;g.beginPath();g.arc(x+8,653,6,0,Math.PI*2);g.fill()}
  }
 }
 return switching||channel&&o.channel_bug_seconds>0||volume&&o.osd_duration>0;
}
let previewTick;
function previewFeature(canvas,id){
 clearTimeout(previewTick);
 canvas.removeAttribute('aria-busy');
 const g=canvas.getContext('2d');g.save();g.scale(canvas.width/1280,canvas.height/720);
 const redraw=()=>{if(canvas.isConnected&&view==='display')previewFeature(canvas,id)};
 if(!id&&view==='display'){
  const action=canvas.dataset.event||'',elapsed=action?(performance.now()-Number(canvas.dataset.begin))/1000:0;
  const active=displayDemo(g,canvas,elapsed,action);
  if(active&&action)previewTick=setTimeout(redraw,85);
 }else if(['art_guide','mosaic','teletext','live_guide','episode_browser'].includes(id)){
  // Preview in the panel language, never the selected audio track.
  const frames=tvSamples[locale]||tvSamples.fr;
  const key=id+(featureDraft?.values.episode_browser&&id!=='episode_browser'?'_browse':'');
  const pageKey=guideFields[id]&&[id,...guideFields[id].map(k=>pageValue(featureDraft.pages[k]))].join('_');
  const source=tvSamples.pages?.[locale]?.[pageKey]||frames[key];
  const frame=source&&tvImage(source,canvas);
  g.fillStyle='#0c1628';g.fillRect(0,0,1280,720);
  if(frame)g.drawImage(frame,0,0,1280,720);
 }else if(!id){g.restore();g.save();paintMire(g,{ui_color:'#21413e',ui_glow:false})}
 else{
  demoScene(g);
  const notices=tvSamples.notices?.[locale]||tvSamples.notices?.fr||{};
  const sample=notices[id]||{
   now_next:[[t('EN COURS   ').trim(),t('Le grand départ')],[t('À SUIVRE   ').trim(),t('Tous à bord')]],
   bedtime:[[t('VEILLE'),t('À la fin du programme')],[t('Annuler').toLocaleUpperCase(locale),t('Coucher')]],
   crt_remote:[[t('IMAGE'),t('Tube doux')]],
   intermissions:[[t('INTERLUDE'),t('Jingle entre deux épisodes')]],
   mixed_channels:[[t('PROGRAMMES'),t('Chaîne mixte · Horizons + Les Planètes')]],
   auto_scan:[[t('BIBLIOTHÈQUE'),t('Nouvelles vidéos · double vérification')]],
   google_home:[[t('COMMANDE VOCALE'),t('« Mets la chaîne 2 »')]]}[id];
  const h=sample.length*47+22,y=665-h;
  g.fillStyle='#101b31';g.fillRect(204,y,872,h);g.fillStyle='#57f9b8';g.fillRect(204,y,8,h);
  g.textBaseline='top';g.textAlign='left';
  sample.forEach(([label,title],i)=>{
   const top=y+13+47*i;
   g.font='bold 26px monospace';g.fillStyle='#57f9b8';g.fillText(label,232,top+3,173);
   g.font='bold 32px monospace';g.fillStyle='#fff6f1';g.fillText(title,420,top,632);
  });
 }
 g.restore();
}
function playDisplay(action=''){
 const canvas=$('featurePicture');if(view!=='display'||!canvas)return;
 $('featureExample').value='';canvas.setAttribute('aria-label',t('Mire indicative des options TV')+' · '+t('Bandeau et volume'));
 canvas.dataset.event=action;canvas.dataset.begin=performance.now();
 previewFeature(canvas,'');
}
// Both flags and page options share the TV revision, separate from the Studio draft.
let featureDraft=null,featureLoading=false,featureConflict=false;
function acceptFeatures(result){
 extraFeatures={...result,pages:{...pageDefaults,...result.pages}};
 featureDraft={values:{...result.values},pages:{...extraFeatures.pages}};
 featureConflict=false;
}
function featureChanged(k){
 if(k.startsWith('page_')){
  const field=k.slice(5);
  return featureDraft.pages[field]!==extraFeatures.pages[field];
 }
 return featureKeys.includes(k)&&featureDraft.values[k]!==extraFeatures.values[k];
}
const featureDirty=()=>!!featureDraft&&Object.keys(settingNames).some(featureChanged);
function featureScope(){
 return Object.entries(settingsByPage).filter(([,opts])=>Object.keys(opts).some(featureChanged)).map(([id])=>pageName(id)).join(', ');
}
function visibleFeatures(){return featureKeys.filter(k=>Object.hasOwn(settingsByPage[view]||{},k))}
async function showFeatures(reload=false){
 const root=$('featuresContent');root.hidden=!visibleFeatures().length;
 if(root.hidden){root.replaceChildren();return}
 if(featureLoading){if(!root.hidden)root.replaceChildren(note(t('Chargement…')));return}
 if(!reload&&featureDirty()){drawFeatures();return}
 if(reload&&featureDirty()&&!confirm(t('Abandonner les options TV : {pages} ?',{pages:featureScope()})))return;
 const session=epoch;featureLoading=true;root.replaceChildren(note(t('Chargement…')));
 try{
  const d=await api('features',{});
  acceptFeatures(d);
  if(!root.hidden)drawFeatures();
  syncMix();
 }catch(e){
  if(!e.obsolete&&!root.hidden){
   if(featureDraft)drawFeatures();else root.replaceChildren(btn(t('Réessayer'),()=>showFeatures(true)));
   root.prepend(E('p','notice',e.message));
  }
 }finally{if(session===epoch){featureLoading=false;controls();focusSetting()}}
}
function syncMix(){
 const host=$('mixPanel');
 if(view==='programmes'&&host&&draft){
  if(!extraFeatures?.values.mixed_channels)host.replaceChildren();
  else if(!host.childElementCount)host.append(mixPanel(draft.channels[focusIndex]));
 }
}
function drawFeatures(saved=false,preferredExample){
 const d=extraFeatures,{values,pages}=featureDraft,root=$('featuresContent'),flags=block('flagsGrid');
 const help=featureHelp(),featureList=visibleFeatures().map(id=>[id,settingLabel(id),help[id]]);
 const message=E('p','extNotice',saved?t('Options enregistrées.'):'');message.setAttribute('role','status');
 const voice={disabled:t('désactivée'),unconfigured:t('clés à renseigner sur la box'),online:t('connectée'),missing_sdk:t('module à installer'),error:t('connexion impossible'),connecting:t('connexion en cours')};
 const scope=hint('');
 const saveTV=btn(t('Appliquer les options TV'),async()=>{
  if(featureBusy||featureConflict||locked||!featureDirty())return;
  const prompt=t('Appliquer les options TV : {pages} ? Le brouillon reste séparé.',{pages:featureScope()});
  if(!confirm(prompt))return;
  if(!d.values.google_home&&values.google_home&&!confirm(t('Autoriser la connexion du lecteur au service externe configuré pour le pilotage vocal ?')))return;
  const session=epoch;featureBusy=true;controls();message.textContent=t('Enregistrement…');
  try{
   const r=await api('features',{revision:d.revision,values,pages});
   if(r.revision!==d.revision+1||featureKeys.some(k=>r.values?.[k]!==values[k])||
      Object.keys(pageDefaults).some(k=>r.pages?.[k]!==pages[k]))throw new Error(t('Résultat incertain. Rechargez les options TV.'));
   acceptFeatures(r);drawFeatures(true);syncMix();
  }catch(e){
   if(!e.obsolete){featureConflict=e.status===409||!e.status||e.status>=500;report(e,message);updateScope()}
  }finally{if(session===epoch){featureBusy=false;controls()}}
 },'primary','saveFeatures');
 function updateScope(){
  saveTV.disabled=featureConflict||!featureDirty();
  scope.textContent=featureConflict?t('Rechargez les options TV avant de continuer.'):featureDirty()?t('Options TV à appliquer : {pages}',{pages:featureScope()}):t('Enregistrement indépendant du brouillon.');
 }
 const canvas=mireCanvas('featurePicture',t('Mire indicative des options TV'));
 const display=view==='display';
 const cycle=E('p','guideCycle');cycle.id='guideCycle';cycle.setAttribute('role','status');
 if(display)flags.append(cycle,hint(t('Chaque appui sur Guide passe à la vue cochée suivante. OK ouvre la chaîne sélectionnée. Retour ferme la vue sans zapper.')));
 const example=pick('featureExample','',[],preview);
 function preview(id){
  example.value=id;canvas.dataset.event='';
  canvas.setAttribute('aria-label',t('Mire indicative des options TV')+' · '+example.selectedOptions[0].textContent);
  previewFeature(canvas,id);
 }
 function redraw(preferred){
  const order=guideViews.filter(id=>values[id]).map(settingLabel);
  cycle.textContent=order.length?t('Touche Guide : {order}',{order:[...order,t('Fermer')].join(' → ')}):t('Touche Guide inactive : aucune vue cochée.');
  const available=featureList.filter(([id])=>values[id]||guideViews.includes(id));
  example.replaceChildren(new Option(display?t('Bandeau et volume'):t('Mire seule'),''),...available.map(([id,title])=>new Option(title,id)));
  example.disabled=!available.length;
  preview(available.some(([id])=>id===preferred)?preferred:display?'':available[0]?.[0]||'');
 }
 function changed(){
  updateScope();controls();message.textContent=featureDirty()?t('Modifications non enregistrées.'):'';
 }
 for(const [id,title,help] of featureList){
  const guide=guideViews.includes(id);
  const toggle=flag(title,values[id],on=>{
   values[id]=on;redraw(on?id:example.value);changed();
  },'feature_'+id,guide?'':help);
  if(!guide){flags.append(toggle);continue}
  const detail=hint(help);detail.id='help_'+id;
  toggle.querySelector('input').setAttribute('aria-describedby',detail.id);
  const show=btn(t('Aperçu'),()=>{
   preview(id);
   // On short screens the monitor scrolls with the form instead of covering it.
   const bounds=canvas.getBoundingClientRect();
   if(bounds.top<0||bounds.bottom>innerHeight){
    canvas.tabIndex=-1;canvas.focus({preventScroll:true});canvas.scrollIntoView({block:'center'});
   }
  },'flat');
  show.setAttribute('aria-label',t('Aperçu')+' · '+title);show.setAttribute('aria-controls',canvas.id);
  const card=block('guideView',block('bar',toggle,show),detail,pageControls(id,pages,()=>{preview(id);changed()}));
  card.setAttribute('role','group');card.setAttribute('aria-label',title);flags.append(card);
 }
 redraw(preferredExample);
 const panel=block('stack featurePanel',label(t('Exemple affiché'),example,display?t('Vous pouvez régler et prévisualiser chaque vue sans la cocher. La TV reste inchangée tant que vous n’appliquez pas les options.'):t('Mire indicative. Aucun changement sur la TV avant application.')));
 if(display){
  panel.append(block('buttons',btn(t('Bandeau'),()=>playDisplay('banner'),'','showBanner'),
   btn(t('Volume et message'),()=>playDisplay('message'),'','showVolume'),btn(t('Zapper'),()=>playDisplay('zap'),'','showZap'),
   btn(t('Vue fixe'),()=>playDisplay(),'flat','showStill')),hint(t('Durées réelles dans cet aperçu. 0 s laisse le bandeau ou le volume affiché. Sans effet, le maintien retarde le changement d’image.')));
 }
 const editor=E('fieldset','stack');editor.id='featureFields';
 if(view==='programmes')flags.append(note(t('Clips disponibles : {count}',{count:d.clips})));
 if(view==='integrations')flags.append(note(t('Commande vocale : {status}',{status:voice[d.voice]||t('non disponible')})));
 const screen=block('stack featureScreen',block('bezel',canvas),panel);
 const tools=block('stack',flags,scope,block('buttons',saveTV,btn(t('Recharger les options TV'),()=>showFeatures(true),'','reloadFeatures')),message);
 if(display)editor.append(screen,sheet(t('Options TV'),tools));
 else editor.append(E('h3','',t('Options TV')),block('split featureLayout',screen,tools));
 root.replaceChildren(editor);updateScope();
}
function drawIR(d,feedback=''){
 const root=$('infraContent'),status=E('p','extNotice',feedback),list=block('stack');status.setAttribute('role','status');
 const defaults=d.defaults||{},yaml=d.yaml||{},studio=d.available?d.keys:{};
 const base={...defaults,...yaml},active={...base,...studio};
 const title=a=>a==='none'?t('Désactivée'):actionLabel(a);
 const source=code=>Object.hasOwn(studio,code)?'Studio':Object.hasOwn(yaml,code)?'YAML':t('Par défaut');
 const codes=Object.keys(active),powerKeys=codes.filter(k=>active[k]==='power');
 const keyName=input('text','irKey','',()=>{},{maxLength:52,autocomplete:'off',placeholder:'KEY_HOME'});
 const choice=pick('irAction','guide',d.actions.map(x=>[x,actionLabel(x)]),()=>{});
 function selectKey(code){
  keyName.value=code;
  choice.value=d.actions.includes(active[code])?active[code]:'guide';diagnose();
 }
 const conflict=hint('');conflict.setAttribute('role','status');
 function diagnose(){
  const code=keyName.value.trim().toUpperCase(),action=choice.value;
  const others=action==='none'?[]:codes.filter(k=>k!==code&&active[k]===action);
  const diff=Object.hasOwn(active,code)&&active[code]!==action;
  conflict.textContent=[diff?t('Ce code commande déjà : {action} ({source}).',{action:title(active[code]),source:source(code)}):'',
   others.length?t('Même action sur : {keys}. Plusieurs touches sont possibles.',{keys:others.join(', ')}):''].filter(Boolean).join(' ');
 }
 keyName.addEventListener('input',diagnose);choice.addEventListener('change',diagnose);
 const refresh=async payload=>{try{cancelLearn();const r=await api('ir',payload);if(view==='infra')drawIR(r,t('Affectations mises à jour.'))}catch(e){report(e,status)}};
 const learn=btn(t('Écouter une touche'),async()=>{
   if(learn.dataset.listening==='yes'){cancelLearn();done(t('Écoute annulée.'));return}
   const token=++learner;keyName.value='';learn.dataset.listening='yes';learn.textContent=t('Annuler l’écoute');status.textContent=t('Appuyez sur la télécommande dans les 15 secondes…');
   async function listen(body){
     try{
       const stateIR=await api('ir',body);if(token!==learner||view!=='infra')return;
       if(stateIR.learning){learnTimer=setTimeout(()=>listen({}),450);return}
       if(stateIR.captured){
        const code=stateIR.captured;selectKey(code);
        list.querySelector('[data-pending]')?.remove();
        if(!Object.hasOwn(active,code)){
         choice.value='enter';diagnose();
         const row=block('irLine',E('code','',code),put(E('span','',t('Sans affectation')),E('small','',t('Touche détectée · non enregistrée'))),btn(t('Modifier'),()=>{keyName.value=code;diagnose();choice.focus()}));
         row.dataset.pending='yes';list.prepend(row);
        }
        $('irFilter').value='';search.value=code;search.dispatchEvent(new Event('input'));
        done(t('Touche reçue. ')+(Object.hasOwn(active,code)?title(active[code])+' · '+source(code)+'.':t('Aucune action attribuée.'))+t(' Seul l’enregistrement modifie la touche.'));
       }
       else done(stateIR.unrecognized?t('Signal reçu sans code identifiable. Affectez une touche clavier distincte dans le logiciel du récepteur.'):
        !stateIR.opened?t('Récepteur non ouvert. Vérifiez le branchement et la configuration, puis relancez l’écoute.'):
        t('Aucun code reçu. Testez une touche connue. Si elle fonctionne, associez d’abord le nouveau bouton à une touche libre dans le logiciel du récepteur, puis relancez l’écoute.'));
     }catch(e){if(token===learner&&!e.obsolete)done(e.message)}
   }
   await listen({op:'learn'});
 },'','irLearn');
 function done(s){learn.dataset.listening='no';learn.textContent=t('Écouter une touche');status.textContent=s}
 const bind=btn(t('Enregistrer la touche'),()=>{
    const code=keyName.value.trim().toUpperCase();if(!/^(?:KEY|BTN)_[A-Z0-9_]{1,48}$/.test(code)){status.textContent=t('Code attendu : KEY_… ou BTN_…');return}
    if(Object.hasOwn(active,code)&&!confirm(t('Remplacer « {action} » pour {code} ?',{action:title(active[code]),code})))return;
    refresh({op:'bind',key:code,action:choice.value,revision:d.revision});
 },'primary','irSave');
 learn.disabled=bind.disabled=!d.available;
 const holdLabels={mute:t('Muet (par défaut)'),info:t('Info'),none:t('Désactivé')};
 const supported=Object.hasOwn(holdLabels,d.pairing_hold);
 const hold=pick('irPairHold',d.pairing_hold,Object.entries(holdLabels),previewHold);
 const holdCodes=hint('');
 const saveHold=btn(t('Enregistrer le raccourci'),()=>{
  if(hold.value==='none'&&!confirm(t('Désactiver l’appui long pour le Guide TV et la validation de l’association ?')))return;
  refresh({op:'replace',revision:d.revision,keys:studio,pairing_hold:hold.value});
 },'primary','irPairSave');
 function previewHold(){
  const assigned=codes.filter(k=>active[k]===hold.value);
  holdCodes.textContent=hold.value==='none'?'':assigned.length?t('Codes associés : ')+assigned.join(' · '):t('Aucun code associé à cette action.');
  saveHold.disabled=hold.disabled||hold.value===d.pairing_hold||(!assigned.length&&hold.value!=='none');
 }
 hold.disabled=!d.available||!supported;previewHold();
 const pairing=sheet(t('Guide TV et association'),
  hint(t('Pour ajouter une touche OK, cliquez sur « Écouter une touche », appuyez sur le bouton voulu, choisissez « OK / Valider » et enregistrez la touche.')),
  label(t('Appui long pour le Guide TV'),hold),holdCodes,
  hint(supported?t('Maintenez la touche 3 secondes puis relâchez. En lecture, hors menus, elle ouvre le Guide TV. En veille, elle ouvre l’association du navigateur. Sur l’écran de choix du rôle, répétez ce geste pour afficher le code. OK permet aussi d’ouvrir et de valider l’association.'):t('Le raccourci nécessite une mise à jour du lecteur.')),saveHold);
 pairing.id='irPairing';
 const power=sheet(t('Veille et réveil'),
  note(powerKeys.length?t('Codes associés : ')+powerKeys.join(' · '):t('Aucun code associé à la veille.')),
  hint(t('Appui bref : veille ou réveil du lecteur. La box reste allumée.')));
 power.id='irPower';
 if(d.power_hold && powerKeys.length){
  const {seconds,confirm}=d.power_hold;
  power.append(note(t('Éteindre la box : maintenez Power {seconds} s, puis relâchez.',{seconds})),
   hint(t('Au message sur la TV, appuyez brièvement sur la même touche dans les {confirm} s. Une autre touche ou l’attente annule l’arrêt. Seule la télécommande peut confirmer.',{confirm})));
 }
 const floor={standby:t('À volume zéro, hors mode muet, un appui supplémentaire sur Volume − met aussi en veille, sans éteindre la box.'),
  disabled:t('La veille à volume minimum est désactivée.'),tv:t('Le volume est réglé par la TV : Volume − ne peut pas éteindre la box.'),
  local_command:t('Attention : à volume zéro, hors mode muet, Volume − déclenche la commande locale d’arrêt.')};
 if(floor[d.volume_floor])power.append(hint(floor[d.volume_floor]));
 const empty=note(t('Aucun code correspondant.'));
 const search=input('search','irSearch','',value=>{
  const query=value.trim().toLowerCase();let found=false;
  for(const row of list.children){row.hidden=!!($('irFilter').value&&row.dataset.action!==$('irFilter').value)||!row.textContent.toLowerCase().includes(query);if(!row.hidden)found=true}
  empty.hidden=found;
 },{placeholder:t('Ex. KEY_POWER, volume, YAML'),autocomplete:'off'});
 const order=code=>Object.hasOwn(studio,code)?0:Object.hasOwn(yaml,code)?1:active[code]==='power'?2:3;
 codes.sort((a,b)=>order(a)-order(b));
 for(const code of codes){
  const custom=Object.hasOwn(studio,code),fallback=Object.hasOwn(base,code)?title(base[code]):t('Sans affectation');
  const caption=put(E('span','',title(active[code])),E('small','',source(code)+(custom?t(' · Base : ')+fallback:'')));
  const edit=btn(t('Modifier'),()=>{selectKey(code);choice.focus()});edit.disabled=!d.available;
  const reset=custom?btn(t('Rétablir'),()=>{
   if(confirm(t('Rétablir {code} : {fallback} ?',{code,fallback})))refresh({op:'forget',key:code,revision:d.revision});
  },'flat'):null;
  const row=block('irLine',E('code','',code),caption,edit,reset);row.dataset.action=active[code];list.append(row);
 }
 list.classList.add('irList');empty.hidden=!!codes.length;
 const summary=t('{studio} Studio · {yaml} YAML · {defaults} par défaut',{studio:codes.filter(k=>Object.hasOwn(studio,k)).length,yaml:codes.filter(k=>source(k)==='YAML').length,defaults:codes.filter(k=>!Object.hasOwn(studio,k)&&!Object.hasOwn(yaml,k)).length});
 const help=put(E('details'),E('summary','',t('Pourquoi une touche reste-t-elle invisible ?')),note(t('Testez une touche connue, puis le nouveau bouton. Si seul le nouveau bouton reste muet, le récepteur ne transmet peut-être pas encore de code clavier.')),hint(t('Dans le logiciel du récepteur USB, associez ce bouton à une touche libre du clavier, sans effacer les autres. Pour obtenir OK, choisissez Entrée (KEY_ENTER). Rebranchez le récepteur au lecteur et relancez l’écoute.')));help.id='irReceiverHelp';
 const editor=sheet(t('Apprendre une touche'),note(!d.available?t('Précisez le récepteur dans la configuration de la box.'):d.opened?t('Récepteur ouvert · écoute uniquement sur demande.'):t('Récepteur configuré mais non ouvert. Saisie manuelle disponible.')),learn,help,label(t('Code Linux'),keyName),label(t('Action sur la TV'),choice),conflict,bind,status);
 const backup=btn(t('Exporter'),()=>{
  const a=E('a');a.download='nostalgiabox-ir.json';
  const doc=supported?{format:'nbx-ir-2',keys:studio,pairing_hold:d.pairing_hold}:{format:'nbx-ir-1',keys:studio};
  a.href=URL.createObjectURL(new Blob([JSON.stringify(doc,null,2)],{type:'application/json'}));
  a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
 },'','irExport');
 const file=E('input');file.type='file';file.accept='.json';file.id='irFile';file.hidden=true;
 const restore=btn(t('Importer'),()=>file.click(),'','irImport');
 file.onchange=async()=>{
  const f=file.files[0];file.value='';if(!f)return;
  try{
   if(f.size>32768)throw Error();
   const raw=await f.text(),doc=JSON.parse(raw),keys=doc.keys;
   if(!restore.isConnected)return;
   const legacy=doc.format==='nbx-ir-1'&&Object.keys(doc).length===2;
   if(!legacy&&(!supported||doc.format!=='nbx-ir-2'||Object.keys(doc).length!==3||
      typeof doc.pairing_hold!=='string'||!Object.hasOwn(holdLabels,doc.pairing_hold)))throw Error();
   if(!keys||typeof keys!=='object'||Array.isArray(keys)||Object.keys(keys).length>180||
     Object.entries(keys).some(([k,a])=>!/^(?:KEY|BTN)_[A-Z0-9_]{1,48}$/.test(k)||!d.actions.includes(a)))throw Error();
   const next={...base,...keys},changed=[...new Set([...codes,...Object.keys(keys)])].filter(k=>next[k]!==active[k]);
   const changes=changed.slice(0,8).map(k=>k+' → '+(next[k]?title(next[k]):'—'));
   const payload={op:'replace',revision:d.revision,keys};
   if(!legacy){
    payload.pairing_hold=doc.pairing_hold;
    changes.unshift(t('Appui long : {action}',{action:holdLabels[doc.pairing_hold]}));
   }
   if(confirm([t('Remplacer les personnalisations Studio ? {n} changement(s).',{n:changed.length+Number(!legacy&&doc.pairing_hold!==d.pairing_hold)}),...changes].join('\n')))refresh(payload);
  }catch{status.textContent=t('Fichier de touches invalide. Aucune modification.')}
 };
 const resetAll=btn(t('Tout rétablir'),()=>{if(confirm(t('Retirer les personnalisations Studio et revenir aux réglages de base et YAML ?')))refresh({op:'replace',revision:d.revision,keys:{},...(supported?{pairing_hold:'mute'}:{})})},'flat','irReset');
 restore.disabled=backup.disabled=!d.available;resetAll.disabled=!d.available||(!Object.keys(studio).length&&(!supported||d.pairing_hold==='mute'));
 editor.append(hint(t('Pour ajouter OK, associez le bouton à Entrée dans le logiciel du récepteur. Studio reconnaît déjà KEY_ENTER par défaut.')),file,block('buttons',backup,restore,resetAll),hint(t('La sauvegarde contient uniquement vos personnalisations Studio.')));
 root.replaceChildren(heading(t('Télécommande infrarouge'),t('Le lecteur reconnaît ces codes. Utilisez « Écouter une touche » pour identifier un bouton de la télécommande.')),
  block('split',block('stack',editor,pairing,power),sheet(t('Affectations'),
   note(d.defaults?summary:t('Fonctions de base indisponibles avec cette version du lecteur.')),
   hint(t('Ce sont des codes clavier, pas des boutons détectés. Un récepteur programmable associe les boutons aux codes en interne. « Écouter une touche » permet de voir le code reçu et son action, sans rien modifier.')),
   label(t('Afficher les codes par action'),pick('irFilter','',[['',t('Toutes les actions')],...[...new Set(Object.values(active))].map(a=>[a,title(a)])],()=>{
    search.value='';search.dispatchEvent(new Event('input'));
   })),
   hint(t('Priorité : Studio, puis YAML, puis réglages par défaut. Rétablir retire la personnalisation Studio. Désactiver neutralise la touche.')),
   label(t('Rechercher un code, une action ou une source'),search),list,empty)));
}
function paths(c){return [c.folder,...(c.additional||[])]}
function files(c){
 const out=new Map();
 for(const path of paths(c)){
  const [base,...sub]=path.split('/'),prefix=sub.length?sub.join('/')+'/':'';
  if(!Object.hasOwn(data.library,base))continue;
  for(const ep of data.library[base])if(ep.title.startsWith(prefix)&&!out.has(ep.id))out.set(ep.id,{...ep,title:(paths(c).length>1?path+'/':'')+ep.title.slice(prefix.length)});
 }
 return [...out.values()];
}
function folderPicker(c,sch){
 const node=block('folderList'),chips=block('currentDirs'),location=E('bdi','dirPath'),tree=block('folderScroll');tree.id='folderTree';
 const dirs=data.directories||Object.keys(data.library);let path='';
 const update=names=>{
   if(!names.length){text('editError',t('Conservez au moins un dossier ou utilisez « Remplacer ».'));return}
   if(names.length>16){text('editError',t('Maximum : 16 dossiers par chaîne.'));return}
   const next={...c,folder:names[0],additional:names.slice(1)},ids=new Set(files(next).map(e=>e.id));
   const removed=c.selection.filter(id=>!ids.has(id)),lost=sch.filter(s=>s.channel===c.number&&s.episode&&!ids.has(s.episode));
   if((lost.length||removed.length)&&!confirm(t('Retirer {episodes} épisode(s) de la sélection et remettre {times} horaire(s) en lecture de chaîne ?',{episodes:removed.length,times:lost.length})))return;
   if(names.includes(c.fallback))delete c.fallback;
   c.folder=next.folder;c.additional=next.additional;c.selection=c.selection.filter(id=>ids.has(id));for(const s of lost)s.episode=null;
   change();drawPrograms();
 };
 for(const nm of paths(c)){
  const chip=btn(nm+' ×',()=>update(paths(c).filter(x=>x!==nm)));chip.setAttribute('aria-label',t('Retirer ')+nm);chips.append(chip);
 }
 function browse(next){
   path=next;location.textContent=path?t('Médias / ')+path:t('Médias');tree.replaceChildren();
   if(path)tree.append(btn(t('↑ Remonter'),()=>browse(path.split('/').slice(0,-1).join('/')),'flat'));
   const children=dirs.filter(s=>s.split('/').slice(0,-1).join('/')===path);
   for(const name of children){
      const add=btn(paths(c).includes(name)?t('Choisi'):t('+ Ajouter'),()=>update([...paths(c),name]));add.disabled=paths(c).includes(name);
      const enter=btn('› '+name.split('/').pop(),()=>browse(name));enter.title=name;
      tree.append(block('dirRow',enter,add));
   }
   if(path){
     const found=files({folder:path});tree.append(block('dirRow',E('span','folderCount',found.length+t(' vidéo(s)')),btn(t('Remplacer'),()=>update([path]))));
     for(const ep of found.slice(0,8))tree.append(block('dirRow',hint(ep.title)));
     if(found.length>8)tree.append(hint(t('… et ')+(found.length-8)+t(' autres vidéos.')));
   }else if(!children.length)tree.append(note(t('Aucun dossier. Vérifiez Stockage puis actualisez.')));
   tree.scrollTop=0;
 }
 browse('');node.append(E('strong','',t('Dossiers de la chaîne')),chips,location,tree,hint(t('Ouvrez un dossier pour voir ses sous-dossiers ou remplacer la sélection. Les vidéos communes ne sont prises qu’une fois.')));
 return node;
}
function mixPanel(c){
 const count=input('number','mixCount',2,()=>{},{min:1,max:16}),prefix=input('text','mixPrefix','Mix',()=>{},{maxLength:32});
 const status=E('p','notice');
 const generate=btn(t('Générer le brouillon'),async()=>{
  generate.disabled=true;const source=draft;
  try{
    const r=await api('mix',{folders:paths(c),count:count.valueAsNumber,prefix:prefix.value});
    if(draft!==source||locked||view!=='programmes')return;
    if(draft.channels.length+r.channels.length>32)throw new Error(t('Maximum : 32 chaînes.'));
    const used=new Set(draft.channels.map(ch=>ch.number));focusIndex=draft.channels.length;
    for(const row of r.channels){while(used.has(row.number))row.number++;used.add(row.number);draft.channels.push(row)}
    change();drawPrograms();text('editStatus',r.channels.length+t(' chaînes mixtes ajoutées au brouillon. Vérifiez puis enregistrez.'));
  }catch(e){report(e,status)}finally{generate.disabled=false}
 },'primary','mixCreate');
 return sheet(t('Chaînes mixtes'),note(t('Répartir toutes les vidéos des dossiers choisis entre de nouvelles chaînes, sans modifier la chaîne source. Les listes générées sont fixes.')),block('fields',label(t('Préfixe'),prefix),label(t('Nombre de chaînes'),count)),generate,status);
}

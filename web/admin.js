// Only indexed media IDs and fixed maintenance operations cross the gateway.
function saveReport(name,value){
 const a=E('a');a.download=name+'.json';
 a.href=URL.createObjectURL(new Blob([typeof value==='string'?value:JSON.stringify(value,null,2)],{type:'application/json'}));
 a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
}
function healthCards(s){
 const h=s.health||{},bars=block('stats');bars.id='healthBars';
 for(const [name,value] of [['CPU',h.cpu],['RAM',h.memory],[t('Stockage'),h.disk]]){
  const p=E('progress');p.max=100;p.setAttribute('aria-label',name);
  if(Number.isFinite(value))p.value=value;else p.hidden=true;
  bars.append(sheet(name,E('strong','',withUnit(value,'%')),p));
 }
 const rate=n=>withUnit(Math.round(n*8/10000)/100,t('Mb/s'));
 const rows=Object.entries(h.interfaces||{}).map(([name,[rx,tx]])=>[name,'↓ '+rate(rx)+' · ↑ '+rate(tx)]);
 const report=()=>saveReport('studio-diagnostic',{version:s.version,uptime:s.system?.uptime,temperature:s.system?.temperature,
  cpu:h.cpu,memory:h.memory,disk:h.disk,interfaces:Object.values(h.interfaces||{}),dropped:s.dropped,hardware:!!s.decoder,standby:s.standby});
 return block('stack',bars,facts(t('Système'),[[t('Dernier démarrage'),h.boot?new Date(h.boot*1000).toLocaleString(locale):null],...rows]),
  block('buttons',btn(t('Diagnostic anonymisé'),report,'','exportHealth')));
}
function carePanel(){
 const list=block('stack'),events=block('stack'),msg=hint('');msg.setAttribute('role','status');
 const root=sheet(t('Services et disques'),block('buttons',btn(t('Actualiser'),load,'','careLoad')),msg,list,events);
 async function query(body,show){
  if(root.inert||!root.isConnected)return;
  root.inert=true;msg.textContent=t('Chargement…');
  try{const response=await api('maintenance',{action:'care',...body});if(root.isConnected){msg.textContent='';show(response)}}
  catch(e){if(!e.obsolete)msg.textContent=body.op==='smart'?t('Lecture SMART impossible. Vérifiez le disque et ses permissions.'):t('Action indisponible.')}
  finally{root.inert=false}
 }
 function load(){query({op:'overview'},d=>{
  list.replaceChildren();events.replaceChildren();
  for(const disk of d.disks){
   const status=hint('');status.setAttribute('role','status');
   const check=btn('SMART',()=>{status.textContent='';query({op:'smart',disk:disk.name},s=>{
    const health=s.reason==='missing'?t('Installez smartmontools sur la box pour lire les données SMART.'):
     s.passed==null?t('État SMART inconnu : disque en veille ou lecture non prise en charge.'):s.passed?'SMART · OK':t('Alerte SMART');
    status.textContent=health+(Number.isFinite(s.temperature)?' · '+withUnit(s.temperature,'°C'):'');
   })});
   list.append(block('buttons',E('bdi','',disk.name+' · '+withUnit(Math.round(disk.size/1073741824),'GiB')),check,status));
  }
  const severity=pick('logLevel',4,[[3,t('Erreurs')],[4,t('Avertissements')],[6,t('Informations')]],()=>events.replaceChildren());
  list.append(label(t('Journaux filtrés'),severity));
  for(const [unit,info] of Object.entries(d.services)){
   const logs=btn(t('Journaux filtrés'),()=>query({op:'journal',unit,severity:Number(severity.value)},d=>{
    events.replaceChildren(facts(unit+' · '+d.events.length,d.events.map(r=>[new Date(r.time*1000).toLocaleString(locale),'P'+r.priority+' · '+(r.kind||unit)])),
       block('buttons',btn(t('Télécharger'),()=>saveReport('studio-'+unit,d.events))));
   }));
   const restart=btn(t('Redémarrer'),()=>{
    if(!pendingText()&&confirm(t('Redémarrer ce service en veille ?')+' '+unit))query({op:'restart',unit,confirm:true},()=>{msg.textContent=t('Demande envoyée. Actualisez pour vérifier.')});
   });
   restart.disabled=unit==='nbx-net-admin'||!d.restart||!state?.standby||info.state!=='active'||pendingText();
   list.append(block('buttons',E('bdi','',unit+' · '+info.state+' · ↻ '+info.restarts),logs,restart));
  }
 })}
 return root;
}
function snapshotList(preview){
 const list=block('stack'),message=hint('');message.setAttribute('role','status');
 const root=sheet(t('Sauvegardes locales'),hint(t('Configuration enregistrée uniquement, sans médias ni secrets.')),message,list);
 async function request(body){
  if(root.inert||!root.isConnected)return;
  root.inert=true;message.textContent=t('Chargement…');
  try{
   const d=await api('snapshots',body);if(!root.isConnected)return;
   message.textContent=d.failed?t('Action indisponible.'):body.op==='policy'?t('Modifications enregistrées.'):'';
   if(body.op==='download'){saveReport('studio-'+body.id.slice(0,19),d.file);return}
   const days=pick('snapshotDays',d.days,[[0,t('Désactivé')],[1,t('Chaque jour')],[7,t('Chaque semaine')]],()=>{});
   const keep=input('number','snapshotKeep',d.keep,()=>{},{min:1,max:30,step:1,required:true});
   list.replaceChildren(block('pair',label(t('Fréquence'),days),label(t('Copies à conserver'),keep)),
    block('buttons',btn(t('Enregistrer'),()=>{if(keep.reportValidity())request({op:'policy',days:+days.value,keep:+keep.value})},'','snapshotPolicy'),
     btn(t('Sauvegarder'),()=>request({op:'save'}),'','snapshotSave')));
   for(const item of d.items)list.append(block('buttons',E('span','',new Date(item.time*1000).toLocaleString(locale)+' · '+withUnit(Math.ceil(item.size/1024),'KiB')),
     btn(t('Télécharger'),()=>request({op:'download',id:item.id})),btn(t('Prévisualiser'),()=>preview(item.id),'snapshotPreview')));
  }catch(e){if(!e.obsolete)message.textContent=t('Action indisponible.')}
  finally{root.inert=false}
 }
 setTimeout(()=>request({op:'list'}),0);return root;
}
// Cache only directory names already returned by the index, never media or paths on disk.
function exploreFolder(){
 const home=t('Racine'), history=[{folder:'',offset:0}], branches=new Map(), expanded=new Set(['']);
 const tools=block('buttons ixTools'), path=E('nav','ixPath'), tree=E('details','ixTree');
 const list=block('ixList'), msg=hint(''), pages=block('buttons ixPages'), outline=block('ixOutline');
 const main=block('ixMain',pages,msg,list), root=sheet(t('Fichiers indexés'),tools,path,block('ixLayout',tree,main));
 let cursor=0, generation=0;
 msg.setAttribute('role','status');path.setAttribute('aria-label',t('Chemin du dossier'));
 tree.open=matchMedia('(min-width: 46rem)').matches;
 tree.append(E('summary','',t('Arborescence')),outline);
 $('explorer').replaceChildren(root);
 const active=()=>root.isConnected&&view==='storage';
 const here=()=>history[cursor], join=(a,b)=>a?a+'/'+b:b;
 const fail=e=>{if(active()&&!e.obsolete)msg.textContent=t('Action indisponible.')};
 function go(folder){
  if(folder!==here().folder){
   history.splice(cursor+1);history.push({folder,offset:0});
   if(history.length>80)history.shift();cursor=history.length-1;
  }
  if(!matchMedia('(min-width: 46rem)').matches)tree.open=false;
  load();
 }
 function control(title,fn,disabled,id){
  const b=btn(title,fn,'',id);b.disabled=disabled;return b;
 }
 function navigation(folder){
  const parts=folder?folder.split('/'):[];
  tools.replaceChildren(control('← '+t('Retour'),()=>{cursor--;load()},!cursor,'ixBack'),
   control(t('Suivant')+' →',()=>{cursor++;load()},cursor===history.length-1,'ixForward'),
   control(t('↑ Remonter'),()=>go(parts.slice(0,-1).join('/')),!folder,'ixUp'),
   btn(t('Actualiser'),()=>{branches.delete(folder);load()}));
  path.replaceChildren();let dir='';
  for(const name of [home,...parts]){
   if(dir||path.childElementCount){path.append(E('span','','›'));dir=join(dir,name)}
   const target=dir, b=btn(name,()=>go(target));b.dir='auto';
   if(dir===folder)b.setAttribute('aria-current','location');else expanded.add(dir);
   path.append(b);
  }
 }
 function remember(folder,offset,data){
  const rows=data.files.filter(row=>row.directory).map(row=>row.name);
  if(!branches.has(folder))branches.set(folder,new Map());
  const pages=branches.get(folder);
  pages.set(offset,{rows,more:rows.length===60&&offset+60<data.total});
 }
 async function expand(folder,offset=0){
  const stamp=generation;
  try{
   const data=await api('explore',{op:'list',folder,offset});
   if(!active()||stamp!==generation)return;
   remember(folder,offset,data);expanded.add(folder);drawTree();
  }catch(e){if(stamp===generation)fail(e)}
 }
 function drawTree(){
  function branch(folder,name){
   const children=block('ixChildren'),open=expanded.has(folder),pages=branches.get(folder);
   const toggle=btn(open?'▾':'▸',()=>{
    if(open)expanded.delete(folder);
    else if(!pages?.has(0)){toggle.disabled=true;expand(folder).finally(()=>{toggle.disabled=false});return}
    else expanded.add(folder);
    drawTree();
   },'ixToggle');
   toggle.setAttribute('aria-label',name);toggle.setAttribute('aria-expanded',String(open));
   const link=btn(name,()=>go(folder),'ixLink');link.dir='auto';
   if(here().folder===folder)link.setAttribute('aria-current','location');
   const node=block('ixNode',block('ixRow',toggle,link));
   const names=new Set();let more=0;
   if(pages)for(const [offset,page] of [...pages].sort((a,b)=>a[0]-b[0])){
    for(const n of page.rows)names.add(n);
    if(offset===more)more=page.more?offset+60:-1;
   }
   const prefix=folder?folder+'/':'';
   if(here().folder.startsWith(prefix)&&here().folder!==folder)names.add(here().folder.slice(prefix.length).split('/')[0]);
   if(!names.size&&more===-1)toggle.style.visibility='hidden';
   if(open){
    for(const n of names)children.append(branch(join(folder,n),n));
    if(more>=0)children.append(btn(t('Voir plus de dossiers'),()=>expand(folder,more),'ixLink'));
    node.append(children);
   }
   return node;
  }
  outline.replaceChildren(branch('',home));
 }
 async function probe(id){
  if(!active()||list.inert)return;
  const stamp=generation;
  list.inert=true;msg.textContent=t('Vérification…');
  try{
   await api('explore',{op:'read',id});
   for(let i=0;i<16&&active()&&stamp===generation;i++){
    await new Promise(resolve=>setTimeout(resolve,450));if(!active()||stamp!==generation)return;
    const result=await api('explore',{op:'result'});if(stamp!==generation)return;
    if(result.state==='done'){msg.textContent=withUnit(Math.round(result.rate/10485.76)/100,'MiB/s');return}
    if(result.state!=='reading')break;
   }
   if(stamp===generation)msg.textContent=t('Action indisponible.');
  }catch(e){if(stamp===generation)fail(e)}finally{if(stamp===generation)list.inert=false}
 }
 function page(offset){here().offset=offset;load()}
 async function load(){
  const stamp=++generation,{folder,offset}=here();
  navigation(folder);list.inert=false;list.replaceChildren();pages.replaceChildren();msg.textContent=t('Chargement…');
  if(stamp>1){
   path.querySelector('[aria-current]').focus({preventScroll:true});
   if(tools.getBoundingClientRect().top<0)tools.scrollIntoView({block:'start'});
  }
  try{
   const d=await api('explore',{op:'list',folder,offset});if(!active()||stamp!==generation)return;
   if(offset&&offset>=d.total){page(0);return}
   remember(folder,offset,d);expanded.add(folder);drawTree();
   if(offset)pages.append(btn('← '+t('Précédent'),()=>page(offset-60),'','ixPrev'));
   if(d.total)pages.append(E('span','',`${offset+1}–${offset+d.files.length} / ${d.total}`));
   if(offset+60<d.total)pages.append(btn(t('Suivant')+' →',()=>page(offset+60),'','ixNext'));
   msg.textContent=d.offline.length?t('Hors ligne')+' · '+d.offline.join(', '):'';
   if(!d.total)list.append(hint(t('Ce dossier est vide.')));
   const dirs=d.files.filter(r=>r.directory),files=d.files.filter(r=>!r.directory);
   if(dirs.length){
    const cards=block('ixCards');list.append(E('h4','',t('Dossiers')+' · '+dirs.length),cards);
    for(const row of dirs){
     const b=btn('',()=>go(join(folder,row.name)),'ixFolder flat');
     b.append(E('span','ixIcon'),E('bdi','',row.name));cards.append(b);
    }
   }
   if(files.length)list.append(E('h4','',t('Fichiers')+' · '+files.length));
   for(const row of files){
    const read=btn(t('Test de lecture en veille'),()=>probe(row.id));
    read.disabled=!state?.standby||d.scanning;
    list.append(block('ixFile',block('ixName',E('bdi','',row.name),hint(withUnit(Math.ceil(row.size/1048576),'MiB'))),read));
   }
  }catch(e){if(stamp===generation){drawTree();fail(e)}}
 }
 load();
}
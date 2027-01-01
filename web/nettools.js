function appendNetworkTools(root,d){
 const tools=d.tools,ipv4=d.ipv4;
 if(!tools||ipv4?.pending)return;
 const {hostname,tls={},speedHost}=tools;
 const verdict=value=>value===true?t('Réussi'):value===false?t('Échec'):t('non disponible');
 const identity=facts(t('Identité du lecteur'),[[t('Nom d’hôte'),hostname],
  [t('Nom présent dans le certificat'),verdict(tls.hostnameCovered)],
  [t('Expiration TLS'),tls.expires],['SHA-256',tls.sha256?.match(/.{1,8}/g)?.join(' ')]]);
 const diagnostics=sheet(t('Diagnostic réseau')),output=block('stack');
 const feedback=hint('');feedback.setAttribute('role','status');
 async function request(body,show){
  if(locked||root.inert||!root.isConnected||!studioAccess||view!=='network')return;
  root.inert=true;feedback.textContent=t('Chargement…');
  const write=body.action==='apply'||body.confirm===true||body.action==='rollback';
  try{
   const result=await api('network',body);
   if(!root.isConnected)return;
   feedback.textContent='';show(result);
  }catch(e){
   if(e.obsolete||!root.isConnected)return;
   const message=!e.status?networkFailure(body):t('Action indisponible.');
   if(write)root.replaceChildren(note(message),note(t('Modification non confirmée. Actualisez pour vérifier l’état avant de réessayer.')));
   else feedback.textContent=message;
  }finally{root.inert=false}
 }
 if(tls.sha256)identity.append(btn(t('Télécharger le certificat public'),()=>request({action:'certificate'},r=>{
  const link=E('a');link.download='NostalgiaBox.crt';
  link.href=URL.createObjectURL(new Blob([r.pem],{type:'application/x-pem-file'}));
  link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000);
 }),'','netCertificate'));
 const run=btn(t('Tester la passerelle, le DNS et Internet'),()=>request({action:'diagnose'},r=>{
  output.replaceChildren(facts('IPv4',[[t('Passerelle'),r.gateway||'—'],['ICMP',verdict(r.ping)],
   ['DNS',verdict(r.dns)],['HTTPS',verdict(r.internet)]]));
 }),'','netDiagnose');
 diagnostics.append(hint(t('Test manuel : DNS et HTTPS vers example.com.')),run);
 if(speedHost)diagnostics.append(btn(t('Mesurer le débit via {host}',{host:speedHost}),()=>{
  request({action:'speed'},r=>output.replaceChildren(note(withUnit(r.mbps,t('Mb/s')))));
 },'','netSpeed'));
 else diagnostics.append(hint(t('Débit : aucun serveur autorisé.')));
 diagnostics.append(output,feedback);root.append(block('split',diagnostics,identity));
 if(!ipv4?.available)return;
 const wired=d.editable&&d.interfaces.some(i=>i.kind==='ethernet'&&i.up&&i.address===d.current);
 for(const card of d.interfaces){
  const name=card.name;
  if(card.kind==='ethernet'&&d.editable){
   const result=block('barwrap');
   function render({enabled}){
    const title=enabled?t('Désactiver le réveil réseau'):t('Activer le réveil réseau');
    const toggle=btn(title,()=>{
     if(confirm(title+' · '+name+' ?'))request({action:'wol',name,expected:enabled,enabled:!enabled,confirm:true},render);
    },'','wolChange-'+name);
    result.replaceChildren(note(enabled?t('Activé'):t('Désactivé')),toggle);
   }
   root.append(sheet('Wake-on-LAN · '+name,hint(t('Réglage temporaire, selon le matériel.')),
    btn(t('Vérifier le réveil réseau'),()=>request({action:'wol',name},render),'','wol-'+name),result));
  }
  if(card.kind!=='wifi')continue;
  const profile=ipv4.profiles.find(p=>p.name===name),canEdit=wired&&profile?.editable;
  const panel=sheet('Wi-Fi · '+name),results=block('stack');
  function trial(tool,target,extra={}){
   if(!confirm(target+' · '+name+' ?\n'+networkWarning()))return;
   const body={action:'apply',tool,name,revision:profile.revision,confirm:true,...extra};
   request(body,r=>{
    // Only the normal, fresh network GET can enable confirmation.
    if(!r.ipv4?.pending){openNetwork();return}
    const refresh=undo=>undo?request(undo,openNetwork):openNetwork();
    root.replaceChildren(pendingIPv4(r.ipv4,false,refresh));
   });
  }
  if(canEdit&&profile.priorityMetric){
   const title=t('Priorité Ethernet · métrique Wi-Fi : {metric}',{metric:profile.priorityMetric});
   panel.append(btn(title,()=>trial('priority',title),'','priority-'+name));
  }
  const saved=ipv4.savedWifi||[],allow=canEdit&&profile.wifiTrial;
  if(!allow)panel.append(hint(t('Connexion Wi-Fi : ouvrez Studio via Ethernet et vérifiez le profil DHCP.')));
  if(saved.length){
   const list=pick('',saved[0],saved.map(s=>[s,s]),()=>{});
   panel.append(label(t('Réseaux enregistrés'),list));
   if(allow)panel.append(btn(t('Se connecter'),()=>trial('wifi',list.value,{ssid:list.value}),'','saved-'+name));
  }
  panel.append(btn(t('Rechercher les réseaux Wi-Fi'),()=>request({action:'scan',name},r=>{
   results.replaceChildren();
   if(!r.networks.length)results.append(hint(t('Aucun réseau détecté.')));
   const choices=[];
   for(const n of r.networks){
    results.append(E('bdi','',n.ssid+' · '+withUnit(n.signal,'dBm')+(n.psk?' · WPA2-PSK':'')));
    if(n.psk&&!saved.includes(n.ssid))choices.push([n.ssid,n.ssid]);
   }
   if(!allow||!choices.length)return;
   const password=input('password','', '',()=>{},{autocomplete:'new-password',minLength:8,maxLength:63,required:true,pattern:'[ -~]{8,63}'});
   const select=pick('',choices[0][0],choices,()=>{password.value=''});
   results.append(label('WPA2-PSK',select),label(t('Mot de passe Wi-Fi'),password),
    btn(t('Essayer ce réseau'),()=>{
     if(!password.reportValidity())return;
     const value=password.value;password.value='';
     trial('wifi',select.value,{ssid:select.value,password:value});
    },'primary','join-'+name));
  }),'','scan-'+name),results);
  root.append(panel);
 }
}

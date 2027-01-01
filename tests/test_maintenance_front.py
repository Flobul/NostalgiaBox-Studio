"""Optional JS behavior smoke test, no DOM package or network required."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / 'web' / 'maintenance.js'
CATALOG = SCRIPT.with_suffix('.en.json')


class FrontTests(unittest.TestCase):
    def test_safe_to_embed(self):
        source = SCRIPT.read_text() + CATALOG.read_text()
        # These are forbidden source strings, not executable expressions.
        for pattern in ('innerHTML', '</script', 'fetch(', 'localStorage', 'eval' + '('):
            self.assertNotIn(pattern, source)

    def test_english_catalog_and_placeholders(self):
        pairs = json.loads(CATALOG.read_text(), object_pairs_hook=list)
        catalog = dict(pairs)
        self.assertEqual(len(pairs), len(catalog), 'Duplicate translation key')
        literals = re.findall(r"\bt\('([^']*)'", SCRIPT.read_text())
        self.assertEqual({key.replace(r'\n', '\n') for key in literals}, set(catalog))
        for key, translation in catalog.items():
            self.assertTrue(translation.strip(), key)
            self.assertCountEqual(re.findall(r'\{\w+\}', key), re.findall(r'\{\w+\}', translation), key)

    def run_js(self, scenario):
        if not shutil.which('node'):
            self.skipTest('Optional Node runtime for JS test')
        result = subprocess.run(['node', '-e', r'''
const assert = require('node:assert/strict');
class Node {
  constructor(tag) { this.tag = tag; this.children = []; this.events = {}; }
  append(...items) { this.children.push(...items); }
  replaceChildren(...items) { this.children = items; }
  addEventListener(event, fn) { this.events[event] = fn; }
  setAttribute(name, val) { this[name] = val; }
  focus() {}
  querySelectorAll() { return this.all().filter(n => ['button','select'].includes(n.tag)); }
  all() { return [this,...this.children.flatMap(n => n instanceof Node ? n.all() : [])]; }
  get textContent() {return this.children.map(n=>n instanceof Node ? n.textContent : n).join('');}
  set textContent(t) {this.children=[t];}
}
const updates = new Node('div'), storage = new Node('div');
global.document = {createElement: tag => new Node(tag), getElementById: id => ({updatesContent:updates,storageContent:storage})[id] || updates.all().find(n=>n.id===id)};
global.window = global;
let confirmed = false;
const questions = [];
window.confirm = question => {questions.push(question); return confirmed;};
require(process.argv[1]);
function english(msg, params = {}) {
  const catalog = require(process.argv[2]);
  assert.ok(Object.hasOwn(catalog, msg), `Missing translation: ${msg}`);
  return catalog[msg].replace(/\{(\w+)\}/g, (_, key) => {
    assert.ok(Object.hasOwn(params, key), `Missing {${key}} in ${msg}`);
    return params[key];
  });
}
const flush = () => new Promise(resolve => setImmediate(resolve));
const button = (root, pattern) => root.all().find(n => n.tag === 'button' && pattern.test(n.textContent));
const clicks = [], notices = [];
const notice = (...args) => notices.push(args);
const empty = {git:[],mounts:[],apt:false,job:null,busy:false};
(async()=>{
''' + scenario + r'''
})().catch(err=>{console.error(err); process.exit(1)});
''', str(SCRIPT), str(CATALOG)], capture_output=True, text=True, timeout=8)
        self.assertEqual(0, result.returncode, result.stderr)

    def test_approved_studio_profile_first(self):
        self.run_js(r'''
const profiles = ['landonbtw/NostalgiaBox','Flobul/NostalgiaBox-Studio'].map((repo,i)=>({
  id:'p'+i, path:'/opt/player', branch:'main', repo:'https://github.com/'+repo+'.git'}));
const stop = initMaintenance({notice, t:english, api:async route=>route==='information' ? {installation:'git'} : {...empty,git:profiles}});
await flush();
const field = ()=>updates.all().find(n=>n.id==='nbxGit_repo');
assert.equal(field().value,profiles[1].repo);
assert.deepEqual(field().children.map(n=>n.value),[profiles[1].repo,profiles[0].repo]);
field().value=profiles[0].repo; await field().events.change();
assert.equal(field().value,profiles[0].repo);
assert.match(updates.textContent,/lose the Studio web interface/);
stop();
''')

    def test_manual_update_and_safe_release_notes(self):
        self.run_js(r"""
let version='1.4.0';
const notes='## Réseau\r\n\r\n- **IPv4** et `DNS`\n- [Guide](https://github.com/x/y)\n\n1. *Lire*\n2. [Piège](javascript:alert)\n\n<img onerror=alert()>\n```sh\n# test\n```';
const stop=initMaintenance({notice, api:async(route,body)=>{
  if(route==='information')return {installation:'copy',version};
  if(route==='maintenance'){assert.equal(body.action,'status');return empty;}
  assert.equal(route,'releases');clicks.push(body);
  return {state:'ready',branches:[],items:[{tag:'v2.0.0',pre:true},{tag:'v1.10.0',notes},{tag:'v1.5.0'}]};
}});
await flush();
const check=()=>button(updates,/Rechercher une mise à jour/);
const find=tag=>updates.all().filter(n=>n.tag===tag);
await check().events.click();
assert.equal(clicks.length,1);
assert.equal(find('h4')[0].textContent,'Réseau');
for(const tag of ['strong','ul','ol','code','em','pre'])assert.ok(find(tag).length,tag);
assert.equal(find('li').length,4);
assert.equal(find('img').length,0);
assert.equal(find('a').length,2);
assert.ok(find('a').every(a=>a.href.startsWith('https://github.com/')&&a.rel.includes('noopener')));
assert.match(find('a')[0].href,/Flobul\/NostalgiaBox-Studio\/releases\/tag\/v1\.10\.0$/);
assert.match(find('a')[0].textContent,/Mettre à jour par archive/);
version='1.10.0';await stop.refresh();assert.match(updates.textContent,/Cette version est à jour/);
version='1.11.0';await stop.refresh();assert.match(updates.textContent,/plus récente/);
assert.equal(find('a').length,1);
const field=updates.all().find(n=>n.id==='publicSource');field.value='landonbtw/NostalgiaBox';field.events.change();
assert.ok(!check());await button(updates,/GitHub/).events.click();
assert.doesNotMatch(updates.textContent,/plus récente|Mettre à jour par archive/);
stop();
""")

    def test_public_github_lookup(self):
        self.run_js(r'''
const studio = 'Flobul/NostalgiaBox-Studio', original = 'landonbtw/NostalgiaBox';
const stop = initMaintenance({notice, t:english, api:async (route, body)=>{
  if(route==='information') return {installation:'copy'};
  if(route==='maintenance') return empty;
  assert.equal(route,'releases');
  clicks.push(body);
  if(body.repo===studio) return {state:'missing'};
  if(body.repo==='limited/repo') return {state:'limited'};
  if(body.branch) return {state:'ready',date:body.branch==='main'?'2026-09-10':'2026-08-03'};
  return {state:'ready',items:[],branches:['fix/ui','main']};
}});
await flush();
const get = id=>updates.all().find(n=>n.id===id);
const lookup = ()=>button(updates,/GitHub|Check for a player update/).events.click();
const choose = async (id, value)=>{const field=get(id); field.value=value; await field.events.change();};
assert.deepEqual(clicks,[]);
assert.equal(get('publicSource').value,studio);
assert.deepEqual(get('publicSource').children.map(n=>n.value),[studio,original,'']);
await lookup();
assert.match(updates.textContent,/404/);
await choose('publicSource',original);
assert.match(updates.textContent,/lose the Studio web interface/);
assert.doesNotMatch(updates.textContent,/404/);
await lookup(); await flush();
assert.match(updates.textContent,/No releases/);
assert.match(updates.textContent,/Latest commit.*2026-09-10/);
await choose('publicBranch','fix/ui'); await flush();
assert.match(updates.textContent,/Latest commit.*2026-08-03/);
assert.deepEqual(clicks,[{repo:studio},{repo:original},{repo:original,branch:'main'},{repo:original,branch:'fix/ui'}]);
await choose('publicSource','');
assert.doesNotMatch(updates.textContent,/Latest commit|lose the Studio/);
const field=get('publicRepo');
field.value='https://github.com/Landonbtw/NostalgiaBox.git'; field.events.input();
assert.match(updates.textContent,/lose the Studio web interface/);
field.value='limited/repo'; field.events.input();
await lookup();
assert.match(updates.textContent,/rate limit/);
field.value='other/project'; field.events.input();
await lookup(); await flush();
assert.deepEqual(clicks.at(-1),{repo:'other/project',branch:'main'});
stop();
''')

    def test_english_overview_and_offline(self):
        self.run_js(r'''
let agent = {...empty, apt_local:{state:'unavailable'}};
const stop = initMaintenance({notice, t:english, api:async route=>{
  if (route==='information') return {installation:'copy',version:'1.2',media_mounts:[]};
  return agent;
}});
for (const root of [updates,storage]) assert.equal(root.textContent,'Reading information…');
await flush();
assert.match(updates.textContent,/Updates.*Player · 1\.2.*archive.*Operating system.*APT.*unavailable/);
assert.ok(updates.all().some(n=>n.tag==='h3' && n.textContent==='Operating system'));
assert.match(storage.textContent,/Shares and drives.*Mounts detected by the player.*No mounts.*No managed profiles/);
for (const root of [updates,storage]) assert.deepEqual(root.querySelectorAll().filter(n=>n.id!=='publicSource').map(n=>n.textContent),root===updates?['Refresh','Check for a player update']:['Refresh']);
agent = null;
await button(storage,/Refresh/).events.click();
for (const root of [updates,storage]) {
  assert.match(root.textContent,/Maintenance unavailable.*nbx-maint/);
  assert.deepEqual(root.querySelectorAll().filter(n=>n.id!=='publicSource').map(n=>n.textContent),root===updates?['Check for a player update','Retry']:['Retry']);
}
stop();
''')

    def test_english_update_previews(self):
        self.run_js(r'''
const profile = {id:'Lecteur',path:'/opt/Mes films/{repo}',repo:'https://git.example.org/fork',branch:'Actualiser'};
const pkg = {name:'Lecteur',installed:'1',candidate:'2'};
const apt_local = {state:'ready',packages:[pkg,{name:'ffmpeg'}],index_mtime:1700000000,
                   count:2,updates:[pkg],truncated:true};
Date.now = () => apt_local.index_mtime * 1000;
let job;
const stop = initMaintenance({notice, t:english, api:async(route,body)=>{
  if (route==='information') return {installation:'git'};
  if (body.action==='status') return {...empty,git:[profile],apt:true,apt_local,job};
  clicks.push(body);
  job = {id:'j',action:body.action,state:'done',token:'once',expires_in:90,profile:body.id,
         result:body.id ? {count:2,current:'a',target:'b',local_branch:'Monter'} : {count:1,packages:['Lecteur : 1 → 2']}};
  return {job};
}});
await flush();
assert.match(updates.textContent,/Git clone detected.*Clone folder.*HTTPS repository.*Source branch/);
assert.deepEqual(updates.all().filter(n=>n.tag==='option').map(n=>n.textContent),
  ['Flobul/NostalgiaBox-Studio','landonbtw/NostalgiaBox','Custom repository',profile.path,profile.repo,profile.branch]);
assert.match(updates.textContent,/Lecteur · installed: 1 · candidate: 2.*ffmpeg · not installed · candidate: unknown/);
assert.ok(updates.textContent.includes(new Date(Date.now()).toLocaleString('en-US')));
assert.match(updates.textContent,/2 known updates.*partial list \(1 of 2\).*Lecteur · 1 → 2/);
await button(updates,/Check version/).events.click();
assert.match(updates.textContent,/Local branch: Monter.*Current: a.*Proposed: b.*2 commits.*fast-forward/);
assert.ok(updates.textContent.includes(new Date(Date.now()+90000).toLocaleTimeString('en-US')));
assert.deepEqual(notices.pop(),['Check complete.',false]);
await button(updates,/Apply this version/).events.click();
assert.equal(questions.pop(),`Fast-forward Monter to Actualiser (b) in ${profile.path}?\n${profile.repo}\nThe player must be restarted.`);
await button(updates,/Check for updates/).events.click();
assert.match(updates.textContent,/Lecteur : 1 → 2.*1 package to update/);
await button(updates,/Apply Linux updates/).events.click();
assert.match(questions.pop(),/^Update 1 Linux package\?.*services.*restart.*power/i);
delete job.token;
await stop.refresh();
assert.match(updates.textContent,/preview has expired/);
assert.ok(!button(updates,/Apply/));
job.result.count=2;
job.token='invalid';
await stop.refresh();
assert.match(updates.textContent,/Incomplete preview/);
assert.ok(!button(updates,/Apply/));
assert.deepEqual(clicks,[{action:'git_preview',id:'Lecteur'},{action:'apt_preview'}]);
stop();
''')

    def test_english_storage_confirmations_and_feedback(self):
        self.run_js(r'''
const drive = {id:'Monter',type:'usb',fs:'exfat',uuid:'ABCD-1234',available:true,
               mounted:false,reconnect:false,target:'/media/Séries/{id}'};
const info = {media_mounts:[{target:'/media/Films',fs:'cifs',read_only:false}]};
let job, busy=false;
const stop = initMaintenance({notice, t:english, api:async(route,body)=>{
  if(route==='information') return info;
  if(body.action==='status') return {...empty,mounts:[drive],job,busy};
  clicks.push(body);
  job={id:'j',action:body.action,state:'done',profile:body.id,result:{message:'Montage vérifié.'}};
  return {job};
}});
await flush();
assert.match(storage.textContent,/Films.*SMB \(cifs\) · read\/write.*Managed profiles.*Monter · USB.*Not mounted/);
assert.match(storage.textContent,/USB reconnection: disabled/);
assert.match(storage.textContent,/standby/);
await button(storage,/Enable reconnection/).events.click();
assert.match(questions.pop(),/^Enable reconnection for Monter\?.*15 seconds/);
assert.deepEqual(clicks,[]);
confirmed=true;
await button(storage,/^Mount$/).events.click();
assert.equal(questions.pop(),`Mount exfat · UUID ABCD-1234 read-only at ${drive.target}?`);
assert.deepEqual(clicks,[{action:'mount',id:'Monter',confirm:true}]);
assert.deepEqual(notices.pop(),['Mount verified.',false]);
assert.match(storage.textContent,/Monter · Mount verified\./);
drive.mounted=true;
info.media_mounts.push({target:drive.target,fs:'exfat',read_only:true});
await stop.refresh();
assert.match(storage.textContent,/Mounted.*Detected by the player: exfat · read-only/);
confirmed=false;
await button(storage,/Unmount/).events.click();
assert.equal(questions.pop(),`Unmount ${drive.target}? Stop playback first.`);
job = {action:'unmount',state:'running'};
busy = true;
await stop.refresh();
for (const root of [storage,updates]) {
  assert.match(root.textContent,/Unmounting…/);
  assert.ok(root.querySelectorAll().every(n=>n.disabled));
}
job = {action:'unmount',state:'failed',error:'Actualiser'};
drive.issue='Lecteur';
busy=false;
await stop.refresh();
assert.deepEqual(storage.all().filter(n=>n.role==='alert').map(n=>n.textContent),['Actualiser','Lecteur']);
assert.equal(clicks.length,1);
stop();
''')

    def test_localize_job_and_drive_errors_not_identifiers(self):
        self.run_js(r'''
const drive = {id:'Lecteur',type:'usb',fs:'exfat',available:false,issue:'Reconnexion non autorisée.',
               target:'/media/Lecteur',reconnect:false,mounted:false};
const job = {profile:drive.id,action:'mount',state:'failed',error:'Support non monté.'};
const translated = {'Reconnexion non autorisée.':'Reconnection not allowed.',
                    'Support non monté.':'Drive not mounted.'};
const stop = initMaintenance({notice,t:english,apiError:msg=>translated[msg]??msg,
  api:async route=>route==='information'?{}:{...empty,mounts:[drive],job}});
await flush();
assert.deepEqual(storage.all().filter(n=>n.role==='alert').map(n=>n.textContent),
                 ['Lecteur · Drive not mounted.', 'Reconnection not allowed.']);
stop();
''')

    def test_detected_mounts_are_informational(self):
        self.run_js(r'''
const info = {media_mounts:[
  {target:'/media/Mes films',fs:'cifs',read_only:true,source:'//secret/Films',options:'secret',
   type:'usb',id:'secret',mounted:true,reconnect:true},
  {target:'/media/Séries',fs:'nfs4',read_only:false},
  {target:'/media/Archives',fs:'ext4',read_only:true},
  {target:'//secret/partage',fs:'cifs',read_only:true}
],apt:true,git:[{id:'secret'}]};
const stop = initMaintenance({notice, api:async(...args)=>{
  clicks.push(args);
  return args[0]==='information' ? info : empty;
}});
await flush();
assert.deepEqual(clicks.filter(a=>a[0]==='information'), [['information']]);
assert.deepEqual(clicks.filter(a=>a[0]!=='information'), [['maintenance',{action:'status'}]]);
assert.match(storage.textContent,/Montages détectés par le lecteur/);
assert.match(storage.textContent,/\/media\/Mes films.*SMB.*cifs.*lecture seule/);
assert.match(storage.textContent,/\/media\/Séries.*NFS.*lecture et écriture/);
assert.match(storage.textContent,/\/media\/Archives.*ext4.*lecture seule/);
assert.match(storage.textContent,/Aucun profil géré/);
assert.doesNotMatch(storage.textContent + updates.textContent,/secret/);
assert.deepEqual(storage.querySelectorAll().map(n=>n.textContent), ['Actualiser']);
assert.deepEqual(updates.querySelectorAll().filter(n=>n.id!=='publicSource').map(n=>n.textContent), ['Actualiser','Consulter les branches et releases GitHub']);
stop();
''')

    def test_only_mounted_profiles_absorb_matching_observations(self):
        self.run_js(r'''
const profile = {target:'/media/Films',id:'films',type:'smb',source:'//nas/films',mounted:true};
const info = {media_mounts:[{target:profile.target,fs:'cifs',read_only:true}]};
const stop = initMaintenance({notice, api:async(route,body)=>{
  if(route==='information') return info;
  if(body.action==='status') return {...empty,mounts:[profile]};
  clicks.push(body);
  return {job:{id:'j'}};
}});
await flush();
assert.equal(storage.textContent.split(profile.target).length-1, 1);
assert.doesNotMatch(storage.textContent,/Aucun montage/);
assert.match(storage.textContent,/Profils gérés.*films.*SMB.*cifs.*lecture seule/);
confirmed=true;
await button(storage,/Démonter/).events.click();
assert.deepEqual(clicks,[{action:'unmount',id:'films',confirm:true}]);
profile.mounted=false;
await button(storage,/Actualiser/).events.click();
assert.match(storage.textContent,/\/media\/Films.*cifs.*Profils gérés.*Non monté/);
assert.ok(button(storage,/Monter/).disabled);
assert.match(storage.textContent,/État incohérent/);
assert.ok(!button(storage,/Démonter/));
stop();
''')

    def test_independent_reader_and_agent_availability(self):
        self.run_js(r'''
let agent = null, reader = {media_mounts:[{target:'/media/Films',fs:'cifs',read_only:true}]};
const stop = initMaintenance({notice, api:async route=>{
  const data = route==='information' ? reader : agent;
  if (!data) throw new Error('secret');
  return data;
}});
await flush();
for (const root of [storage,updates]) {
  assert.match(root.textContent,/Maintenance indisponible.*nbx-maint/);
  assert.doesNotMatch(root.textContent,/secret|Aucun profil/);
  assert.deepEqual(root.querySelectorAll().filter(n=>n.id!=='publicSource').map(n=>n.textContent), root===updates?['Consulter les branches et releases GitHub','Réessayer']:['Réessayer']);
}
assert.match(storage.textContent,/\/media\/Films.*SMB.*lecture seule/);
agent = {...empty,mounts:[null]}; // Incompatible maintenance response
await button(storage,/Réessayer/).events.click();
assert.match(storage.textContent,/\/media\/Films.*Maintenance indisponible/);
agent = {...empty,mounts:[{id:'tv',type:'nfs',source:'nas:/tv',target:'/media/tv',mounted:true}]};
reader = null;
await button(storage,/Réessayer/).events.click();
assert.match(storage.textContent,/Lecteur indisponible/);
assert.doesNotMatch(storage.textContent,/secret|Aucun montage|Films|Maintenance indisponible/);
assert.ok(button(storage,/Démonter/).disabled);
for (reader of [{mounted:true},{media_mounts:null}]) {
  await button(storage,/Actualiser/).events.click();
  assert.match(storage.textContent,/Inventaire indisponible/);
  assert.doesNotMatch(storage.textContent,/Lecteur indisponible|Aucun montage/);
}
reader = {media_mounts:[]};
await button(storage,/Actualiser/).events.click();
assert.match(storage.textContent,/Aucun montage détecté/);
assert.ok(button(storage,/Démonter/).disabled);
assert.doesNotMatch(storage.textContent,/indisponible/);
agent = null;
await button(storage,/Actualiser/).events.click();
assert.ok(!button(storage,/Démonter/));
assert.deepEqual(notices, []);
stop();
''')

    def test_installation_is_not_git_authorization(self):
        self.run_js(r'''
const reader = {installation:'copy',version:'1.2.3',media_mounts:[]};
let agent = empty;
const stop = initMaintenance({notice, api:async(route,body)=>{
  if(route==='information') return reader;
  clicks.push(body);
  if (!agent) throw new Error('absent');
  return agent;
}});
await flush();
assert.match(updates.textContent,/1\.2\.3.*par copie.*[Aa]ucun dépôt Git actif.*archive/);
assert.doesNotMatch(updates.textContent,/Clone Git détecté/);
assert.ok(!button(updates,/Vérifier|Appliquer/));
agent = {...empty,git:[{id:'dev',path:'/opt/dev',repo:'https://git.example.org/dev',branch:'main'}]};
await button(updates,/Actualiser/).events.click();
assert.match(updates.textContent,/par copie.*archive.*\/opt\/dev/);
assert.ok(button(updates,/Vérifier/));
agent = empty;
reader.installation='git';
await button(updates,/Actualiser/).events.click();
assert.match(updates.textContent,/Clone Git détecté.*Aucun profil Git autorisé/);
assert.doesNotMatch(updates.textContent,/archive|par copie/);
assert.ok(!button(updates,/Vérifier|Appliquer/));
reader.installation='unknown';
await button(updates,/Actualiser/).events.click();
assert.doesNotMatch(updates.textContent,/Clone Git détecté|archive|par copie/);
agent=null;
reader.installation='copy';
await button(updates,/Actualiser/).events.click();
assert.match(updates.textContent,/par copie.*archive/);
assert.match(updates.textContent,/Maintenance indisponible/);
assert.ok(clicks.every(body=>body.action==='status'));
stop();
''')

    def test_local_apt_without_install_rights(self):
        self.run_js(r'''
let timer, apt_local = {state:'loading'};
window.setTimeout = (fn, delay) => (timer = {fn, delay});
window.clearTimeout = () => {timer = null;};
const stop = initMaintenance({notice, api:async(route,body)=>{
  if(route==='information') return {apt:true,apt_local:{state:'ready',count:999}};
  clicks.push(body);
  return {...empty,apt_local};
}});
await flush();
assert.match(updates.textContent,/Lecture des index locaux/);
assert.ok(timer && timer.delay <= 2000);
const packages = [{name:'mpv',installed:'9',candidate:'10'},{name:'ffmpeg',installed:null,candidate:'8'}];
apt_local = {state:'ready',packages, index_mtime:1700000000, count:2, truncated:true,
             updates:[{name:'liba:i386',installed:'1:2',candidate:'1:3'}]};
await timer.fn();
assert.equal(timer,null);
assert.ok(updates.all().some(n=>n.tag==='details' && !n.open && n.textContent.includes('Détails techniques') && n.textContent.includes('mpv')));
assert.match(updates.textContent,/mpv.*installée : 9.*proposée : 10.*ffmpeg.*non installé.*proposée : 8/);
assert.match(updates.textContent,/Index locaux.*2023/);
assert.match(updates.textContent,/2 mises à jour connues.*1 sur 2.*liba:i386.*1:2 → 1:3/);
assert.ok(!button(updates,/simuler|Appliquer|Installer/));
apt_local = {...apt_local,count:0,updates:[],truncated:false,index_mtime:null};
await stop.refresh();
assert.match(updates.textContent,/Aucune mise à jour connue/);
apt_local = {...apt_local,state:'no_index',count:null,packages:packages.map(p=>({...p,candidate:null}))};
await stop.refresh();
assert.match(updates.textContent,/Index locaux indisponibles/);
assert.match(updates.textContent,/mpv.*installée : 9/);
assert.doesNotMatch(updates.textContent,/Aucune mise à jour|0 mise|999|1970|null|undefined/);
apt_local = {state:'unavailable'};
await stop.refresh();
assert.ok(updates.all().some(n=>n.tag==='h3' && n.textContent==='Système d’exploitation'));
assert.match(updates.textContent,/Versions APT indisponibles/);
assert.doesNotMatch(updates.textContent,/Aucune mise à jour|Maintenance indisponible/);
assert.ok(clicks.every(body=>body.action==='status'));
stop();
''')

    def test_apt_lock_is_specific_to_studio(self):
        self.run_js(r'''
let apt = false;
const stop = initMaintenance({notice, api:async(route,body)=>{
  if(route==='information') return {apt:true};
  clicks.push(body);
  return {...empty,apt};
}});
await flush();
assert.match(updates.textContent,/APT.*index.*simulation.*installation.*verrouill.*Studio/);
assert.match(updates.textContent,/"apt": true.*\/etc\/nbx-maint\/policy\.json.*redémarr.*nbx-maint/);
assert.doesNotMatch(updates.textContent,/Linux désactiv|à jour disponible/);
assert.ok(!button(updates,/simuler|Appliquer/));
apt=true;
await button(updates,/Actualiser/).events.click();
assert.ok(button(updates,/Rechercher les mises à jour/));
assert.ok(!button(updates,/Appliquer/));
assert.deepEqual(clicks,[{action:'status'},{action:'status'}]);
stop();
''')

    def test_refresh_ignores_playback_and_stops_at_logout(self):
        self.run_js(r'''
const info = {version:'1.0',installation:'copy',media_mounts:[{target:'/media/TV',fs:'nfs',read_only:true}]};
let pending;
const stop = initMaintenance({notice, api:async(route,body)=>{
  clicks.push(body);
  if(route==='information') return pending || info;
  return empty;
}});
await flush();
const original = button(storage,/Actualiser/);
info.elapsed=100;
info.media_mounts[0].options='secret';
await stop.refresh({action:'apt_preview'});
assert.equal(button(storage,/Actualiser/), original);
assert.ok(clicks.every(body=>!body || body.action==='status'));
info.version='1.1';
await stop.refresh();
assert.match(updates.textContent,/1\.1/);
info.media_mounts[0].read_only=false;
await stop.refresh();
assert.match(storage.textContent,/NFS.*lecture et écriture/);
let resolve;
pending=new Promise(r=>{resolve=r});
const request=stop.refresh();
stop();
const count=clicks.length;
resolve(info);
await request;
await stop.refresh();
assert.equal(clicks.length,count);
assert.equal(updates.textContent+storage.textContent,'');
assert.deepEqual(notices,[]);
''')

    def test_admin_workflow(self):
        self.run_js(r'''
const git = ['studio','main'].map(branch => ({path:'/opt/nb',repo:'https://git.example.org/fork',branch,id:branch}));
const mounts = [{id:'films',type:'usb',fs:'exfat',uuid:'ABCD-1234',available:true,mounted:false,reconnect:false,target:'/srv/films'}];
let job = null;
async function api(route, body) {
  if(route==='information') return {version:'1.0',mounted:true}; // Older reader
  assert.equal(route, 'maintenance');
  if(body.action==='status') return {git,mounts,apt:true,job,busy:false};
  clicks.push(body);
  job={id:'j'+clicks.length,action:body.action,state:'done',profile:body.id,result:{message:'Terminé'}};
  if(body.action==='git_preview') Object.assign(job,{token:'once',expires_in:590,result:{count:2,current:'a'.repeat(40),target:'b'.repeat(40),local_branch:'studio'}});
  return {job};
}
  const stop = initMaintenance({api,notice});
  await flush();
  assert.equal(updates.all().filter(n=>n.tag==='select' && n.id?.startsWith('nbxGit_')).length,3);
  await button(updates,/Vérifier/).events.click(); await flush();
  assert.deepEqual(clicks,[{action:'git_preview',id:'studio'}]);
  await button(updates,/Appliquer/).events.click(); await flush();
  assert.equal(clicks.length,1);
  confirmed=true;
  await button(updates,/Appliquer/).events.click(); await flush();
  assert.deepEqual(clicks[1],{action:'apply',token:'once',confirm:true});
  await button(storage,/Monter/).events.click(); await flush();
  assert.deepEqual(clicks[2],{action:'mount',id:'films',confirm:true});
  await button(storage,/Activer la reconnexion/).events.click(); await flush();
  assert.deepEqual(clicks[3],{action:'reconnect',id:'films',enabled:true,confirm:true});
  stop(); assert.equal(updates.textContent+storage.textContent,'');
  const offline = initMaintenance({api:async()=>{throw new Error('absent')},notice});
  await flush(); assert.match(storage.textContent,/indisponible/i); offline();
  let done;
  const delayed = initMaintenance({api:route=>route==='information' ? {media_mounts:[]} : new Promise(r=>{done=r}),notice});
  delayed(); done({git,mounts,job,busy:false}); await flush();
  assert.equal(updates.textContent+storage.textContent,'');
''')

    def test_source_wizard_read_test_preferences_and_system_consent(self):
        self.run_js(r'''
const base = {id:'main',type:'smb',target:'/media/main',mounted:true,wizard:true,fstab:true,
              host_ro:false,switchable:false,system_mode:'demand',label:'Main'};
const extra = {id:'usb1',type:'usb',target:'/srv/nostalgiabox/sources/usb1',wizard:true,
               available:true,label:'usb1',fs:'exfat',uuid:'ABCD-1234'};
const info = {media_mounts:[{target:base.target,read_only:true,fs:'cifs'}]};
let job;
const stop = initMaintenance({notice, t:english, api:async(route,body)=>{
  if(route==='information') return info;
  if(body.action==='status') return {...empty,mounts:[base,extra],job};
  clicks.push(body);
  if(body.action==='source_adopt') Object.assign(base,{managed:true,mode:'demand'});
  if(body.action==='source_test') extra.tested=true;
  if(body.action==='source_add') Object.assign(extra,{managed:true,mode:body.mode,label:body.label});
  job={id:'j',action:body.action,state:'done',profile:body.id,result:{message:'Source mise à jour.'}};
  return {job};
}});
await flush();
const press = pattern=>button(storage,pattern).events.click();
assert.match(storage.textContent,/Host: read\/write/);
await press(/Let Studio manage this mount/);
assert.equal(clicks.length,0);
confirmed=true;
await press(/Let Studio manage this mount/);
assert.deepEqual(clicks.pop(),{action:'source_adopt',id:'main',confirm:true});
assert.ok(!button(storage,/^Unmount$/));
await press(/^USB$/);
assert.ok(!button(storage,/^Add this source$/));
const usb = storage.all().find(n=>n.tag==='section' && n.children[0]?.textContent==='usb1 · USB');
await button(usb,/^Test read access$/).events.click();
assert.deepEqual(clicks.pop(),{action:'source_test',id:'usb1',confirm:true});
const controls = storage.all();
const mode = controls.find(n=>n.tag==='select');
assert.deepEqual(mode.children.map(n=>n.value),['manual','demand','startup','insert']);
mode.value='demand';
controls.find(n=>n.tag==='input').value='Drive';
await press(/^Add this source$/);
assert.deepEqual(clicks.pop(),{action:'source_add',id:'usb1',label:'Drive',mode:'demand',confirm:true});
assert.ok(button(storage,/^Mount$/));
assert.ok(button(storage,/^Edit source$/));
assert.ok(button(storage,/^Remove source$/));
assert.ok(!updates.textContent.includes('Source updated.'));
assert.equal(storage.all().filter(n=>n.tag==='input' && n.type==='password').length,0);
stop();
''')

    def test_explicit_controls_for_approved_fstab_and_usb_without_preferences(self):
        self.run_js(r'''
const base = {id:'base',type:'smb',target:'/media/main',mounted:false,wizard:true,fstab:true,
              direct:true,switchable:true,system_mode:'demand',label:'Main'};
const extra = {id:'disc',type:'usb',target:'/srv/nostalgiabox/sources/disc',mounted:false,wizard:true,
               direct:true,available:true,label:'disc',fs:'exfat',uuid:'ABCD-1234'};
let info = {media_mounts:[{target:'/media/other',fs:'ext4',read_only:true}]};
let job;
const stop = initMaintenance({notice, api:async(route,body)=>{
  if(route==='information') return info;
  if(body.action==='status') return {...empty,mounts:[base,extra],job};
  clicks.push(body);
  const item=body.id===base.id?base:extra;
  item.mounted=body.action!=='source_unmount';
  if(body.action==='source_attach') Object.assign(item,{managed:true,mode:'manual'});
  if(item.mounted) info.media_mounts.push({target:item.target,fs:item.fs||'cifs',read_only:true});
  else info.media_mounts=info.media_mounts.filter(m=>m.target!==item.target);
  job={id:'a',action:body.action,state:'done',profile:item.id,result:{message:'Montage vérifié.'}};
  return {job};
}});
await flush();
const card = name=>storage.all().find(n=>n.tag==='section' && n.children[0]?.textContent===name);
const main=()=>card('Main · SMB'), usb=()=>card('disc · USB');
assert.match(storage.textContent,/other.*profil autorisé.*nbx-maint/);
assert.ok(button(main(),/^Monter$/));
assert.ok(button(usb(),/^Monter$/));
await button(main(),/^Monter$/).events.click();
assert.deepEqual(clicks,[]);
confirmed=true;
await button(main(),/^Monter$/).events.click();
assert.deepEqual(clicks.pop(),{action:'source_mount',id:'base',confirm:true});
assert.match(questions.pop(),/demande/);
assert.ok(button(main(),/Confier/));
await button(main(),/^Démonter$/).events.click();
assert.deepEqual(clicks.pop(),{action:'source_unmount',id:'base',confirm:true});
assert.match(questions.pop(),/demande/);
assert.ok(button(main(),/^Monter$/));
await button(usb(),/^Monter$/).events.click();
assert.match(questions.pop(),/lecture seule.*manuelle/);
assert.deepEqual(clicks.pop(),{action:'source_attach',id:'disc',confirm:true});
await button(usb(),/^Démonter$/).events.click();
assert.deepEqual(clicks.pop(),{action:'source_unmount',id:'disc',confirm:true});
await button(usb(),/^Monter$/).events.click();
assert.deepEqual(clicks.pop(),{action:'source_mount',id:'disc',confirm:true});
base.switchable=false;
extra.conflict=true;
await stop.refresh();
assert.match(main().textContent,/ro,nosuid,nodev,noexec/);
assert.ok(!button(main(),/^Monter$/));
assert.ok(!button(usb(),/^Démonter$/));
assert.match(usb().textContent,/étranger/);
stop();
''')

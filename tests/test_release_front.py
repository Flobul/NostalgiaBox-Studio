"""Exercise the same Studio UI and translations as the other maintenance flows."""
import json
from pathlib import Path
import re

from tests import test_maintenance_front as front


def test_release_confirmation_is_bound_to_the_approved_profile():
    front.FrontTests().run_js(r"""
const profile={id:'studio',path:'/opt/nostalgiabox',repo:'https://github.com/example/Studio.git',branch:'studio'};
let standby=false,job,releases=[];
const stop=initMaintenance({notice,t:english,api:async(route,body)=>{
  if(route==='information')return {installation:'git',standby};
  assert.equal(route,'maintenance');
  if(body.action==='status')return {...empty,git:[profile],releases,job};
  clicks.push(body);
  job={id:'j',action:body.action,state:'done',profile:'studio',token:'once',expires_in:90,
       result:{tag:'v1.5.0',current:'a'.repeat(40),target:'b'.repeat(40),sha256:'c'.repeat(64),
               count:1,asset:'studio.bundle',local_branch:'studio'}};
  return {job};
}});
await flush();
const check=()=>button(updates,/Check stable release/), install=()=>button(updates,/Install stable release/);
assert.ok(!check());
releases=['studio'];await stop.refresh();
assert.ok(check());
await check().events.click();
assert.deepEqual(clicks,[{action:'release_preview',id:'studio'}]);
assert.match(updates.textContent,/v1\.5\.0/);
assert.ok(updates.textContent.includes('c'.repeat(64)));
assert.ok(!install());
standby=true;await stop.refresh();
await install().events.click();
assert.equal(clicks.length,1);
assert.match(questions[0],/v1\.5\.0.*example\/Studio/s);
confirmed=true;
await install().events.click();
assert.deepEqual(clicks[1],{action:'apply',confirm:true,token:'once'});
stop();
""")


def test_maintenance_languages():
    web = Path(__file__).resolve().parents[1] / 'web'
    en = json.loads((web/'maintenance.en.json').read_text())
    assert 'Installer la release stable' in en
    for lang in ('de', 'es', 'it', 'nl', 'pt'):
        catalog = json.loads((web/f'maintenance.{lang}.json').read_text())
        assert catalog.keys() == en.keys()
        for source, translation in catalog.items():
            assert translation.strip()
            assert sorted(re.findall(r'\{\w+\}', source)) == sorted(re.findall(r'\{\w+\}', translation))

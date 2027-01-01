"""Exercise the module with native Studio widgets, without a server or external requests."""
import json
import os
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]/'web'


def test_tools_offline():
    script = ROOT/'nettools.js'
    assert script.is_file()
    playwright = pytest.importorskip('playwright.sync_api')
    with playwright.sync_playwright() as pw:
        exe = os.getenv('CHROME') or pw.chromium.executable_path
        if not Path(exe).exists():
            pytest.skip('Requires local Chromium')
        browser = pw.chromium.launch(executable_path=exe, args=['--disable-background-networking'])
        try:
            page = browser.new_page(offline=True)
            page.set_default_timeout(2500)
            page.route('**/*', lambda route: route.abort())
            page.set_content('<main></main>')
            source = (ROOT/'template.html').read_text()
            def section(start, end):
                return source[source.index(start):source.index(end, source.index(start))]
            widgets = section('const $=id=>', '__NBX_NAVIGATION__') + section('function input(', 'async function api(')
            facts = next(line for line in source.splitlines() if line.startswith('function facts('))
            page.add_script_tag(content=widgets + facts + '\n' + script.read_text() + """
            const locale='fr',t=(s,p={})=>s.replace(/\\{(\\w+)\\}/g,(_,k)=>p[k]);
            let locked=false,studioAccess=true,view='network',calls=[];
            const networkWarning=()=>'',openNetwork=()=>{},networkFailure=()=>'error';
            const pendingIPv4=()=>E('strong','','pending');
            const api=async (route,b)=>{
              calls.push([route,b.action,b.tool,b.name,b.ssid,!!b.password]);
              if(b.action==='diagnose')return {gateway:'10.0.0.1',ping:true,dns:true,internet:false};
              if(b.action==='certificate')return {pem:'test-leaf'};
              if(b.action==='scan')return {networks:[{ssid:'Cafe',psk:true,signal:-50}]};
              if(b.action==='wol')return {enabled:!!b.enabled};
              return {ipv4:{pending:{}}};
            };
            const data={editable:true, current:'10.1.1.2',interfaces:[
             {kind:'ethernet',up:true,name:'eth0',address:'10.1.1.2'}, {kind:'wifi',name:'wlan0'}],
             tools:{hostname:'<img>',tls:{sha256:'abc'},speedHost:'speed.test'},
             ipv4:{available:true,savedWifi:['Home'],profiles:[{name:'wlan0',revision:'a',wifiTrial:true,
                   editable:true,priorityMetric:'300'}]}};
            const draw=()=>{const main=document.querySelector('main');main.replaceChildren();appendNetworkTools(main,data)};
            draw();""")
            page.on('dialog', lambda dialog: dialog.accept())
            assert not page.locator('img').count() and '<img>' in page.inner_text('main')
            assert page.evaluate('calls') == []
            with page.expect_download() as downloaded:
                page.click('#netCertificate')
            assert downloaded.value.path().read_text() == 'test-leaf'
            page.click('#netDiagnose')
            assert '10.0.0.1' in page.inner_text('main')
            page.click('#wol-eth0')
            page.click('#wolChange-eth0')
            assert page.evaluate('calls.at(-1)[1]') == 'wol'
            page.click('#scan-wlan0')
            assert 'Cafe' in page.inner_text('main')
            page.fill('input[type=password]', 'fixture-only')
            page.click('#join-wlan0')
            assert page.evaluate('calls.at(-1)') == ['network', 'apply', 'wifi', 'wlan0', 'Cafe', True]
            assert not page.locator('input[type=password]').count()
            page.evaluate('draw()')
            page.click('#saved-wlan0')
            assert page.evaluate('calls.at(-1)') == ['network', 'apply', 'wifi', 'wlan0', 'Home', False]
            page.evaluate('draw()')
            page.click('#priority-wlan0')
            assert page.evaluate('calls.at(-1)[2]') == 'priority'
            page.evaluate("data.current='10.1.1.3';draw()")
            assert not page.locator('#priority-wlan0,#saved-wlan0').count()
        finally:
            browser.close()


def test_nettools_catalogs():
    source = (ROOT/'nettools.js').read_text()
    keys = set(re.findall(r"\bt\('([^']+)'", source))
    assert len(keys) >= 12
    for lang in ('de', 'en', 'es', 'it', 'nl', 'pt'):
        catalog = json.loads((ROOT/f'studio.{lang}.json').read_text())
        for key in keys:
            assert catalog.get(key), (lang, key)
            assert sorted(re.findall(r'{\w+}', key)) == sorted(re.findall(r'{\w+}', catalog[key]))

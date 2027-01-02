"""Exercise the local stack with synthetic media, no physical receiver or root."""
import os,sys,threading,subprocess,secrets,socketserver,tempfile,json,traceback
from pathlib import Path
from PIL import Image,ImageDraw
from playwright.sync_api import sync_playwright
import yaml
ROOT=Path.cwd()
sys.path.insert(0,str(ROOT))
import nbxweb
from nostalgiabox.config import load_config
from nostalgiabox.app import TVApp
from nostalgiabox.input.manager import InputManager
from nostalgiabox.input.keyboard import KeyboardBackend
from nostalgiabox.tv_art import render_page
from maintenance import storage,server,policy

shots=Path(os.environ['NBX_SHOTS']);shots.mkdir(exist_ok=True,parents=True)
class Receiver(KeyboardBackend):
    def _run(self):
        pass

class Maintenance(socketserver.BaseRequestHandler):
    def handle(self):
        server.exchange(self.request,self.server.controller)


def check_tmdb_search(page,ops,dialogs):
    calls=[]
    def provider(route):
        body=route.request.post_data_json
        calls.append(body);ops.append(body['op'])
        if body['op']=='search':
            rows=[{'id':7,'title':'Exemple local','date':'1999'}]
            if body['title']=='Essai local':rows=[]
            if body['title']=='Deux':rows.append({'id':8,'title':'Autre','date':'2000'})
            if body['title']=='Incomplet':rows[0]['id']=8
            route.fulfill(json={'results':rows})
        elif body['id']==8:route.fulfill(json={'fields':{}})
        else:route.fulfill(json={'fields':{'title':'Exemple local','genre':'Fiction'}})
    page.route('**/api/lookup',provider)
    before=len(dialogs)
    query=page.locator('#mediaQuery');year=page.locator('#mediaQueryYear')
    assert query.input_value()=='Essai local' and year.input_value()=='1999'
    assert page.locator('#mediaDialog').evaluate('d=>d.scrollWidth<=d.clientWidth+1')
    page.get_by_text('Rechercher sur TMDB',exact=True).click()
    page.wait_for_selector('#mediaQuery:focus')
    assert 'Aucun résultat' in page.inner_text('#mediaDialog')
    assert calls==[dict(op='search',kind='movie',title='Essai local',year='1999')]
    query.fill('   ');query.press('Enter');page.wait_for_selector('#mediaQuery:focus')
    query.fill(' Autre titre ');year.fill('20');year.press('Enter')
    page.wait_for_selector('#mediaQueryYear:focus');year.fill('')
    assert page.input_value('#media-title')=='Essai local' and page.input_value('#media-year')=='1999'
    page.fill('#media-genre','Ma correction')
    assert len(calls)==1
    year.press('Enter')
    page.wait_for_selector('#mediaDialog .stack[inert]',state='detached')
    assert calls[1:]==[dict(op='search',kind='movie',title='Autre titre',year=''),
                       dict(op='details',kind='movie',id=7,episode='')]
    assert page.input_value('#media-title')=='Exemple local'
    assert page.input_value('#media-genre')=='Ma correction'
    assert len(dialogs)==before
    query.fill('Incomplet');query.press('Enter')
    page.get_by_text('Détails TMDB indisponibles.',exact=False).wait_for()
    assert page.input_value('#media-title')=='Exemple local' and page.locator('#mediaQuery:focus').count()==1
    query.fill('Deux');query.press('Enter')
    other=page.get_by_text('Autre · 2000',exact=True);other.wait_for()
    assert ops[-1]=='search'
    page.select_option('#mediaKind','tv');assert not other.count()
    query.press('Enter');other.wait_for()
    page.fill('#media-episode','S02E04');assert not other.count()
    query.press('Enter');other.click()
    page.get_by_text('Détails TMDB indisponibles.',exact=False).wait_for()
    assert page.input_value('#media-title')=='Exemple local'
    assert calls[-1]==dict(op='details',kind='tv',id=8,episode='S02E04')
    page.get_by_text('Exemple local · 1999',exact=True).click()
    other.wait_for(state='detached')
    assert calls[-1]==dict(op='details',kind='tv',id=7,episode='S02E04')
    page.unroute('**/api/lookup',provider)


def check_catalogue_posters(page,ops):
    import base64,io
    def poster(color):
        buf=io.BytesIO();Image.new('RGB',(32,48),color).save(buf,'JPEG')
        return buf.getvalue()
    page.fill('#catalogueQuery','Les Planètes')
    first=page.locator('.catalogueRow .mediaEdit').first
    first.click()
    page.set_input_files('#mediaDialog input[type=file]',{'name':'red.jpg','mimeType':'image/jpeg','buffer':poster('red')})
    page.wait_for_selector('#mediaDialog .mediaPoster[src]')
    page.check('#mediaDialog input[type=checkbox]')
    page.click('#mediaSave');page.wait_for_selector('#mediaDialog',state='detached')
    thumbs=page.locator('#catalogue .mediaThumb')
    # The observer may queue the four reads in any order. Finish the initial batch
    # before tracking requests for the editor and its post-save refresh.
    for i in range(4):thumbs.nth(i).wait_for(state='visible')
    assert thumbs.count()==4
    # Replace the provider only. Real HTTPS, save, JPEG processing and thumbnail reads.
    def lookup(route):
        op=route.request.post_data_json['op'];ops.append(op)
        route.fulfill(json={'results':[{'id':8,'title':'Orbite','date':'2000'}]} if op=='search' else
                           {'fields':{'title':'Orbite'},'image':base64.b64encode(poster('blue')).decode()})
    page.route('**/api/lookup',lookup)
    gets=[]
    def track(req):
        if req.url.endswith('/api/media') and req.post_data_json['op']=='get':gets.append(req.post_data_json['id'])
    page.on('request',track)
    for change in (True,False):
        first.click();page.wait_for_selector('#mediaKind')
        if change:
            page.get_by_text('Rechercher sur TMDB',exact=True).click()
            page.wait_for_selector('#mediaDialog .stack[inert]',state='detached')
            assert page.get_attribute('#mediaDialog .mediaPoster','src')=='data:image/jpeg;base64,'+base64.b64encode(poster('blue')).decode()
            assert not page.is_checked('#mediaDialog input[type=checkbox]')
            assert ops[-2:]==['search','details']
            page.check('#mediaDialog input[type=checkbox]')
        else:page.fill('#media-year','2001')
        assert page.input_value('#media-title')=='Orbite'
        before=page.evaluate_handle("""async()=>{
            const images=[...document.querySelectorAll('#catalogue .mediaThumb')];
            await Promise.all(images.map(i=>i.decode()));
            return images.map(img=>{const old={img,src:img.src,loads:0};img.onload=()=>old.loads++;return old});
        }""")
        assert len(gets)==1, ('editor reads',gets)
        edited=gets.pop()
        with page.expect_request(lambda r:r.url.endswith('/api/media') and r.post_data_json['op']=='save') as saved:
            page.click('#mediaSave')
        assert saved.value.post_data_json['id']==edited
        page.wait_for_selector('#mediaDialog',state='detached')
        thumbs.first.wait_for(state='visible');thumbs.nth(3).wait_for(state='visible')
        assert 'Orbite' in first.get_attribute('aria-label')
        if not change:assert '2001' in page.locator('.catalogueRow').first.inner_text()
        kept=page.evaluate("""async old=>{
            const images=[...document.querySelectorAll('#catalogue .mediaThumb')];
            await Promise.all(images.map(i=>i.decode()));
            return old.map(({img,src,loads},i)=>img===images[i] && img.src===src && !loads);
        }""",before)
        print('catalogue: changed',change,'retained',kept,'poster reads',len(gets),flush=True)
        assert kept==[not change,True,True,True]
        if change:assert thumbs.first.get_attribute('src')!=thumbs.last.get_attribute('src')
        assert gets==([edited] if change else []), (edited, gets)
        gets.clear()
        before.dispose()
    page.remove_listener('request',track);page.unroute('**/api/lookup',lookup)


def localized(lang, source):
    if lang == 'fr':
        return source
    catalog = ROOT / 'web' / f'studio.{lang}.json'
    return json.loads(catalog.read_text(encoding='utf-8'))[source]


def check_api_examples(page,lang,url,cert,admin,automation):
    import http.client,ssl
    from urllib.parse import urlsplit
    panel=page.locator('#integrations')
    for toggle in panel.locator('summary').all():toggle.click()
    text=panel.inner_text()
    assert localized(lang,'API locale') in text
    assert 'Jeedom' in text and 'Home Assistant' in text and url in text
    assert admin not in text and automation not in text
    assert panel.evaluate('p=>p.scrollWidth<=p.clientWidth+1')
    import zipfile
    assert '/etc/nbxweb/jeedom.token' in text and 'NBX_ALLOW' in text
    with page.expect_download() as downloaded:
        panel.locator('#jeedomKit').click()
    assert downloaded.value.suggested_filename=='NostalgiaBox-Jeedom.zip'
    with zipfile.ZipFile(downloaded.value.path()) as kit:
        assert sorted(kit.namelist())==['NostalgiaBox.crt','NostalgiaBox.php']
        assert kit.read('NostalgiaBox.php')==(ROOT/'integrations/jeedom/NostalgiaBox.php').read_bytes()
        assert kit.read('NostalgiaBox.crt')==cert.read_bytes()
    php=panel.locator('.apiPHP').text_content()
    assert f"'127.0.0.1', {urlsplit(url).port}" in php and '$tv->state()' in php
    assert "$tv->command('volume', 25)" in php
    raw=panel.locator('.apiYAML').text_content()
    assert 'Authorization: !secret nbx_authorization' in raw
    command=yaml.safe_load(raw.replace('!secret nbx_authorization','placeholder'))['rest_command']['nbx_volume']
    assert command['url']==url+'/api/command' and command['verify_ssl'] is True
    assert command['content_type']=='application/json' and command['method']=='post'
    assert json.loads(command['payload'])=={'action':'volume','value':25}
    # Replay the displayed requests against the real local gateway with its test certificate.
    client=http.client.HTTPSConnection('127.0.0.1',urlsplit(url).port,context=ssl.create_default_context(cafile=str(cert)),timeout=6)
    headers={'Authorization':'Bearer '+automation}
    try:
        client.request('GET','/api/state',headers=headers)
        response=client.getresponse();state=json.load(response)
        assert response.status==200 and state['studio_access'] is False and not state['standby']
        client.request('POST','/api/command',command['payload'],{**headers,'Content-Type':command['content_type']})
        response=client.getresponse();state=json.load(response)
        assert response.status==200 and state['volume']==25 and not state['muted']
        client.request('GET','/api/studio',headers=headers)
        assert client.getresponse().status==403
    finally:client.close()


def run(tmp):
    (tmp/'credentials').mkdir(mode=0o700)
    os.environ['STATE_DIRECTORY']=str(tmp/'credentials')
    media=tmp/'media'
    sock=tmp/'r';maint=tmp/'m'
    os.environ.update(NBX_STATE=str(tmp/'state'),NBX_MEDIA_ROOT=str(media),NBX_SOCKET=str(sock),NBX_MAINT_SOCKET=str(maint),NBX_DISPLAY='headless')
    for key in ('CREDENTIALS_DIRECTORY','NBX_GROUP','NBX_CONFIG_BACKUP','SINRICPRO_APP_KEY','SINRICPRO_DEVICE_ID','SINRICPRO_APP_SECRET'):
        os.environ.pop(key,None)
    config=yaml.safe_load((ROOT/'deploy/config.yaml').read_text());config.update(media_root=str(media),channels=[])
    colors=['#247475','#d67159','#676cb2','#a35738','#24669a','#688857','#9f5d6e']
    for i,series in enumerate(['Horizons','Les Planètes','Récits de voyage','Petit train','Les grandes marées','La Forêt','_breaks']):
        show=media/series;folder=show/('Saison 1' if i in (0,1,2) else 'Collection');folder.mkdir(parents=True)
        im=Image.new('RGB',(800,450),colors[i]);p=ImageDraw.Draw(im)
        sun=580-55*i;p.ellipse((sun,62,sun+152,214),fill='#ffe4a0');
        for n,tone in enumerate(('#eeb176','#214b52','#172e42')):
            y=185+n*75;shift=i*49+n*74
            p.polygon([(-200,480)]+[(s*74,y+(s*103+shift)%104) for s in range(-1,13)]+[(1000,480)],fill=tone)
        im.save(folder/'tile.png');im.save(show/'tile.png')
        movie=folder/'01 - Le grand départ.mp4'
        subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-loop','1','-framerate','1','-i',str(folder/'tile.png'),'-t','80','-r','1','-an','-vcodec','mpeg4','-pix_fmt','yuv420p',str(movie)],check=True)
        if series!='_breaks':
            for name in ['02 - Tous à bord','03 - Le passage','04 - Premières lumières']:
                os.link(movie,folder/(name+'.mp4'))
            config['channels'].append({'name':series,'number':i+2,'path':str(show),'order':'in_order'})
    # Present in the media library but deliberately not mapped to any station.
    archive=media/'Archives'/'Voyages'
    archive.mkdir(parents=True)
    os.link(media/'Horizons'/'Saison 1'/'01 - Le grand départ.mp4',archive/'Carnet de route.mp4')
    (tmp/'config.yaml').write_text(yaml.safe_dump(config))
    from nostalgiabox.input.keymap import parse_key_overrides
    receiver=Receiver(name_filter='flirc',overrides=parse_key_overrides({'F4':'info','M':'none'}))
    app=TVApp.from_config(load_config(tmp/'config.yaml'),input_manager=InputManager([receiver]))
    app.start();errors=[];halt=threading.Event()
    receiver.power_device = object()  # layout fixture, never a real receiver
    app.player.power_display_ready = lambda: True  # simulated availability for the IR panel only
    app.local.ir_power.request = lambda: False  # no host action during browser tests
    def tick():
        while not halt.wait(.03):
            try:app.step()
            except Exception:errors.append(traceback.format_exc());return
    th=threading.Thread(target=tick,daemon=True);th.start()
    cfg=policy.validate(json.loads((ROOT/'maintenance/policy.example.json').read_text()))
    storage.read_mounts=lambda:[]
    storage.usb_device=lambda _:None
    from unittest.mock import patch
    with patch.object(storage, "trusted_file", side_effect=FileNotFoundError):
        profile=storage.Storage(cfg,(2001,2001),tmp/'none')
    agent=socketserver.UnixStreamServer(str(maint),Maintenance);agent.controller=server.Controller(cfg,(2001,2001),profile)
    threading.Thread(target=agent.serve_forever,daemon=True).start()
    key=tmp/'k';cert=tmp/'c';a=secrets.token_hex(32);j=secrets.token_hex(32)
    subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1','-subj','/CN=localhost','-addext','subjectAltName=IP:127.0.0.1','-keyout',str(key),'-out',str(cert)],capture_output=True,check=True)
    srv=nbxweb.create(('127.0.0.1',0),cert,key,a,j,nbxweb.panel(),nbxweb.bridge,['127.0.0.1/32'])
    threading.Thread(target=srv.serve_forever,daemon=True).start();url='https://127.0.0.1:'+str(srv.server_address[1])
    try:
        with sync_playwright() as pw:
            b=pw.chromium.launch(headless=True,args=["--disable-backgrounding-occluded-windows","--disable-renderer-backgrounding"],**({'executable_path':os.environ['CHROME']} if os.environ.get('CHROME') else {}))
            page=b.new_page(ignore_https_errors=True,locale='fr-FR',viewport={'width':1220,'height':930})
            page.set_default_timeout(9500);page.on('pageerror',lambda e: errors.append(str(e)))
            dialogs=[]
            def answer(dialog):
                dialogs.append(dialog.message);dialog.accept()
            page.on('dialog',answer)
            page.on('console',lambda msg:errors.append(msg.text) if msg.type=='error' else None)
            seen=[]; page.on('response', lambda r: seen.append([r.url.split('/')[-1],r.status]))
            page.on('request',lambda r: errors.append('external request') if not r.url.startswith((url,'data:')) else None)
            for tag,expected in [('de-AT','de'),('es-MX','es'),('it-CH','it'),('nl-BE','nl'),('pt-BR','pt'),('ja-JP','fr')]:
                visitor=b.new_page(ignore_https_errors=True,locale=tag,viewport={'width':320,'height':800})
                visitor.on('pageerror',lambda e: errors.append(str(e)))
                visitor.goto(url)
                assert visitor.input_value('#uiLocale')==expected
                assert visitor.inner_text('#showCode')==localized(expected,'Afficher le code sur la TV')
                assert visitor.evaluate('document.documentElement.scrollWidth===innerWidth'),tag
                visitor.close()
            page.goto(url);assert not page.locator('img.frame').count()
            page.select_option('#uiLocale','en')
            assert page.locator('html').get_attribute('lang')=='en' and 'Access key' in page.inner_text('body')
            page.reload();assert page.input_value('#uiLocale')=='en'
            page.select_option('#uiLocale','fr')
            def login():
                page.fill('#key',a);page.click('#connect');page.wait_for_selector('#console')
            assert page.locator('#brand .stripes').is_visible()
            assert page.inner_text('#showCode') == 'Afficher le code sur la TV'
            page.locator('#pairForm summary').click()
            assert 'maintenez Muet 3 secondes' in page.inner_text('#pairForm')
            page.locator('#pairForm summary').click()
            assert page.locator('#pairForm').evaluate('e=>getComputedStyle(e).paddingLeft===getComputedStyle(document.getElementById("login")).paddingLeft')
            page.fill('#key',j);page.click('#connect');page.wait_for_selector('#remote')
            assert page.is_hidden('#quick') and page.is_hidden('#jump') and page.is_hidden('#remotePlus')
            assert not any(route in ('studio','features') for route,_ in seen)
            page.click('#logout');page.wait_for_selector('#entry')
            login()
            page.wait_for_selector('#remote')
            assert not page.locator('#menusTab,#directory,[data-shortcut]').count()
            assert page.locator('#quick [data-group]').all_text_contents()==['Direct','Programmes','Médiathèque','Lecteur','Système']
            assert page.locator('#quick [aria-current]').get_attribute('data-group')=='live'
            assert page.locator('#masthead').evaluate('e=>getComputedStyle(e).backgroundColor')=='rgb(24, 38, 39)'
            assert not any(route in ('studio','features') for route,_ in seen)
            page.fill('#jump','Touches IR');assert 'Télécommande' in page.inner_text('#matches')
            page.fill('#jump','luminosite');page.click('#matches button')
            page.locator('#brightness:focus').wait_for()
            assert page.locator('#quick [aria-current]').get_attribute('data-group')=='player'
            page.fill('#jump','zzxyz');page.locator('#matches').get_by_text('Aucun résultat.').wait_for()
            page.press('#jump','Escape');assert page.is_hidden('#matches') and not page.input_value('#jump')
            page.click('[data-group="live"]');page.select_option('#uiLocale','en')
            assert page.locator('#quick [aria-current]').inner_text()=='Live'
            page.click('[data-group="system"]');assert 'playback key' in page.inner_text('#access')
            assert 'jeedom' not in page.inner_text('body').casefold()
            page.select_option('#uiLocale','fr');page.click('[data-group="live"]')
            def wait(ms=150):page.wait_for_timeout(ms)
            def snapshot(name):
                wait();page.evaluate('scrollTo(0,0)');wait()
                viewport = page.viewport_size
                if page.locator('.saveBar,.stSave').first.is_visible() or name=='policies':
                    # Use a tall viewport for full-page screenshots, without changing app CSS.
                    height = page.evaluate('document.documentElement.scrollHeight')
                    page.set_viewport_size({**viewport, 'height': height + 12})
                    wait()
                    # No form field may be covered by the sticky footer in the manual.
                    assert page.evaluate('''() => {
                        const top=document.querySelector('.saveBar').getBoundingClientRect().top;
                        return [...document.querySelectorAll('#editor button,#editor input,#editor select')]
                          .every(e=>e.closest('.saveBar')||e.getBoundingClientRect().bottom<=top+1);
                    }'''), 'Pied de page sur les contrôles : '+name
                page.screenshot(path=str(shots/(name+'.png')),full_page=True,animations='disabled')
                if page.viewport_size != viewport:
                    page.set_viewport_size(viewport)
            destinations=page.locator('nav [data-view]').evaluate_all('(tabs)=>tabs.map(t=>t.dataset.view)')
            assert len(set(destinations))==len(destinations)==21 and 'network' in destinations
            def tab(name):
                el=page.locator('#'+name+'Tab');group=el.get_attribute('data-family')
                if page.locator('#quick [aria-current]').get_attribute('data-group')!=group:
                    if page.is_visible('#categorySelect'):page.select_option('#categorySelect',group)
                    else:page.click('[data-group="'+group+'"]')
                if name!='remote':el.click()
                assert page.input_value('#categorySelect')==group
                assert page.is_visible('#jump') and page.locator('.jump').count()==1
                page.wait_for_selector('#'+name);wait(140)
                assert not errors,errors[:2]
                assert page.locator('[aria-current=page]').get_attribute('data-view')==name
                assert page.evaluate('ids=>ids.filter(id=>!document.getElementById(id).hidden)',destinations)==[name]
            try:
                # Hold the real scan until the channel field is being edited, before blur.
                from nostalgiabox.studio import catalogue
                resume_scan=threading.Event()
                def scan_after_typing(root):
                    if not resume_scan.wait(12):raise RuntimeError('Channel edit timed out')
                    return catalogue(root)
                tab('analysis');page.wait_for_selector('#rescan')
                with patch('nostalgiabox.studio.catalogue',side_effect=scan_after_typing):
                    try:
                        with page.expect_response('**/api/rescan') as response:page.click('#rescan')
                        assert response.value.status==200
                        tab('programmes');number=page.locator('#chNumber')
                        assert number.input_value()=='2'
                        number.fill('42')
                    finally:
                        resume_scan.set()
                    page.locator('#editStatus').filter(has_text='Catalogue').wait_for()
                assert number.input_value()=='42' and number.evaluate('n=>n===document.activeElement'), 'Scan erased channel number in progress'
                assert 'Chaînes' in page.inner_text('#pendingSummary') and page.is_enabled('#save')
                number.press('Tab');assert '42 · Horizons' in page.inner_text('#chSelect')
                number.fill('2');number.press('Tab');assert page.is_disabled('#save')
                number.fill('3');number.press('Tab')
                assert number.input_value()=='2' and 'indisponible' in page.inner_text('#editError')
                assert page.is_disabled('#save') and not page.is_visible('#pendingSummary')
                tab('display');page.wait_for_selector('#saveFeatures')
                canvas = page.locator('#featuresContent .bezel canvas')
                assert canvas.count() == 1, 'Mire absente des options TV'
                assert canvas.is_visible() and canvas.evaluate('c=>c.width===512 && c.height===288 && !!c.getAttribute("aria-label")')
                def picture():
                    return canvas.evaluate('c=>c.toDataURL()')
                def ready_picture():
                    page.wait_for_selector('#featurePicture:not([aria-busy])')
                    page.evaluate('() => new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve(true))))')
                    return picture()
                original = ready_picture()
                assert canvas.bounding_box()['y'] < page.locator('#ui_font').bounding_box()['y']
                original_font=page.input_value('#ui_font')
                faces=set()
                from nostalgiabox.tv_fonts import RETRO
                fonts=tuple(app.local.studio.fonts)
                assert {'VT323',*RETRO} <= set(fonts)
                assert set(fonts)==set(page.locator('#ui_font option').evaluate_all('opts=>opts.map(o=>o.value)'))
                for font in fonts:
                    page.select_option('#ui_font',font);faces.add(ready_picture())
                assert len(faces)==len(fonts)
                page.select_option('#ui_font',original_font)
                for key in ['ui_color','ui_dim_color']:
                    field=page.locator('#'+key);before=field.input_value()
                    for color in ('#df4256',before):
                        field.evaluate("(e,v)=>{e.value=v;e.dispatchEvent(new Event('input'))}",color)
                        assert (picture()==original)==(color==before)
                page.click('#ui_glow');assert picture()!=original
                page.click('#ui_glow');assert picture()==original
                for button in ['showBanner','showVolume','showZap']:
                    page.click('#'+button);assert picture()!=original,button
                page.click('#showStill');assert picture()==original
                for field,button in [('channel_bug_seconds','showBanner'),('osd_duration','showVolume')]:
                    value=page.input_value('#'+field)
                    page.fill('#'+field,'0.5');page.click('#'+button)
                    lit=picture();wait(680);assert picture()!=lit
                    page.fill('#'+field,'0');page.click('#'+button)
                    lit=picture();wait(680);assert picture()==lit
                    page.fill('#'+field,value)
                page.click('#showStill');assert picture()==original
                assert len(original) > 4000
                page.check('#feature_now_next')
                assert picture() != original and app.local.features['now_next'] is False
                page.uncheck('#feature_now_next')
                assert picture() == original
                # Every pair of settings has its own TV-rendered example, even while disabled.
                variants = set()
                for kind, first, second in [('art_guide', 'guide_size', 'guide_summary'),
                                             ('mosaic', 'mosaic_size', 'mosaic_labels'),
                                             ('teletext', 'teletext_palette', 'teletext_large')]:
                    page.select_option('#featureExample', kind)
                    ready_picture()
                    for left_index in range(2):
                        page.select_option('#page_'+first, index=left_index)
                        for right_index in range(2):
                            page.select_option('#page_'+second, index=right_index)
                            frame = ready_picture()
                            assert page.input_value('#featureExample') == kind
                            assert frame != original and frame not in variants, (kind, left_index, right_index)
                            variants.add(frame)
                    assert not page.is_checked('#feature_'+kind)
                for option, value in dict(guide_size='4', guide_summary='0', mosaic_size='6',
                                       mosaic_labels='program', teletext_palette='amber', teletext_large='1').items():
                    page.select_option('#page_'+option, value)
                assert not any(app.local.features.values()) and app.local.pages['guide_size']==6
                examples = set()
                for dest in ['programmes','analysis','image','sleep','integrations','display']:
                    tab(dest);page.wait_for_selector('#featureFields')
                    for box in page.locator('#featuresContent input[id^=feature_]').all():
                        box.check();examples.add(ready_picture())
                        if box.get_attribute('id')=='feature_google_home':box.uncheck()
                assert len(examples)==12 and original not in examples
                assert not any(app.local.features.values()) and not page.locator('img.frame:visible').count()
                tab('soundtrack');page.fill('#initial_volume','36')
                tab('playback');page.fill('#cache_secs','18')
                tab('backups');assert page.is_disabled('#restore')
                tab('display');assert page.is_checked('#feature_now_next')
                assert 'Son et sous-titres' in page.inner_text('#pendingSummary') and 'Affichage TV' in page.inner_text('#pendingSummary')
                page.click('#saveFeatures');page.wait_for_selector('text=Options enregistrées.')
                assert 'Affichage TV' in dialogs[-1] and 'Chaînes' in dialogs[-1]
                assert app.local.features['mosaic'] and app.local.features['teletext']
                assert app.local.pages==dict(guide_size=4,guide_summary=False,mosaic_size=6,
                                             mosaic_labels='program',teletext_palette='amber',teletext_large=True)
                assert {k for k, enabled in app.local.features.items() if not enabled} == {'google_home'}
                assert page.is_enabled('#save') and 'Options TV' not in page.inner_text('#pendingSummary')
                page.select_option('#featureExample','art_guide');ready_picture();snapshot('guide-preview')
                page.click('#showStill');snapshot('options');page.select_option('#featureExample','');assert picture()==original
                tab('soundtrack');assert page.input_value('#initial_volume')=='36'
                page.click('#reload');assert 'Son et sous-titres' in dialogs[-1] and 'Lecture' in dialogs[-1]
                page.wait_for_selector('#pendingSummary',state='hidden');assert page.is_disabled('#save')
                tab('remote');page.click('#captureFrame');page.wait_for_selector('img.frame:visible');wait(180)
                assert page.eval_on_selector('img.frame','i=>i.naturalWidth')>0;snapshot('zapper')
                for kind in ('art_guide', 'mosaic', 'teletext', None):
                    with page.expect_response('**/api/tv') as response:
                        page.click('#tv_guide')
                    assert response.value.status==200
                    shown = app.local.tv.page
                    assert getattr(shown, 'kind', None)==kind
                    if shown:
                        render_page(shown,media).save(shots/('tv-'+kind+'.png'))
                    if kind=='art_guide':assert shown.capacity==4 and not shown.selected.summary
                    if kind=='mosaic':assert shown.capacity==6 and shown.labels=='program'
                    if kind=='teletext':assert shown.palette=='amber' and shown.large
                for action,name in [('guide','mosaique'),('live_guide','direct'),('browse','episodes')]:
                    with page.expect_response('**/api/tv') as response:
                        page.click('#tv_'+action)
                    assert response.value.status==200 and app.local.tv.page,name
                    render_page(app.local.tv.page,media).save(shots/(name+'.png'))
                    for btn in ('nav_down','back'):
                        with page.expect_response('**/api/tv') as resp:
                            page.click('#tv_'+btn)
                        assert resp.value.status==200
                tab('infra');page.wait_for_selector('#irLearn')
                assert page.locator('#irAction option[value=enter]').text_content()=='OK / Valider'
                page.click('#irReceiverHelp summary')
                assert 'KEY_ENTER' in page.inner_text('#irReceiverHelp')
                assert page.input_value('#irPairHold')=='mute'
                for gesture in ('info','none','mute'):
                    page.select_option('#irPairHold',gesture)
                    with page.expect_response('**/api/ir') as saved:
                        page.click('#irPairSave')
                    assert saved.value.status==200 and app.local.remote.pairing_hold==gesture
                    page.wait_for_function("v=>document.querySelector('#irPairSave')?.disabled && document.querySelector('#irPairHold')?.value===v",arg=gesture)
                def ir_row(key):
                    return page.locator('.irLine').filter(has=page.get_by_text(key,exact=True))
                assert ir_row('KEY_POWER').count()==1, 'Affectations de base absentes'
                assert 'Veille / réveil' in ir_row('KEY_POWER').inner_text() and 'Par défaut' in ir_row('KEY_POWER').inner_text()
                assert 'YAML' in ir_row('KEY_F4').inner_text() and 'Informations' in ir_row('KEY_F4').inner_text()
                assert not ir_row('KEY_F4').get_by_text('Rétablir').count()
                assert 'Désactivée' in ir_row('KEY_M').inner_text()
                assert 'Quitter le lecteur' in ir_row('KEY_ESC').inner_text() and not page.locator('#irAction option[value=quit]').count()
                assert 'KEY_POWER' in page.inner_text('#irPower')
                assert '3 s' in page.inner_text('#irPower') and '10 s' in page.inner_text('#irPower')
                page.select_option('#irFilter','info');assert ir_row('KEY_F4').is_visible() and not ir_row('KEY_POWER').is_visible()
                page.select_option('#irFilter','');assert ir_row('KEY_POWER').is_visible()
                page.fill('#irSearch','KEY_F4');assert page.locator('.irLine:visible').count()==1
                ir_row('KEY_F4').get_by_text('Modifier').click();assert page.input_value('#irAction')=='info'
                page.fill('#irSearch','')
                with page.expect_response('**/api/ir'):
                    page.click('#irLearn')
                assert app.local.remote.capture(receiver,'KEY_F4',1)
                page.wait_for_selector('text=Touche reçue.');assert page.input_value('#irKey')=='KEY_F4'
                assert page.input_value('#irAction')=='info'
                page.select_option('#irAction','guide');page.click('#irSave')
                ir_row('KEY_F4').get_by_text('Rétablir').wait_for()
                assert 'Studio' in ir_row('KEY_F4').inner_text() and 'Guide' in ir_row('KEY_F4').inner_text()
                assert ir_row('KEY_F4').count()==1
                snapshot('telecommande')
                ir_row('KEY_F4').get_by_text('Rétablir').click()
                ir_row('KEY_F4').get_by_text('Rétablir').wait_for(state='detached')
                assert 'YAML' in ir_row('KEY_F4').inner_text() and 'Informations' in ir_row('KEY_F4').inner_text()
                tab('programmes');page.wait_for_selector('#folderTree')
                assert page.locator('#fallbackFolder option').count()>1
                def folder(name):page.locator('#folderTree button',has_text=name).first.click()
                folder('Archives');folder('Voyages');assert 'Carnet de route' in page.inner_text('#folderTree')
                folder('Remonter');folder('Ajouter');assert page.locator('.currentDirs button').count()==2
                folder('Archives');folder('Voyages');snapshot('programmes')
                page.click('#mixCreate');page.wait_for_selector('text=chaînes mixtes ajoutées');assert page.locator('#editStatus').inner_text().find('mixtes')!=-1
                page.click('#save');page.wait_for_selector('#chSelect option:nth-child(8)',state='attached');wait(800);assert len(app.local.studio.programs)==8
                assert app.local.studio.programs[1]['additional']==['Archives/Voyages']
                tab('schedule');page.click('#newTime')
                page.locator('.slot button',has_text='Week-end').first.click()
                page.locator('.slot input[type=time]').fill('10:30')
                page.select_option('.pickEpisode',index=1)
                page.check('.planLimit');page.fill('.planEnd','11:00')
                page.fill('.planLabel','Week-end & découverte')
                page.check('.planLock')
                page.click('#save');page.wait_for_selector('text=Modifications enregistrées.')
                slot=app.local.schedule[0]
                assert slot['time']=='10:30' and slot['days']==[6,7] and slot['episode']
                assert slot['end']=='11:00' and slot['locked'] and slot['label']=='Week-end & découverte'
                assert page.is_disabled('.planLabel');snapshot('horaires')
                for name in ['image','playback','information','storage','updates']:
                    tab(name)
                    if name=='image':
                        assert page.locator('[data-look]').count()==8
                        looks=set()
                        for look in ('mono','cinema','vivid','portable'):
                            page.click('[data-look='+look+']');looks.add(page.locator('#picture').evaluate('e=>e.toDataURL()'))
                        assert len(looks)==4
                        page.click('#reload');page.wait_for_selector('[data-look=mono]')
                    if name=='information':
                        page.wait_for_selector('#exportHealth')
                        assert page.locator('#healthBars progress').count()==3
                        with page.expect_download() as report:
                            page.click('#exportHealth')
                        assert set(json.loads(report.value.path().read_bytes())) <= {'version','cpu','temperature','memory','disk','uptime','hardware','standby','dropped','interfaces'}
                    if name=='storage':
                        page.wait_for_selector('#explorer .flat')
                        page.locator('#explorer .flat').first.click()
                        page.locator('#explorer').get_by_text('↑ Remonter').wait_for()
                        page.locator('#storageContent').get_by_text('Montages détectés par le lecteur').wait_for()
                        assert 'Profils gérés' in page.inner_text('#storageContent')
                        requests_before = sum(route=='information' for route,_ in seen)
                    if name=='updates':
                        for _ in range(60):
                            if sum(route=='information' for route,_ in seen)>requests_before:break
                            wait(50)
                        assert sum(route=='information' for route,_ in seen) > requests_before, 'Diagnostic non actualisé à la réouverture'
                        assert 'Lecteur · ' in page.inner_text('#updatesContent')
                        assert 'Système d’exploitation' in page.inner_text('#updatesContent')
                        assert page.input_value('#publicSource')=='Flobul/NostalgiaBox-Studio'
                        page.select_option('#publicSource','landonbtw/NostalgiaBox')
                        assert 'vous perdrez l’interface web Studio' in page.inner_text('#updatesContent')
                        page.select_option('#publicSource','Flobul/NostalgiaBox-Studio')
                        if nbxweb.system_info()['manager']=='APT':
                            assert 'APT' in page.inner_text('#updatesContent')
                        else:
                            assert 'indisponible pour ce système' in page.inner_text('#updatesContent')
                        assert page.locator('#updates #captureFrame').is_visible(), 'Capture absente des mises à jour'
                        with page.expect_response('**/api/capture') as resp:
                            page.click('#updates #captureFrame')
                        assert resp.value.status==200
                        page.wait_for_selector('#updates img.frame:visible')
                        assert page.eval_on_selector('#updates img.frame','i=>i.naturalWidth')>0
                        assert page.locator('#updates a.captureLink').get_attribute('href').startswith('data:image/jpeg;base64,')
                        with page.expect_download() as downloaded:page.click('#updates a.captureLink')
                        assert downloaded.value.suggested_filename=='nostalgiabox.jpg'
                        with Image.open(downloaded.value.path()) as downloaded_image:
                            downloaded_image.load()
                            assert downloaded_image.format=='JPEG' and 0<downloaded_image.width<=1280 and 0<downloaded_image.height<=720
                    snapshot(name)
                tab('remote')
                assert page.locator('#remote #captureFrame').is_visible() and page.locator('img.frame').count()==1
                page.fill('#jump','depart planetes')
                page.wait_for_selector('#matches .searchMedia')
                page.press('#jump','Escape')
                tab('epg');page.wait_for_selector('.epgSlot')
                assert page.locator('.epgSlot').evaluate_all('xs=>xs.every(x=>x.offsetWidth>=32)')
                page.click('.epgSlot')
                page.wait_for_selector('#epgDetail h3');snapshot('epg')
                from xml.etree import ElementTree as ET
                page.select_option('#epgDay','7');page.wait_for_selector('#epg[data-offset="168"]')
                page.select_option('#epgChannel',str(slot['channel']))
                with page.expect_download() as download:
                    page.click('#epgExport')
                # Only parse XML generated by this local panel from synthetic movies.
                guide=ET.parse(download.value.path()).getroot()
                assert guide.tag=='tv' and 'Week-end & découverte' in [t.text for t in guide.findall('programme/title')]
                tab('policies');page.wait_for_selector('#st-controls')
                for name in ('controls','budget','history','breaks','badge'):
                    assert not page.is_checked('#st-'+name)
                for name in ('controls','budget','history','breaks','badge'):
                    page.check('#st-'+name)
                assert page.is_visible('#stBadge .sampleMark:not([hidden])')
                page.select_option('#st-corner','bl');assert page.get_attribute('#stBadge','data-corner')=='bl'
                for mode in ('legacy','sequential','renew','balanced','blocks','chronological','antirepeat'):
                    page.select_option('#st-mode',mode);page.wait_for_selector('#stSample .sampleItem')
                    assert page.is_visible('#st-block')==(mode=='blocks')
                    assert page.is_visible('#st-avoid')==(mode=='antirepeat')
                page.select_option('#st-mode','renew');page.fill('#st-delay','150')
                assert '+150 ms' in page.inner_text('#stWatch')
                page.click('#stSave');page.wait_for_selector('#stSaved');snapshot('policies')
                tab('remote')
                # A short demo movie can end during the export. Start a fresh
                # programme and wait for actual playback, not just the channel label.
                target=3 if app.lineup.current.number!=3 else 4
                page.click(f'#channels button[data-number="{target}"]')
                for _ in range(100):
                    if (app.lineup.current.number==target and app._switch_deadline is None
                            and not app.local.tv.in_break and app._playing_path in app.lineup.current.episodes
                            and any(n==target for n,_ in app.local.station.airings)):
                        break
                    wait(100)
                else:
                    raise AssertionError(('Playback did not start',app.lineup.current.number,app.local.tv.in_break,app.standby))
                page.click('#ctl-pause');page.wait_for_selector('#ctl-pause[aria-pressed=true]')
                page.click('#ctl-pause');page.wait_for_selector('#ctl-pause[aria-pressed=false]')
                tab('watch');page.locator('.stReplay').first.click();page.wait_for_selector('#stLive')
                assert app.local.onair.replaying
                page.click('#stLive');page.wait_for_selector('#stLive',state='hidden')
                assert not app.local.onair.replaying
                tab('policies');page.wait_for_selector('#st-controls')
                assert page.input_value('#st-delay')=='150' and page.input_value('#st-mode')=='renew'
                for name in ('controls','budget','history','breaks','badge'):
                    assert page.is_checked('#st-'+name)
                    page.uncheck('#st-'+name)
                page.select_option('#st-mode','legacy');page.click('#stSave');page.wait_for_selector('#stSaved')
                tab('remote');assert not page.locator('#ctl-pause:visible').count()
                widths={}
                for lang in ('fr','en','de','es','it','nl','pt'):
                    query='luminosite' if lang=='fr' else localized(lang,'Luminosité').lower()
                    if lang!='fr':
                        page.select_option('#uiLocale',lang)
                        page.reload()
                        assert page.input_value('#uiLocale')==lang
                        assert page.locator('html').get_attribute('lang')==lang
                        assert localized(lang,'Clé d’accès') in page.inner_text('body')
                        login()
                        assert page.locator('#jump').get_attribute('aria-label')==localized(lang,'Rechercher une chaîne, une vidéo ou un réglage')
                        assert page.locator('#tv_guide').get_attribute('aria-label')==localized(lang,'Guide')
                    for width in [320,360,720,780,781,820,1220]:
                        page.set_viewport_size({'width':width,'height':900})
                        assert page.evaluate('document.documentElement.scrollWidth===innerWidth'),(lang,width)
                        q=page.locator('#quick').bounding_box();jump=page.locator('#jump').bounding_box()
                        assert q['x']+q['width']<=jump['x'] and abs(q['y']-jump['y'])<2,(width,q,jump)
                        page.fill('#jump',query);results=page.locator('#matches').bounding_box()
                        assert results['x']>=0 and results['x']+results['width']<=width+1
                        page.press('#jump','Escape')
                    page.fill('#jump',query);page.press('#jump','Enter')
                    page.locator('#brightness:focus').wait_for()
                    for width in [360,820,1220]:
                        page.set_viewport_size({'width':width,'height':900});layout={}
                        for name in destinations:
                            tab(name);layout[name]=page.evaluate('document.documentElement.scrollWidth-innerWidth')
                            assert page.is_visible('#uiLocale'), (lang,width,name)
                            if lang=='fr' and width==360 and name in ('programmes','schedule','catalogue','integrations','backups','network'):
                                title=page.locator('#'+name+' h2').first
                                original=title.inner_text()
                                page.select_option('#uiLocale','en')
                                assert title.inner_text()!=original, (name,original)
                                if name=='catalogue':page.fill('#catalogueQuery','Carnet de route')
                                page.select_option('#uiLocale','fr')
                                assert title.inner_text()==original, name
                                if name=='catalogue':
                                    assert page.input_value('#catalogueQuery')=='Carnet de route'
                                    page.fill('#catalogueQuery','')
                                    tab('analysis');tab(name)
                            assert page.locator('#destinations [aria-current=page]').count()==1
                            assert page.evaluate('()=>{const ids=[...document.querySelectorAll("[id]")].map(e=>e.id);return new Set(ids).size===ids.length}')
                            if name=='integrations' and width==360:check_api_examples(page,lang,url,cert,a,j)
                            if name=='catalogue':
                                assert page.locator('.catalogueRow button.mediaEdit').count()>1
                                if lang=='fr' and width==360:
                                    page.wait_for_selector('#metadataSwitch:enabled',timeout=2000)
                                    assert not srv.metadata.enabled
                                    page.click('#metadataSwitch')
                                    page.wait_for_selector('#metadataSwitch[aria-pressed=true]')
                                    assert srv.metadata.enabled and 'TVmaze' in dialogs[-1]
                                    assert page.locator('#catalogue a[href="https://www.tvmaze.com/"]').count()==1
                                    assert page.locator('#catalogue a[href="https://creativecommons.org/licenses/by-sa/4.0/"]').count()==1
                                    page.click('#metadataSwitch')
                                    page.wait_for_selector('#metadataSwitch[aria-pressed=false]')
                                    assert not srv.metadata.enabled
                                    for choice in ('de','pt','it','nl','es','en','fr'):
                                        page.select_option('#tmdbLanguage',choice)
                                        page.wait_for_selector('#tmdbLanguage:enabled')
                                        assert srv.metadata.request({'op':'status'})[1]['tmdb_language']==choice
                                        assert page.input_value('#uiLocale')=='fr' and not srv.metadata.enabled
                                    page.fill('#catalogueQuery','Carnet de route')
                                    assert page.locator('.catalogueRow').count()==1
                                    page.click('.mediaEdit');page.wait_for_selector('#media-title')
                                    assert page.input_value('#media-title')=='Carnet de route'
                                    assert 'TMDB non configuré' in page.inner_text('#mediaDialog')
                                    assert not page.locator('#mediaKind').count()
                                    assert not any(route=='lookup' for route,_ in seen)
                                    page.fill('#media-title','Essai local')
                                    page.fill('#media-genre','Exploration');page.fill('#media-year','1999')
                                    assert page.locator('#mediaDialog').evaluate('d=>d.scrollWidth<=d.clientWidth+1')
                                    page.click('#mediaSave');page.wait_for_selector('#mediaDialog',state='detached')
                                    page.click('#tmdbSettings summary')
                                    assert page.get_attribute('#tmdbKey','type') == 'password'
                                    probe=secrets.token_hex(16)
                                    page.fill('#tmdbKey',probe);page.click('#tmdbSave')
                                    page.wait_for_selector('#tmdbClear:visible')
                                    assert page.input_value('#tmdbKey')=='' and probe not in page.content()
                                    assert not page.evaluate('s=>JSON.stringify([localStorage,sessionStorage]).includes(s)',probe)
                                    page.click('.mediaEdit');page.wait_for_selector('#mediaKind')
                                    ops=[];check_tmdb_search(page,ops,dialogs)
                                    page.keyboard.press('Escape');page.wait_for_selector('#mediaDialog',state='detached')
                                    check_catalogue_posters(page,ops)
                                    page.click('#tmdbClear');page.wait_for_selector('#tmdbClear',state='hidden')
                                    assert sum(route=='lookup' for route,_ in seen)==len(ops)
                                    page.fill('#catalogueQuery','Exploration');assert 'Essai local' in page.inner_text('#catalogue')
                                    page.click('.mediaEdit');assert page.input_value('#media-year')=='1999'
                                    page.keyboard.press('Escape');page.wait_for_selector('#mediaDialog',state='detached')
                                page.fill('#catalogueQuery','Les Planètes');assert 'Les Planètes' in page.inner_text('#catalogue')
                                assert page.locator('.catalogueRow').evaluate_all("""rows=>rows.length>1&&rows.every((r,i)=>
                                    r.scrollWidth<=r.clientWidth+1&&(!i||r.getBoundingClientRect().top>=rows[i-1].getBoundingClientRect().bottom-.5))""")
                            if name=='display':
                                hint=localized(lang,'L’aperçu fonctionne hors ligne avec les polices disponibles sur le lecteur.')
                                assert hint in page.inner_text('#display')
                                if width==360:
                                    for example in ('art_guide','mosaic','teletext','live_guide','episode_browser'):
                                        page.select_option('#featureExample',example)
                                        ready_picture()
                                    page.select_option('#featureExample','')
                                assert not page.locator('#ui_font optgroup, #ui_font option:disabled').count()
                            if name=='display' and lang=='fr' and width==360:snapshot('mobile')
                            if name=='display' and lang=='en' and width==1220:
                                assert 'Transition effect' in page.inner_text('#display');snapshot('display-en')
                            if name=='soundtrack':
                                assert page.input_value('#language')==app.local.studio.options['language']=='fr'
                        widths[lang,width]=layout
                    if lang=='fr':
                        tab('remote');page.click('#standby');page.wait_for_selector('#standby[aria-pressed=true]')
                        tab('backups');page.wait_for_selector('#portableExport');snapshot('backups')
                        page.click('#snapshotSave');page.wait_for_selector('.snapshotPreview')
                        page.locator('.snapshotPreview').first.click();page.wait_for_selector('#portableApply')
                        page.locator('#portablePreview').get_by_text('Annuler',exact=True).click()
                        with page.expect_download() as downloaded:
                            page.click('#portableExport')
                        source=downloaded.value.path().read_bytes()
                        doc=json.loads(source)
                        assert doc['format']=='nbx-studio-1' and 'logos' in doc and 'audio_device' not in doc['options']
                        # Exercise the large transfer envelope on the real local bus.
                        page.set_input_files('#portableFile',{'name':'studio.json','mimeType':'application/json','buffer':b' '*150000+source})
                        page.wait_for_selector('#portableApply')
                        rev=app.local.revision
                        page.click('#portableApply');page.wait_for_selector('#portableUndo')
                        assert app.local.revision==rev+1 and app.standby
                        page.click('#portableUndo');page.wait_for_selector('#portableApply');page.click('#portableApply')
                        page.wait_for_selector('#editStatus:has-text("Configuration importée")')
                        assert app.local.revision==rev+2 and app.standby
                        tab('remote');page.click('#standby');page.wait_for_selector('#standby[aria-pressed=false]')
                    page.click('#logout');page.wait_for_selector('#entry');assert page.locator('img.frame').count()==0
                    assert page.evaluate('Object.keys(localStorage)')==['nbx.ui.locale']
                print('layout',{str(k):{n:x for n,x in v.items() if x} for k,v in widths.items()},flush=True)
                assert max(x for d in widths.values() for x in d.values())==0
                assert not any(s>=400 for u,s in seen),seen
                print('mpv',app.player._mpv.mpv_version,'https',len(seen),'endpoints',sorted(set(k for k,_ in seen)),'shots',len(list(shots.glob('*.png'))),'errors',len(errors));assert not errors
            except Exception:
                print('FAILED',page.locator('body').inner_text()[-485:],seen[-9:],flush=True);page.screenshot(path=str(tmp.parent/'failed.png'),full_page=True);raise
            finally:b.close()
    finally:
        if errors:print('ERRORS',str(errors)[:925])
        halt.set();th.join(timeout=2);srv.shutdown();srv.server_close();agent.shutdown();agent.server_close();app.shutdown()

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:
        run(Path(d))

import subprocess, re


def without_preview_bytes(source):
    # Do not mistake random base64 in a WebP preview for a hardware label.
    return re.sub(r'"data:image/webp;base64,[A-Za-z0-9+/=]+"(?:\s*\+\s*"[A-Za-z0-9+/=]+")*', '""', source)


def test_preview_filter_keeps_labels_and_neighbouring_text():
    source = '"data:image/webp;base64,AAAA" +\n "NUCA", "NUC", "other NUC"'
    assert without_preview_bytes(source) == '"", "NUC", "other NUC"'


def test_bundle_is_reproducible_complete_and_parses():
    import nbxweb
    bundle=nbxweb.panel()
    assert nbxweb.panel()==bundle
    assert b'[truncated]' not in bundle and 'NUC' not in without_preview_bytes(bundle.decode())
    keys=re.findall(rb'data-view="(\w+)"',bundle)
    assert len(keys)==len(set(keys))==21
    assert {b'epg',b'policies',b'watch',b'network'}<=set(keys)
    assert b'data-family="system" data-view="network"' in bundle
    assert len(set(re.findall(rb'data-group="(\w+)"',bundle)))==5
    assert b'id="uiLocale"' in bundle and b'Access key' in bundle
    assert b'unsafe-eval' not in bundle and b'sessionStorage' not in bundle
    for k in keys:
        assert bundle.count(b'id="'+k+b'"')==1
    for marker in (b'appendNetworkTools(', b'healthCards(', b'snapshotList(', b'exploreFolder('):
        assert marker in bundle
    assert b'initMaintenance' in bundle and b'captureFrame' in bundle
    assert b'__NBX_' not in bundle
    import shutil
    if shutil.which('node'):
        for script in re.findall(rb'<script>(.*?)</script>',bundle,re.S):
            subprocess.run(['node','--check'],input=script,check=True)

def test_all_interface_languages_ship_in_the_offline_panel():
    import json
    import nbxweb
    from pathlib import Path
    web = Path(__file__).resolve().parents[1] / 'web'
    page = nbxweb.panel().decode()
    options = page.split('id="uiLocale"', 1)[1].split('</select>', 1)[0]
    codes = re.findall(r'<option value="(\w+)"', options)
    assert sorted(codes) == ['de', 'en', 'es', 'fr', 'it', 'nl', 'pt']
    messages, _ = json.JSONDecoder().raw_decode(page.split('const messages=', 1)[1])
    assert set(messages) == set(codes)
    for code in codes:
        if code == 'fr':
            continue
        for part in ('studio', 'maintenance'):
            def load(lang):
                return json.loads((web / f'{part}.{lang}.json').read_text(encoding='utf-8'))
            local, ref = load(code), load('en')
            assert local.keys() == ref.keys()
            for k, text in local.items():
                assert messages[code][k] == text and text.strip()
                assert sorted(re.findall(r'{\w+}', text)) == sorted(re.findall(r'{\w+}', k))
                assert text.count('\n') == ref[k].count('\n')
                assert re.findall(r'^\s+|\s+$', text) == re.findall(r'^\s+|\s+$', ref[k]), (code, k)
        assert messages[code]['fr-FR'].startswith(code+'-')
        assert messages[code]['Clé d’accès'] != 'Clé d’accès'


def test_network_is_generic_in_all_bundled_languages():
    import nbxweb
    page = nbxweb.panel().decode()
    network = page.split('function openNetwork()', 1)[1].split('function drawInfo(', 1)[0]
    for marker in ('waitPeer', 'waitEnabled', 'mountPreference', '.shares', 'SMB', 'NFS', 'NAS'):
        assert marker not in network
    for retired in ('NAS concerné', 'Attendre Ethernet avant le montage', 'Connexions TCP établies · SMB / NFS',
                    'Aucune connexion SMB ou NFS détectée.', 'Interfaces réseau, accès HTTPS et connexions SMB/NFS',
                    'Le trajet réel de cette connexion reste incertain.', 'le routage et le NAS'):
        assert retired not in page


def test_csp_never_blocks_a_local_script():
    import nbxweb, hashlib,base64
    page=nbxweb.panel()
    for tag in re.findall(rb'<meta http-equiv="Content-Security-Policy"[^>]+>',page):
        for script in re.findall(rb'<script>(.*?)</script>',page,re.S):
            assert base64.b64encode(hashlib.sha256(script).digest()) in tag


def test_studio_catalog_covers_controls_and_server_validation():
    import ast
    import json
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    web = root / 'web'
    en = json.loads((web / 'studio.en.json').read_text(encoding='utf-8'))
    en.update(json.loads((web / 'maintenance.en.json').read_text(encoding='utf-8')))
    files = ('template.html', 'controls.js', 'navigation.js', 'station.js', 'locale.js', 'admin.js', 'nettools.js')
    source = '\n'.join((web / f).read_text(encoding='utf-8') for f in files)
    settings = re.findall(r"^  (\w+):'([^']+)'", source.split('const settingNames=')[0], re.M)
    assert len(dict(settings)) == len(settings) == 64
    assert {k for k, _ in settings if k.startswith('page_')} == {
        'page_guide_size', 'page_guide_summary', 'page_mosaic_size', 'page_mosaic_labels',
        'page_teletext_palette', 'page_teletext_large',
    }
    assert 'retro_pages' not in dict(settings)
    assert {'art_guide', 'mosaic', 'teletext'} <= dict(settings).keys()
    expected = {label for k, label in settings}
    expected.update(re.findall(r"\bt\('([^'\n]*)'", source))
    expected.update(re.findall(r'data-i18n>([^<>]+)<', source))
    expected.update(re.findall(r'(?:aria-label|placeholder)="([^"{}]+)"', source.split('<script>')[0]))
    tree = ast.parse((root / 'nostalgiabox' / 'studio.py').read_text(encoding='utf-8'))
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and getattr(node.func, 'id', None) == 'require'
                and len(node.args) == 2 and isinstance(node.args[1], ast.Constant)):
            expected.add(node.args[1].value)
    assert not expected - en.keys(), sorted(expected - en.keys())


def test_localized_api_errors_keep_numbers_and_leave_unknown_details_alone():
    import shutil
    import nbxweb
    if not shutil.which('node'):
        import pytest
        pytest.skip('Requires Node.js')
    page = nbxweb.panel().decode('utf-8')
    src = page[page.index('const messages='):page.index('// Register only static text')]
    js = """
      const document = {getElementById: () => ({})};
      const assert = require('node:assert/strict');
    """ + src + """
      locale = 'en';
      assert.equal(apiError('Deux programmes se chevauchent à 16:40.'), 'Two programmes overlap at 16:40.');
      assert.equal(apiError('Chaîne 21 : aucune vidéo après filtrage.'), 'Channel 21: no videos match the filters.');
      assert.equal(apiError('Valeur hors limites : initial_volume'), 'Value out of range: initial_volume');
      assert.equal(apiError('Réglage invalide.'), 'Invalid setting.');
      assert.equal(apiError('Archives / Station 2'), 'Archives / Station 2');
      assert.equal(apiError('Une opération est déjà en cours.'), 'An operation is already in progress.');
      assert.equal(apiError('Échec Git (code 128).'), 'Git failed (code 128).');
      assert.equal(apiError('Simulation APT impossible : délai dépassé, vérifier l’état local.'),
                   'APT simulation failed: timed out. Check the device locally.');
      assert.equal(apiError('Archives (code 128).'), 'Archives (code 128).');
      assert.equal(apiError('Actualiser'), 'Actualiser');
      locale = 'fr';
      assert.equal(apiError('Chaîne 21 : aucune vidéo après filtrage.'), 'Chaîne 21 : aucune vidéo après filtrage.');
    """
    subprocess.run(['node'], input=js, text=True, check=True)

def test_studio_opens_on_live_tv_with_shared_category_search():
    import nbxweb
    bundle = nbxweb.panel().decode()
    assert 'id="brand"' in bundle and 'class="stripes"' in bundle
    assert 'id="menusTab"' not in bundle and 'id="directory"' not in bundle
    assert 'data-shortcut' not in bundle and 'drawDirectory' not in bundle
    header = bundle.split('<header id="masthead"', 1)[1].split('</header>', 1)[0]
    assert bundle.count('id="jump"') == 1 and header.index('id="quick"') < header.index('id="jump"')
    groups = re.findall(r'data-group="(\w+)"', header)
    assert groups == ['live', 'shows', 'media', 'player', 'system']
    assert set(groups) == set(re.findall(r'data-family="(\w+)"', bundle))


def test_studio_access_stays_generic_and_integrations_document_only_playback():
    import nbxweb
    bundle = nbxweb.panel().decode()
    html = bundle.split('<script>')[0].casefold()
    assert 'jeedom' not in html and 'home assistant' not in html
    for example in ('Jeedom', 'Home Assistant', 'GET /api/state', 'POST /api/command',
                    'Authorization: Bearer <AUTOMATION>', 'Content-Type: application/json',
                    'NBX_ALLOW', '/etc/nostalgiabox/automation', '!secret nbx_authorization',
                    '/etc/nbxweb/jeedom.token', 'NostalgiaBox-Jeedom.zip', 'jeedomKit', 'jeedom-kit',
                    'KEY_ENTER', 'irReceiverHelp'):
        assert example in bundle
    assert 'verify_ssl: false' not in bundle and '?token=' not in bundle
    assert 'sinric pro' not in bundle.casefold()
    assert 'Google Home' not in bundle and 'FLIRC' not in bundle and 'NUC' not in without_preview_bytes(bundle)
    assert 'clé de pilotage' in bundle and 'playback key' in bundle
"""Offline Studio bundle: edit channel graphics without talking to a player."""
import json
import os
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

import nbxweb
from nostalgiabox.station import CHANNEL, DEFAULT

WEB = Path(__file__).resolve().parents[1] / 'web'
IDENTITY = dict(theme='off', accent='#42D9FF', face='auto', motion=False, clock=False,
                banner=False, announce=False, seasonal=False, effect='off', startup='',
                idle='off', caption='')
CLIP = '1a' * 10
NAME = '<b>Studio & TV</b>'


@pytest.fixture(scope='module')
def browser():
    playwright = pytest.importorskip('playwright.sync_api')
    with playwright.sync_playwright() as pw:
        exe = os.environ.get('CHROME') or pw.chromium.executable_path
        if not Path(exe).exists():
            pytest.skip('Requires local Chromium')
        chrome = pw.chromium.launch(executable_path=exe, args=['--disable-background-networking'])
        yield chrome
        chrome.close()


@pytest.fixture
def studio(browser):
    old = {k: v for k, v in CHANNEL.items() if k not in IDENTITY}
    data = dict(revision=7, remaining=0, defaults=old, folders=[],
                channels=[dict(number=1, name=NAME, logo=False), dict(number=2, name='B', logo=True)],
                clips=[dict(id=CLIP, name='_breaks/<b>intro</b>.mp4')],
                values=dict(DEFAULT, channels={'1': dict(old, every=3)}))
    ui = SimpleNamespace(errors=[], saves=[], data=data, reject=False)
    origin = 'https://studio.invalid/'
    panel = nbxweb.panel()

    def intercept(route):
        req = route.request
        if req.url == origin:
            return route.fulfill(body=panel, content_type='text/html; charset=utf-8')
        if req.url == origin + 'api/session':
            return route.fulfill(json={'id': 'test-session'})
        if req.url == origin + 'api/state':
            return route.fulfill(json=dict(studio_access=True, status='playing', revision=1,
                                           channels=[], volume=25, channel=1))
        if req.url == origin + 'api/station':
            args = req.post_data_json
            if args['op'] == 'read':
                return route.fulfill(json=data)
            if args['op'] == 'sample':
                items = [dict(number=i, file=str(i), title=f'<i>Film {i}</i>') for i in (1, 2)]
                return route.fulfill(json=dict(total=2, items=items))
            if args['op'] == 'logo':
                return route.fulfill(json={'png': ui.png})
            if args['op'] == 'save':
                ui.saves.append(args)
                if ui.reject:
                    return route.fulfill(status=409, json={})
                data.update(values=args['values'], revision=data['revision'] + 1)
                return route.fulfill(json=data)
        ui.errors.append(req.url)
        route.abort()

    def visit(lang='fr', width=1120, motion='no-preference'):
        page = browser.new_page(locale=lang, viewport={'width': width, 'height': 820}, reduced_motion=motion)
        page.set_default_timeout(5000)
        page.on('pageerror', lambda e: ui.errors.append(str(e)))
        page.route('**/*', intercept)
        page.goto(origin)
        page.wait_for_selector('#remote')
        ui.png = page.evaluate("document.createElement('canvas').toDataURL().split(',')[1]")
        page.locator('#policiesTab').evaluate('el => el.click()')
        page.wait_for_selector('#st-channel')
        return page

    ui.visit = visit
    yield ui
    for context in browser.contexts:
        context.close()
    assert not ui.errors


def test_audio_only_in_opening(studio):
    sound = '3b' * 10
    studio.data['sounds'] = [dict(id=sound, name='_breaks/tone.wav')]
    page = studio.visit()
    page.select_option('#st-theme', 'modern')
    assert page.locator(f'#st-startup option[value="{sound}"]').count() == 1
    assert not page.locator(f'#st-intro option[value="{sound}"], #st-outro option[value="{sound}"]').count()
    page.select_option('#st-startup', sound)
    page.click('#stSave')
    page.wait_for_selector('#stSaved')
    assert studio.saves[-1]['values']['channels']['1']['startup'] == sound


def test_channel_drafts_and_save(studio):
    page = studio.visit()
    assert page.is_visible('#st-theme')
    assert page.input_value('#st-theme') == 'off' and not page.is_visible('#st-clock')
    assert not page.is_visible('#pendingSummary')
    page.select_option('#st-theme', 'custom')
    assert page.input_value('#st-accent') == '#42d9ff'
    page.fill('#st-accent', '#afe001')
    page.select_option('#st-face', 'mono')
    for key in ('badge', 'motion', 'clock', 'banner', 'announce', 'seasonal'):
        page.check('#st-' + key)
    page.select_option('#st-effect', 'tuning')
    page.select_option('#st-startup', CLIP)
    page.select_option('#st-idle', 'closed')
    page.fill('#st-caption', '<img src=x>\t' + 'x' * 60)
    text = '<img src=x>' + 'x' * 37
    assert page.input_value('#st-caption') == text
    assert page.is_visible('#pendingSummary')
    page.once('dialog', lambda d: d.dismiss())
    page.locator('#remoteTab').evaluate('el => el.click()')
    assert page.is_visible('#policies') and not studio.saves
    page.select_option('#st-channel', '2')
    assert page.input_value('#st-theme') == 'off'
    page.select_option('#st-channel', '1')
    assert page.input_value('#st-caption') == text
    studio.reject = True
    with page.expect_response(lambda r: r.status == 409):
        page.click('#stSave')
    page.wait_for_selector('#stSave:enabled')
    assert page.is_visible('#pendingSummary') and page.input_value('#st-startup') == CLIP
    studio.reject = False
    page.click('#stSave')
    page.wait_for_selector('#stSaved')
    assert not page.is_visible('#pendingSummary')
    assert len(studio.saves) == 2 and studio.saves[0] == studio.saves[1]
    saved = studio.saves[-1]
    assert saved['revision'] == 7 and not IDENTITY.keys() & saved['values'].keys()
    first, second = (saved['values']['channels'][str(n)] for n in (1, 2))
    assert first['every'] == 3 and first['badge'] and first['intro'] == ''
    assert {k: first[k] for k in IDENTITY} == dict(
        theme='custom', accent='#AFE001', face='mono', motion=True, clock=True, banner=True,
        announce=True, seasonal=True, effect='tuning', startup=CLIP, idle='closed', caption=text)
    assert {k: second[k] for k in IDENTITY} == IDENTITY
    assert page.input_value('#st-caption') == text


def test_preview_live_scenes_and_inert_off(studio):
    page = studio.visit()
    screen = page.locator('#stBadge')
    page.wait_for_selector('#stSample .sampleItem')
    page.check('#st-badge')
    page.select_option('#st-corner', 'bl')
    page.fill('#st-opacity', '55')
    assert screen.locator('span.sampleMark').inner_text() == NAME
    assert screen.locator('span.sampleMark').evaluate('el => getComputedStyle(el).opacity') == '0.55'
    for theme, color, face in [('vintage', '#F2BA72', 'serif'), ('vhs', '#74FFD1', 'mono'),
                               ('tv90', '#FFD640', 'sans'), ('satellite', '#69BDFF', 'sans'),
                               ('modern', '#F5F7FA', 'sans'), ('custom', '#42D9FF', 'sans')]:
        page.select_option('#st-theme', theme)
        assert screen.get_attribute('data-theme') == theme
        assert screen.get_attribute('data-face') == face
        assert screen.evaluate("el => getComputedStyle(el).getPropertyValue('--st-accent').trim()") == color
    page.select_option('#st-face', 'serif')
    assert screen.get_attribute('data-face') == 'serif'
    page.fill('#st-accent', '#135abc')
    assert screen.evaluate("el => el.style.getPropertyValue('--st-accent')") == '#135ABC'
    page.check('#st-seasonal')
    month = page.evaluate('new Date().getMonth()')
    assert screen.evaluate("el => el.style.getPropertyValue('--st-accent')") == (
        '#8AD8FF', '#94E77A', '#FFD23F', '#FF914D')[(month + 1) % 12 // 3]
    for key in ('clock', 'banner', 'motion'):
        page.check('#st-' + key)
    assert re.fullmatch(r'\d\d:\d\d', screen.locator('time').inner_text())
    assert all(f'<i>Film {i}</i>' in screen.inner_text() for i in [1, 2])
    assert not screen.locator('i').count()
    assert screen.locator('span.sampleMark').evaluate('el => el.getAnimations().length')
    page.check('#st-announce')
    assert screen.get_attribute('data-scene') == 'announce'
    assert 'Film 2' in screen.inner_text() and 'Film 1' not in screen.inner_text()
    for effect in ('wipe', 'tuning'):
        page.select_option('#st-effect', effect)
        assert screen.get_attribute('data-scene') == 'live'
        assert screen.get_attribute('data-effect') == effect
        assert screen.locator('.stTransition').evaluate('el => el.getAnimations().length')
    page.select_option('#st-idle', 'pattern')
    assert screen.get_attribute('data-scene') == 'pattern' and NAME in screen.inner_text()
    assert not screen.locator('.sampleMark:visible,time:visible').count()
    page.select_option('#st-idle', 'closed')
    page.fill('#st-caption', '<svg onload=alert(1)>')
    assert screen.get_attribute('data-scene') == 'closed'
    assert '<svg onload=alert(1)>' in screen.inner_text() and not screen.locator('svg').count()
    page.click('#stLivePreview')
    assert screen.get_attribute('data-scene') == 'live' and 'Film 1' in screen.inner_text()
    page.select_option('#st-theme', 'off')
    assert screen.inner_text() == NAME and not page.is_visible('#stLivePreview')
    assert not screen.evaluate('el => el.getAnimations({subtree:true}).length')
    assert not page.is_visible('#st-caption') and not page.is_visible('#st-effect')
    page.select_option('#st-theme', 'vhs')
    assert page.input_value('#st-caption') == '<svg onload=alert(1)>'


def test_logo_reduced_motion_and_preview_without_dirtying(studio):
    studio.data['values']['channels']['2'] = dict(CHANNEL, **dict(IDENTITY, theme='tv90',
        motion=True, announce=True, effect='wipe', idle='pattern'), badge=True)
    page = studio.visit(motion='reduce')
    page.select_option('#st-channel', '2')
    page.wait_for_selector('#stBadge img.sampleMark:visible')
    assert page.locator('#stBadge img').evaluate('el => el.naturalWidth') > 0
    assert not page.is_visible('#stBadge span.sampleMark')
    page.click('#stIdlePreview')
    assert page.get_attribute('#stBadge', 'data-scene') == 'pattern'
    page.click('#stAnnouncePreview')
    assert page.get_attribute('#stBadge', 'data-scene') == 'announce'
    page.click('#stLivePreview')
    assert not page.is_visible('#pendingSummary') and not studio.saves
    assert not page.locator('#stBadge').evaluate('el => el.getAnimations({subtree:true}).length')
    page.emulate_media(reduced_motion='no-preference')
    assert page.locator('#stBadge img').evaluate('el => el.getAnimations().length')
    page.uncheck('#st-badge')
    assert not page.locator('#stBadge .sampleMark:visible').count()


@pytest.mark.parametrize('lang', ['fr', 'en', 'de', 'es', 'it', 'nl', 'pt'])
def test_localized_mobile_preview(studio, lang):
    page = studio.visit(lang, width=320)
    page.select_option('#st-theme', 'custom')
    page.select_option('#st-idle', 'closed')
    page.check('#st-announce')
    page.fill('#st-caption', '🎬' * 49)
    assert page.input_value('#st-caption') == '🎬' * 48
    assert page.locator('#stBadge .stIdle bdi').inner_text() == '🎬' * 48
    assert page.locator('#stBadge').evaluate('el => el.clientHeight > 120 && el.scrollHeight <= el.clientHeight + 1')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert page.locator('.stMonitor').evaluate('el => el.scrollWidth <= el.clientWidth')
    assert page.locator('#st-startup option').last.text_content() == '_breaks/<b>intro</b>.mp4'
    catalog = {} if lang == 'fr' else json.loads((WEB / f'studio.{lang}.json').read_text(encoding='utf-8'))
    for selector, key in [('#st-theme', 'Thème de la chaîne'), ('#st-effect', 'Effet de transition'),
                          ('#st-caption', 'Texte sans signal · 48 caractères max.')]:
        assert page.locator(selector).evaluate("el => el.labels[0].querySelector('span').textContent") == (
            key if lang == 'fr' else catalog[key])
    assert page.locator('.stMonitor').inner_text().startswith(
        'Aperçu de la chaîne' if lang == 'fr' else catalog['Aperçu de la chaîne'])
    if lang != 'fr':
        source = (WEB / 'station.js').read_text(encoding='utf-8')
        assert not set(re.findall(r"\bt\('([^'\n]*)'", source)) - catalog.keys()


def test_theme_swatch_without_overlays_and_missing_clip(studio):
    studio.data['values']['channels']['1'].update(
        theme='custom', accent='url(https://studio.invalid/untrusted)', startup='bb' * 10)
    page = studio.visit()
    screen = page.locator('#stBadge')
    swatch = page.locator('.stMonitor output')
    assert screen.inner_text() == '' and swatch.is_visible()
    assert swatch.inner_text() == '#42D9FF'
    assert page.input_value('#st-accent') == '#42d9ff'
    assert page.input_value('#st-startup') == 'bb' * 10
    assert page.locator('#st-startup option:checked').inner_text() == 'Jingle indisponible'
    for month, accent in [(11, '#8AD8FF'), (2, '#94E77A'), (5, '#FFD23F'), (8, '#FF914D')]:
        page.evaluate('month => {Date.prototype.getMonth = () => month}', month)
        page.check('#st-seasonal')
        assert swatch.inner_text() == accent
        page.uncheck('#st-seasonal')
        assert swatch.inner_text() == '#42D9FF'
    page.select_option('#st-theme', 'off')
    assert not swatch.is_visible()

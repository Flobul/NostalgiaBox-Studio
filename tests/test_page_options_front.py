"""Exercise the offline TV controls without a player or a live Studio server."""
import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

import nbxweb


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
    flags = ('art_guide', 'mosaic', 'teletext', 'live_guide', 'now_next', 'episode_browser',
             'intermissions', 'crt_remote', 'bedtime', 'mixed_channels', 'auto_scan', 'google_home')
    features = dict(revision=7, values=dict.fromkeys(flags, False), pages={}, clips=0, voice='disabled')
    options = dict(ui_color='#aabbcc', ui_dim_color='#778899', ui_font='VT323', ui_glow=False,
                   transition='none', transition_duration=0, bridge_seconds=0, osd_duration=2,
                   channel_bug_seconds=3, power_off_on_min_volume=False)
    ui = SimpleNamespace(errors=[], saves=[], dialogs=[], accept=True, features=features, failure=None)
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
        if req.url == origin + 'api/station' and req.post_data_json == {'op': 'read'}:
            return route.fulfill(json={'values': {}})
        if req.url == origin + 'api/studio':
            return route.fulfill(json=dict(channels=[], options=options, schedule=[], revision=1,
                                           fonts={'VT323': 'VT323'}))
        if req.url == origin + 'api/features':
            args = req.post_data_json
            if args:
                ui.saves.append(args)
                if ui.failure == 'conflict':
                    return route.fulfill(status=409, json={})
                if ui.failure == 'mismatch':
                    return route.fulfill(json=dict(features, revision=args['revision'] + 1, values=args['values']))
                features.update(revision=features['revision'] + 1, values=args['values'], pages=args.get('pages', {}))
            return route.fulfill(json=features)
        ui.errors.append(req.url)
        route.abort()

    def dialog(d):
        ui.dialogs.append(d.message)
        d.accept() if ui.accept else d.dismiss()

    def visit(lang='fr', width=1120):
        page = browser.new_page(locale=lang, viewport={'width': width, 'height': 820})
        page.set_default_timeout(4000)
        page.on('pageerror', lambda e: ui.errors.append(str(e)))
        page.on('dialog', dialog)
        page.route('**/*', intercept)
        page.goto(origin)
        page.wait_for_selector('#remote')
        page.locator('#displayTab').evaluate('el => el.click()')
        page.wait_for_selector('#saveFeatures')
        page.wait_for_selector('#ui_font')
        return page

    ui.visit = visit
    yield ui
    for context in browser.contexts:
        context.close()
    assert not ui.errors


@pytest.mark.parametrize('width', [360, 1220])
def test_interface_language_keeps_current_tab_and_both_drafts(studio, width):
    page = studio.visit(width=width)
    page.fill('#osd_duration', '5')
    page.check('#feature_mosaic')
    page.select_option('#page_mosaic_labels', 'program')
    for lang in ('en', 'fr'):
        assert page.is_visible('#uiLocale') and page.is_enabled('#uiLocale')
        page.select_option('#uiLocale', lang)
        assert page.locator('html').get_attribute('lang') == lang
        assert page.evaluate("localStorage.getItem('nbx.ui.locale')") == lang
        assert page.locator('#displayTab').get_attribute('aria-current') == 'page'
        assert page.inner_text('#display h2') == page.inner_text('#displayTab')
        assert ('Mosaïque' in page.inner_text('#guideCycle')) == (lang == 'fr')
        assert page.input_value('#featureExample') == 'mosaic'
        assert page.input_value('#page_mosaic_labels') == 'program'
        assert page.is_checked('#feature_mosaic') and page.is_enabled('#saveFeatures')
        assert page.input_value('#osd_duration') == '5' and page.is_enabled('#save')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert not studio.dialogs and not studio.saves


def test_language_redraws_integrations_and_keeps_draft(studio):
    page = studio.visit()
    page.fill('#osd_duration', '5')
    page.locator('#integrationsTab').evaluate('el => el.click()')
    before = page.inner_text('#jeedomKit')
    page.select_option('#uiLocale', 'en')
    assert page.inner_text('#integrations h2') == page.inner_text('#integrationsTab')
    assert page.inner_text('#jeedomKit') != before
    page.locator('#displayTab').evaluate('el => el.click()')
    assert page.input_value('#osd_duration') == '5'
    assert not studio.dialogs and not studio.saves


def test_guide_button_cycles_only_through_checked_views(studio):
    page = studio.visit()
    cycle = page.locator('#guideCycle')
    assert cycle.count() == 1 and cycle.get_attribute('role') == 'status'
    assert 'inactive' in cycle.inner_text()
    card = page.locator('.guideView:has(#feature_teletext)')
    background = 'e => getComputedStyle(e).backgroundColor'
    inactive = card.evaluate(background)
    page.select_option('#page_teletext_palette', 'amber')
    assert card.evaluate(background) == inactive
    page.select_option('#page_teletext_palette', 'classic')
    for key, order in [('teletext', 'Télétexte'), ('art_guide', 'Guide illustré → Télétexte'),
                       ('mosaic', 'Guide illustré → Mosaïque → Télétexte'),
                       ('art_guide', 'Mosaïque → Télétexte'), ('teletext', 'Mosaïque')]:
        page.click('#feature_' + key)
        assert cycle.inner_text().endswith(order + ' → Fermer')
        assert (card.evaluate(background) != inactive) == page.is_checked('#feature_teletext')
    page.uncheck('#feature_mosaic')
    assert 'inactive' in cycle.inner_text() and page.is_disabled('#saveFeatures')
    assert not studio.saves


def test_preview_disabled_views_and_all_variants_in_panel_language(studio):
    panel = nbxweb.panel().decode().replace('" +\n    "', '')
    samples, _ = json.JSONDecoder().raw_decode(panel.split('const tvSamples = ', 1)[1])
    variants = {
        'art_guide': ('guide_size', 'guide_summary', ['6_1', '4_1', '4_0', '6_0']),
        'mosaic': ('mosaic_size', 'mosaic_labels', ['6_channel', '4_channel', '4_program', '6_program']),
        'teletext': ('teletext_palette', 'teletext_large', ['classic_0', 'amber_0', 'amber_1', 'classic_1']),
    }
    page = studio.visit('de')
    choices = page.locator('#featureExample option').evaluate_all('opts => opts.map(o => o.value)')
    assert {'art_guide', 'mosaic', 'teletext'} <= set(choices)
    assert page.is_enabled('#featureExample')
    for view, (first, second, pairs) in variants.items():
        page.select_option('#featureExample', view)
        for pair in pairs:
            for field, value in zip([first, second], pair.split('_')):
                select = page.locator('#page_' + field)
                assert select.is_visible() and select.evaluate('el => !!el.labels[0].innerText.trim()')
                if select.input_value() != value:
                    page.click('#showStill')
                    select.select_option(value)
            assert page.input_value('#featureExample') == view
            canvas = page.locator('#featurePicture:not([aria-busy])')
            assert canvas.evaluate("""async (c, url) => {
              const image = new Image(); image.src = url;
              await image.decode();
              const expected = c.cloneNode();
              expected.getContext('2d').drawImage(image, 0, 0);
              return c.toDataURL() === expected.toDataURL();
            }""", samples['pages']['de'][f'{view}_{pair}']), (view, pair)
            assert not page.is_checked('#feature_' + view)
    assert not studio.saves


def test_tv_draft_spans_tabs_and_saves_typed_pages_separately(studio):
    page = studio.visit()
    page.select_option('#page_guide_summary', '0')
    assert page.is_enabled('#saveFeatures') and page.is_disabled('#save')
    assert 'Options TV : Affichage TV' in page.inner_text('#pendingSummary')
    page.select_option('#page_guide_summary', '1')
    assert page.is_disabled('#saveFeatures') and not page.is_visible('#pendingSummary')
    page.fill('#osd_duration', '5')
    page.select_option('#page_guide_size', '4')
    page.select_option('#page_mosaic_labels', 'program')
    page.select_option('#page_teletext_large', '1')
    page.locator('#sleepTab').evaluate('el => el.click()')
    page.check('#feature_bedtime')
    page.locator('#displayTab').evaluate('el => el.click()')
    assert page.input_value('#page_guide_size') == '4'
    assert page.input_value('#page_mosaic_labels') == 'program'
    assert page.input_value('#page_teletext_large') == '1'
    page.check('#feature_mosaic')
    expected = dict(revision=7, values=dict(studio.features['values'], bedtime=True, mosaic=True),
                    pages=dict(guide_size=4, guide_summary=True, mosaic_size=6, mosaic_labels='program',
                               teletext_palette='classic', teletext_large=True))
    page.click('#saveFeatures')
    page.wait_for_selector('text=Options enregistrées.')
    assert len(studio.saves) == 1 and studio.saves[0] == expected
    assert type(studio.saves[0]['pages']['teletext_large']) is bool
    assert page.is_enabled('#save') and page.is_disabled('#saveFeatures')
    assert 'Options TV' not in page.inner_text('#pendingSummary')
    assert page.input_value('#osd_duration') == '5'
    assert page.input_value('#page_mosaic_labels') == 'program'
    assert 'Affichage TV' in studio.dialogs[-1] and 'Veille' in studio.dialogs[-1]


@pytest.mark.parametrize('failure', ['mismatch', 'conflict'])
def test_save_failures_preserve_page_draft_until_confirmed_reload(studio, failure):
    studio.failure = failure
    studio.features['pages'] = dict(guide_size=4, teletext_palette='classic')
    page = studio.visit()
    assert page.input_value('#page_guide_size') == '4'
    page.select_option('#page_teletext_palette', 'amber')
    page.locator('#sleepTab').evaluate('el => el.click()')
    page.click('#saveFeatures')
    page.wait_for_selector('#featureFields:enabled .extNotice:not(:empty)')
    assert 'Affichage TV' in studio.dialogs[-1]
    assert 'Rechargez les options TV' in page.inner_text('#featureFields')
    page.locator('#displayTab').evaluate('el => el.click()')
    assert page.is_disabled('#saveFeatures')
    assert page.input_value('#page_teletext_palette') == 'amber'
    studio.accept = False
    page.click('#reloadFeatures')
    assert 'Abandonner les options TV : Affichage TV' in studio.dialogs[-1]
    assert page.input_value('#page_teletext_palette') == 'amber'
    studio.accept = True
    page.click('#reloadFeatures')
    page.wait_for_selector('#page_teletext_palette:enabled')
    assert page.input_value('#page_teletext_palette') == 'classic'
    assert not page.is_visible('#pendingSummary') and len(studio.saves) == 1


def test_preview_is_visible_with_its_controls_on_mobile_and_desktop(studio):
    page = studio.visit('de')
    for width in (1120, 880, 360, 320):
        page.set_viewport_size({'width': width, 'height': 820})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        for view in ('art_guide', 'mosaic', 'teletext'):
            control = page.locator('#feature_' + view)
            group = control.locator('xpath=ancestor::*[@role="group"]')
            button = group.get_by_role('button', name='Vorschau', exact=False)
            button.click()
            assert page.input_value('#featureExample') == view
            assert not control.is_checked() and page.is_disabled('#saveFeatures')
            select = group.locator('select').last
            select.evaluate("el => {el.scrollIntoView({block:'center'});el.focus()}")
            assert select.evaluate('el => el === document.activeElement')
            assert group.evaluate('el => el.scrollWidth <= el.clientWidth')
            frame = page.locator('#featurePicture').bounding_box()
            assert 0 <= frame['y'] and frame['y'] + frame['height'] < select.bounding_box()['y'], width
        page.click('#showStill')
        assert 'Videotext' not in page.get_attribute('#featurePicture', 'aria-label')


def test_short_landscape_preview_button_brings_monitor_into_view(studio):
    page = studio.visit()
    page.set_viewport_size({'width': 680, 'height': 375})
    page.get_by_role('button', name='Aperçu · Télétexte').click()
    preview = page.locator('#featurePicture')
    frame = preview.bounding_box()
    assert 0 <= frame['y'] and frame['y'] + frame['height'] <= 375
    assert preview.evaluate('el => el === document.activeElement')
    assert page.input_value('#featureExample') == 'teletext'

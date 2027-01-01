"""Bundled panel with real Studio commands and a temporary catalogue, no receiver."""
import base64
import pytest
from tests.test_network_front import browser, studio
from tests.test_smart_library import jpeg
from tests.test_studio import setup_studio


@pytest.mark.parametrize('width', [360, 1210])
def test_catalogue_and_dynamic_preview(studio, width, tmp_path, monkeypatch):
    folder = tmp_path / 'Episodes'
    folder.mkdir()
    for number in (1, 3):
        (folder / f'Mini.S01E{number:02}.mkv').write_bytes(b'broken')
    app, player, _ = setup_studio(tmp_path, monkeypatch)
    try:
        page = studio.visit()
        page.set_viewport_size(dict(width=width, height=800))
        page.set_default_timeout(4000)
        def route(r):
            name = r.request.url.split('/')[-1]
            if name == 'metadata':
                return r.fulfill(json={'enabled': False, 'saved': 0})
            code, result = app.local.request(name, r.request.post_data_json or {})
            if name in ('state','information'):
                result['studio_access'] = True
            r.fulfill(json=result, status=code)
        page.route('**/api/{studio,media,metadata,information,state,update,features}', route)
        def tab(name):
            el = page.locator('#'+name+'Tab')
            group = el.get_attribute('data-family')
            if page.locator('#quick [aria-current]').get_attribute('data-group') != group:
                if page.is_visible('#categorySelect'):
                    page.select_option('#categorySelect',group)
                else:
                    page.click('[data-group="'+group+'"]')
            el.click()
        tab('catalogue')
        page.fill('#catalogueQuery', 'Mini')
        page.locator('.mediaEdit').first.click()
        page.wait_for_selector('#media-title')
        assert page.locator('#media-tags').count() == 1
        page.fill('#media-tags', 'Été, Noël')
        page.fill('#media-collections', 'Famille')
        page.set_input_files('#media-banner', {'name':'test.jpg','mimeType':'image/jpeg',
                                              'buffer':base64.b64decode(jpeg('blue'))})
        page.click('#mediaSave')
        page.wait_for_selector('#mediaDialog', state='detached')
        page.select_option('#filterTag', 'Été')
        assert page.locator('.catalogueRow').count() == 1
        page.fill('#saveFilterName','Mes séries')
        page.click('#saveFilter')
        page.wait_for_selector('#savedFilters option[value="Mes séries"]', state='attached')
        page.select_option('#filterTag','')
        assert page.locator('.catalogueRow').count() == 2
        page.select_option('#savedFilters','Mes séries')
        assert page.locator('.catalogueRow').count() == 1
        page.click('#inspectGaps')
        page.wait_for_selector('#inspectResults :text("Mini")')
        page.click('#inspectStart')
        page.wait_for_selector('#inspectStop:enabled')
        page.click('#inspectStop')
        page.wait_for_selector('#inspectStart:enabled')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
        tab('programmes')
        page.click('#ruleEditor summary')
        page.fill('#rule-days', '30')
        page.click('#previewRule')
        page.wait_for_selector('#ruleResult li')
        page.click('#applyRule')
        page.wait_for_selector('#clearRule:visible')
        assert page.locator('[data-choose]:enabled').count() == 0
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
        page.click('#clearRule')
        assert page.locator('[data-choose]:enabled').count() > 0
    finally:
        app.shutdown()

from xml.etree import ElementTree as ET
import pytest
from tests.test_network_front import browser, studio
from tests.test_studio import setup_studio
from tests.test_station import settings


@pytest.mark.parametrize('width', [360,820,1220])
def test_xmltv_and_replay_buttons(studio, width, tmp_path, monkeypatch):
    app, player, _ = setup_studio(tmp_path, monkeypatch)
    try:
        assert settings(app, history=True, controls=True)==200
        page = studio.visit()
        page.set_viewport_size(dict(width=width,height=820))
        page.set_default_timeout(3500)
        calls = []
        def route(r):
            args = r.request.post_data_json
            calls.append(args)
            code, result = app.local.request('station',args)
            if args['op']=='forecast':
                result['items'][0]['title']='Test <film> & café'
            if args['op']=='replays':
                code, result=200,dict(enabled=True,replaying=any(d['op']=='replay' for d in calls),
                    items=[dict(id='a'*20,channel=2,date=1700000000,title='Série')])
            if args['op'] in ('replay','live'):
                code,result=200,{}
            r.fulfill(json=result,status=code)
        page.route('**/api/station',route)
        def editor(r):
            if r.request.url.endswith('/metadata'):
                return r.fulfill(json={'enabled': False, 'saved': 0})
            code, result = app.local.request(r.request.url.split('/')[-1], r.request.post_data_json or {})
            r.fulfill(json=result, status=code)
        page.route('**/api/{features,studio,media,metadata}',editor)
        def tab(name):
            el = page.locator('#'+name+'Tab')
            group = el.get_attribute('data-family')
            if page.locator('#quick [aria-current]').get_attribute('data-group') != group:
                if page.is_visible('#categorySelect'):
                    page.select_option('#categorySelect',group)
                else:
                    page.click('[data-group="'+group+'"]')
            el.click()
        tab('epg')
        page.wait_for_selector('.epgSlot')
        assert page.locator('#epgDay').count()==1
        page.select_option('#epgDay','7')
        page.wait_for_selector('#epg[data-offset="168"]')
        with page.expect_download() as save:
            page.click('#epgExport')
        # Only the panel's own output from a fixed synthetic library, no external XML.
        root=ET.parse(save.value.path()).getroot()
        assert root.tag=='tv' and root.find('programme/title').text=='Test <film> & café'
        assert root.find('programme').get('start').endswith(' +0000')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
        tab('watch')
        page.click('.stReplay')
        page.click('#stLive')
        page.wait_for_timeout(100)
        assert dict(op='replay',id='a'*20,channel=2) in calls and {'op':'live'} in calls
    finally:
        app.shutdown()

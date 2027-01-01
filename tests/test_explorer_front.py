"""Exercise the complete offline panel, never the user's media."""
import pytest
from tests.test_network_front import browser, studio


@pytest.mark.parametrize('width', [360, 1210])
def test_index_navigation_and_smart(studio, width):
    page = studio.visit()
    page.set_viewport_size(dict(width=width, height=800))
    page.set_default_timeout(3500)
    requests = []
    def respond(route):
        path = route.request.url.split('/')[-1]
        if path == 'information':
            return route.fulfill(json=dict(version='1.5.0', status='standby', standby=True,
                channels=[], schedule=[], volume=10, channel=1, revision=1, studio_access=True))
        body = route.request.post_data_json
        if path == 'maintenance':
            if body.get('op') == 'overview':
                return route.fulfill(json=dict(disks=[dict(name='sda', size=5000000000)],services={}))
            if body.get('op') == 'smart':
                return route.fulfill(json=dict(reason='missing', passed=None, temperature=None))
            return route.fulfill(json=dict(git=[], mounts=[], apt=False, busy=False))
        assert body['op'] == 'list'
        folder = body['folder']
        requests.append((folder, body['offset']))
        dirs = {'': ['Films', 'Dessins'], 'Films': ['Saison 1'], 'Dessins': []}
        files = [dict(directory=True, name=name) for name in dirs.get(folder, [])]
        if folder == 'Films/Saison 1':
            files = [dict(name='<img>'+('a'*70)+str(i)+'.mkv', id=str(i), size=1000) for i in range(61)]
        off = body['offset']
        return route.fulfill(json=dict(files=files[off:off+60], total=len(files), offline=[], scanning=False))
    page.route('**/api/{information,maintenance,explore}', respond)
    def search(route):
        # The catalogue query can fire before the navigation click on a busy host.
        if route.request.post_data_json in ({'op':'search','q':'Stockage'}, {'op':'search','q':'Informations'}):
            return route.fulfill(json=dict(channels=[],live=[],media=[]))
        route.fallback()
    page.route('**/api/station', search)
    with page.expect_response(lambda r: r.url.endswith('/api/station') and
                              r.request.post_data_json == {'op':'search','q':'Stockage'}) as result:
        page.fill('#jump', 'Stockage')
    assert result.value.status == 200
    page.locator('#matches button').filter(has_text='Stockage').first.click()
    page.locator('#explorer .ixFolder').filter(has_text='Films').click()
    page.locator('#explorer .ixFolder').filter(has_text='Saison 1').click()
    page.wait_for_selector('.ixFile')
    assert page.locator('.ixPath button').all_text_contents()[-2:] == ['Films','Saison 1']
    assert page.locator('.ixTree [aria-current=location]').text_content().strip() == 'Saison 1'
    assert page.locator('#explorer [aria-current=location]').evaluate_all(
        "els => els.length === 2 && els.every(el => getComputedStyle(el).backgroundColor === 'rgb(24, 73, 71)')")
    assert page.locator('.ixFile').count() == 60 and not page.locator('#explorer img').count()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.click('#ixNext')
    page.wait_for_selector('#ixPrev')
    assert page.locator('.ixFile').count() == 1
    page.click('#ixBack')
    page.wait_for_selector('.ixFolder')
    page.click('#ixForward')
    page.wait_for_selector('#ixPrev')
    assert requests[-1] == ('Films/Saison 1',60)
    page.locator('.ixPath button').nth(1).click()
    page.wait_for_selector('.ixFolder')
    if width < 600:
        page.locator('.ixTree summary').click()
    page.locator('.ixTree button').filter(has_text='Dessins').click()
    page.get_by_text('Ce dossier est vide.').wait_for()
    page.fill('#jump', 'Informations')
    page.locator('#matches button').filter(has_text='Informations').first.click()
    page.click('#careLoad')
    page.get_by_role('button',name='SMART',exact=True).click()
    page.get_by_text('smartmontools',exact=False).wait_for()
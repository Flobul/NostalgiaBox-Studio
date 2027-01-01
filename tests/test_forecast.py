from datetime import datetime
from types import SimpleNamespace
from tests.test_station import api, rule
from tests.test_studio import setup_studio


def test_guide_dates_breaks_and_bounds(tmp_path, monkeypatch):
    from nostalgiabox import programming
    now = datetime(2027,1,1,12,0).timestamp()
    monkeypatch.setattr(programming, 'time', SimpleNamespace(time=lambda: now))
    folder = tmp_path / '_breaks'
    folder.mkdir()
    clip = folder / 'Spot.mp4'
    clip.touch()
    app, player, _ = setup_studio(tmp_path, monkeypatch)
    station = app.local.station
    assert rule(app, breaks=True, count=1, maximum=30) == 200
    assert clip in station.clips.values()
    station.measure(clip, 19)
    station.measure(player.current, 300)
    app.local.schedule = [dict(channel=2,days=[5],time='13:00',end='13:45',episode=None,label='Série'),
                          dict(channel=2,days=[5],time='13:30',end='13:45',date='2027-01-08',episode=None,label='Hiver')]
    before = list(player.played),dict(station.counts),dict(station.last_clip)
    code, guide = api(app,'guide',offset=0)
    assert code == 200
    items = guide['rows'][0]['items']
    assert items[0]['interlude'] and items[0]['break_seconds'] == 19
    assert items[1]['start'] == now + 319
    assert guide['events'][0]['title']=='Série'
    code, nxt = api(app,'guide',offset=168)
    assert code == 200 and [e['title'] for e in nxt['events']] == ['Hiver']
    assert api(app,'guide',offset=333)[0]==200
    assert api(app,'guide',offset=334)[0]==400
    for days in (7,14):
        code, result=api(app,'forecast',days=days,channel=2)
        assert code==200 and result['end']==now+days*86400
        assert result['items'][-1]['end']==result['end']
        assert result['items'][0]['start']==now
        assert all(x['end']==y['start'] for x,y in zip(result['items'],result['items'][1:]))
        assert [x['title'] for x in result['items'] if x.get('scheduled')] == ['Série','Hiver'][:days//7]
        assert result['items'][1]['break_seconds']==19
        assert str(tmp_path) not in str(result)
    assert (player.played,station.counts,station.last_clip)==before
    for d in (dict(days=14,channel=True),dict(days=15,channel=2),dict(days=7,channel=55),dict(days=7,channel=2,url='x')):
        assert api(app,'forecast',**d)[0]==400
    app.shutdown()


def test_two_departures_in_same_prediction(tmp_path, monkeypatch):
    from nostalgiabox import programming
    now = datetime(2027,1,1,12,0).timestamp()
    monkeypatch.setattr(programming, 'time', SimpleNamespace(time=lambda: now))
    app, player, _ = setup_studio(tmp_path, monkeypatch)
    app.local.station.measure(player.current, 300)
    app.local.schedule = [dict(channel=2,days=[5],time=t,episode=None,label=t) for t in ('12:01','12:02')]
    try:
        code, result = api(app,'forecast',days=7,channel=2)
        assert code == 200 and result['complete']
        assert result['items'][1]['end']==now+120
        assert result['items'][2]['title']=='12:02'
    finally:
        app.shutdown()

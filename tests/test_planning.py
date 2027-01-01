from datetime import date, datetime
import json
import pytest
from nostalgiabox.studio import valid_schedule
from tests.test_studio import edit
from tests.test_portable import apply, box, export, preview


SUNDAY = date(2026, 12, 27)
NIGHT = dict(time='23:45', days=[7], channel=2, episode=None, end='01:00')
MONDAY = dict(time='00:15', days=[1], channel=3, episode=None)
SPECIAL = dict(MONDAY, date='2026-12-28', label='Soirée', end='00:45', overrun='finish', fill=True)


def checked(*rows):
    return valid_schedule(list(rows), {2: {'a'*20}, 3: {'b'*20}})


def test_calendar_precedence_outside_window_and_overnight():
    from nostalgiabox.planning import occurrences
    rows = checked(NIGHT, SPECIAL)
    assert occurrences(rows, SUNDAY, 1) == []
    assert occurrences(rows, SUNDAY, 8) == [
        (datetime(2026,12,28,0,15), datetime(2026,12,28,0,45), SPECIAL),
        (datetime(2027,1,3,23,45), datetime(2027,1,4,1), NIGHT)]
    assert occurrences(checked(dict(NIGHT, date=SUNDAY.isoformat()), MONDAY), date(2026,12,28), 1) == []
    assert checked(dict(MONDAY, time='01:00'), NIGHT)
    assert checked(dict(time='08:30', channel=2))[0]['days']==list(range(1,8))
    assert checked(dict(NIGHT, trailer='a'*20, locked=True, overrun='cut'))
    for conflict in ((NIGHT, MONDAY), (SPECIAL, dict(SPECIAL, time='00:30')), (NIGHT,NIGHT),
                     (dict(NIGHT,locked=True), SPECIAL)):
        with pytest.raises(ValueError):
            checked(*conflict)


@pytest.mark.parametrize('bad', [dict(date='2026-12-29'), dict(date='2026-02-29'), dict(date='9999-12-31'),
    dict(days=[1,1]), dict(days=[True]), dict(label='  '), dict(label='x\n'), dict(label='x'*81),
    dict(trailer='a'*20), dict(trailer='../x'), dict(locked=1), dict(fill=1), dict(end='00:15'),
    dict(end='24:00'), dict(overrun='keep'), dict(extra=1), dict(date=None), dict(end=None)])
def test_invalid_calendar(bad):
    with pytest.raises(ValueError):
        checked(dict(SPECIAL, **bad))
    with pytest.raises(ValueError):
        checked(dict(MONDAY, fill=True))


def test_unlock_cannot_hide_a_locked_slot_in_same_save():
    from nostalgiabox.planning import protect
    locked = dict(MONDAY, locked=True)
    special = dict(MONDAY, date='2027-01-04')
    with pytest.raises(ValueError, match='verrouillé'):
        protect([locked], [MONDAY, special])
    protect([locked], [MONDAY])
    protect([MONDAY], [MONDAY, special])


def test_unlock_after_media_disappears(tmp_path, monkeypatch):
    from tests.test_studio import setup_studio
    app, _, _ = setup_studio(tmp_path, monkeypatch)
    try:
        local = app.local
        episode, trailer = list(local.studio.index['arthur'])[:2]
        row = dict(SPECIAL, episode=episode, trailer=trailer, locked=True)
        assert local.request('update',dict(edit(app), schedule=[row]))[0] == 200
        local.studio.index['arthur'].pop(trailer)
        local.studio.index['arthur'].pop(episode)
        unlocked = dict(row, locked=False)
        assert local.request('update',dict(edit(app),schedule=[dict(unlocked,episode='a'*20)]))[0] == 400
        assert local.request('update',dict(edit(app),schedule=[unlocked]))[0] == 200
        assert local.request('update',dict(edit(app),schedule=[]))[0] == 200
        assert local.request('update',dict(edit(app),schedule=[row]))[0] == 400
    finally:
        app.shutdown()


def test_transfer_lock_and_explicit_unlock(tmp_path, monkeypatch):
    local, _ = box(tmp_path/'old', monkeypatch)
    body=edit(local.app)
    episode, trailer = list(local.studio.index['arthur'])[:2]
    row=dict(SPECIAL, episode=episode, trailer=trailer, locked=True)
    raw_before=export(local)
    body['schedule']=[row]
    assert local.request('update',body)[0]==200
    for rows in ([], [dict(row,locked=False,time='01:00')], [dict(row,label='Changed')]):
        assert local.request('update',dict(edit(local.app),schedule=rows))[0]==400
        assert local.schedule==[row]
    assert preview(local,raw_before)[0]==400
    raw=export(local)
    assert json.loads(raw)['schedule']==[row]
    local.app.shutdown()
    local,_=box(tmp_path/'new',monkeypatch)
    code,data=preview(local,raw)
    assert code==200 and apply(local,data['token'])[0]==200
    assert local.schedule==[row]
    assert local.request('update',dict(edit(local.app),schedule=[dict(row,locked=False)]))[0]==200
    assert local.request('update',dict(edit(local.app),schedule=[]))[0]==200
    local.app.shutdown()

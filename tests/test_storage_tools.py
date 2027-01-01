from copy import deepcopy
import json
from tests.test_studio import setup_studio, edit, send, Action


def test_channel_fallback_only_for_offline_primary(tmp_path, monkeypatch):
    a, _, _ = setup_studio(tmp_path, monkeypatch)
    try:
        studio = a.local.studio
        data = edit(a)
        row = data['channels'][0]
        row['fallback'] = 'arthur'
        assert a.local.request('update', deepcopy(data))[0] == 200
        assert all(p.parent.name == 'dragon' for p in list(a.lineup)[0].episodes)
        assert edit(a)['channels'][0]['fallback'] == 'arthur'
        studio.index.roots['dragon'] = tmp_path / 'dragon'
        studio.index.offline.add('dragon')
        _, lineup = studio._plan(edit(a), loading=True)
        assert [p.parent.name for p in list(lineup)[0].episodes] == ['arthur']*4
        studio.index.offline.clear()
        _, lineup = studio._plan(edit(a), loading=True)
        assert [p.parent.name for p in list(lineup)[0].episodes] == ['dragon']*4
        for bad in ('../etc', 'dragon', 'missing', False):
            plan = edit(a)
            plan['channels'][0]['fallback'] = bad
            assert a.local.request('update', plan)[0] == 400
    finally:
        a.shutdown()


def test_explore_only_indexed_files_and_read_while_idle(tmp_path, monkeypatch):
    a, _, _ = setup_studio(tmp_path, monkeypatch)
    try:
        rpc = lambda **data: a.local.request('explore', data)
        assert rpc(path='/etc')[0] == 400
        code, result = rpc(op='list', folder='dragon', offset=0)
        assert code == 200 and len(result['files']) == 4
        assert str(tmp_path) not in json.dumps(result)
        key = result['files'][0]['id']
        assert rpc(op='read', id=key)[0] == 409
        send(a, Action.POWER)
        assert rpc(op='read', id='../etc/passwd')[0] == 400
        assert rpc(op='read', id=key)[0] == 202
        a.local.studio.probe.result(timeout=2)
        assert rpc(op='result')[1]['state'] == 'done'
        target = a.local.studio.index['dragon'][key]
        target.unlink();target.symlink_to(tmp_path/'private')
        assert rpc(op='read', id=key)[0] == 202
        a.local.studio.probe.result(timeout=2)
        assert rpc(op='result')[1]['state'] == 'error'
    finally:
        a.shutdown()

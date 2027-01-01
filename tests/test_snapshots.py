import json
import stat


def test_snapshot_policy_and_offline_preview(tmp_path):
    from nbx_snapshots import Snapshots
    now = [1700000000]
    calls = []
    def rpc(route, data):
        calls.append((route, data))
        assert route == 'portable'
        if data['op'] == 'export':
            return 200, {'file': json.dumps({'format':'nbx-studio-1','channels':[now[0]]})}
        assert data['op'] == 'preview' and data['revision'] == 7
        return 200, {'token':'preview'}
    s = Snapshots(tmp_path, rpc, lambda: now[0])
    s.tick()
    assert not calls
    for n in (False, 0, 31):
        assert s.request(dict(op='policy', days=1, keep=n))[0]==400
    assert s.request(dict(op='policy', days=1, keep=2))[0]==200
    for day in range(3):
        s.tick();s.tick();now[0]+=86400
    assert len(calls)==3
    s = Snapshots(tmp_path, rpc, lambda: now[0])
    code, status=s.request({'op':'list'})
    assert code==200 and len(status['items'])==2 and status['keep']==2
    item=status['items'][0]['id']
    code, data=s.request(dict(op='download',id=item))
    assert code==200 and json.loads(data['file'])['channels']==[now[0]-86400]
    assert s.request(dict(op='preview',id=item,revision=7))==(200,{'token':'preview'})
    assert s.request(dict(op='download',id='../private'))[0]==400
    assert s.request(dict(op='preview',id=item,revision=True))[0]==400
    assert s.request(dict(op='policy',days=0,keep=2))[0]==200
    assert s.request(dict(op='save'))[0]==200
    assert len(s.request({'op':'list'})[1]['items'])==2
    for p in tmp_path.rglob('*.json'):
        assert stat.S_IMODE(p.stat().st_mode)==0o600


def test_invalid_backup_never_prunes_or_follows_link(tmp_path):
    from nbx_snapshots import Snapshots
    out={'file':'{"format":"nbx-studio-1","channels":[1]}'}
    s=Snapshots(tmp_path,lambda *_:(200,out))
    s.request(dict(op='policy',days=7,keep=1))
    assert s.request({'op':'save'})[0]==200
    item=s.request({'op':'list'})[1]['items'][0]['id']
    out['file']='{}'
    assert s.request({'op':'save'})[0]==503
    assert s.request(dict(op='download',id=item))[0]==200
    path=next(tmp_path.rglob(item+'.json'))
    path.unlink();path.symlink_to(tmp_path/'private')
    assert s.request(dict(op='download',id=item))[0]!=200
    assert Snapshots(None,None).request({'op':'list'})[0]==503

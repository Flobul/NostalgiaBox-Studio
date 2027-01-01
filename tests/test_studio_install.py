from pathlib import Path
import subprocess,sys
from nostalgiabox.config import load_config
from nostalgiabox.app import TVApp
from nostalgiabox.player import MockPlayer
from nostalgiabox.input.manager import InputManager

BASE=Path(__file__).resolve().parents[1]

def test_stage_offline_empty_library(tmp_path,monkeypatch):
    p=BASE/'scripts/install-studio.sh'
    assert p.exists()
    root=tmp_path/'stage'
    subprocess.run(['bash',str(p),'--stage',str(root)],check=True)
    fonts=root/'opt/nostalgiabox/nostalgiabox/assets/fonts'
    from PIL import ImageFont
    from nostalgiabox.tv_fonts import RETRO
    for name in RETRO:
        prefix=name.replace(' ','')
        assert ImageFont.truetype(str(fonts/(prefix+'-Regular.ttf')),32).getname()[0]==name
        assert 'SIL OPEN FONT LICENSE Version 1.1' in (fonts/(prefix+'-OFL.txt')).read_text()
    private=root/'var/lib/nostalgiabox/fonts'
    assert private.is_dir() and not list(private.iterdir())
    assert private.stat().st_mode & 0o777 == 0o700
    env=root/'etc/nostalgiabox'
    assert not (env/'admin').exists() and (root/'usr/local/lib/nbxweb/web/maintenance.js').exists()
    subprocess.run([sys.executable,'-I','-c',f'import sys;sys.path.insert(0,{str(root/"usr/local/lib/nbxweb")!r}); import nbxweb,nbx_public,nbx_metadata;assert b"feature_" in nbxweb.panel()'],check=True)
    client='integrations/jeedom/NostalgiaBox.php'
    assert (root/'usr/local/lib/nbxweb'/client).read_bytes()==(BASE/client).read_bytes()
    units=root/'etc/systemd/system'
    assert (root/'usr/local/lib/nbxweb/nbx_net_admin.py').read_bytes() == (BASE/'nbx_net_admin.py').read_bytes()
    service=(units/'nbx-net-admin.service').read_text()
    assert 'RuntimeDirectoryMode=0700' in service and 'Restart=on-failure' in service
    sock=(units/'nbx-net-admin.socket').read_text()
    assert 'SocketGroup=nbxweb' in sock and 'SocketMode=0660' in sock
    wait=(units/'nbx-wait-wired.service').read_text()
    assert 'User=nbxweb\n' in wait and 'NoNewPrivileges=yes' in wait
    assert 'ExecStart=/usr/bin/python3 -I -B /usr/local/lib/nbxweb/nbx_network.py --wait-wired' in wait
    assert 'TimeoutStartSec=22s' in wait and 'WantedBy=' not in wait
    assert 'NBX_NETWORK_WAIT=1' not in (env/'studio.env').read_text()
    for unit in ('nostalgiabox','nbxweb'):
        text=(units/(unit+'.service')).read_text()
        assert 'After=multi-user.target' not in text and 'NoNewPrivileges=yes' in text and 'User=root' not in text
    assert 'After=network-online.target' in (units/'nbxweb.service').read_text()
    assert 'StateDirectory=nbxweb-studio\nStateDirectoryMode=0700' in (units/'nbxweb.service').read_text()
    media=root/'srv/nostalgiabox/media'
    assert (media/'Videos').is_dir()
    path=env/'config.yaml'
    path.write_text(path.read_text().replace('/srv/nostalgiabox/media',str(media)))
    monkeypatch.setenv('NBX_MEDIA_ROOT',str(media));monkeypatch.setenv('NBX_STATE',str(tmp_path/'state'))
    cfg=load_config(path)
    assert not cfg.power_off_on_min_volume and cfg.tune_in=='resume'
    app=TVApp.from_config(cfg,player=MockPlayer(),input_manager=InputManager([]))
    app.start()
    try:
        assert app.local.request('studio',{})[0]==200 and app.lineup.current.is_empty
    finally:app.shutdown()
    previous=path.read_bytes()
    assert subprocess.run(['bash',str(p),'--stage',str(root)]).returncode!=0
    assert path.read_bytes()==previous

def test_update_ready_option_refuses_dirty_source(tmp_path):
    p=BASE/'scripts/install-studio.sh'
    import shutil
    if not shutil.which('git'):
        return
    clone=tmp_path/'local'
    subprocess.run(['git','init','-q',str(clone)],check=True)
    (clone/'scripts').mkdir()
    shutil.copyfile(p,clone/'scripts'/p.name)
    cp=subprocess.run(['bash',str(clone/'scripts'/p.name),'--git-check'],capture_output=True,text=True)
    assert cp.returncode!=0 and 'Git' in cp.stderr


def test_display_profiles():
    import nostalgiabox.player as p
    assert hasattr(p,'display_options')
    assert p.display_options('auto')=={} and p.display_options('headless')['vo']=='null'
    assert p.display_options('drm')['gpu_context']=='drm'
    assert p.display_options('software')['hwdec']=='no'

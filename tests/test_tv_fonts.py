"""Exercise the full font choice, including the renderer, not just its menu."""
import base64
import io
from pathlib import Path

import pytest
from PIL import Image

from tests.test_studio import setup_studio, edit


FONTS = Path(__file__).resolve().parents[1] / 'nostalgiabox/assets/fonts'
RETRO = (
    'Press Start 2P', 'Silkscreen', 'Rubik Mono One', 'Monoton', 'Pacifico', 'Bungee Shade',
    'Jersey 10', 'Tiny5', 'Share Tech Mono', 'Audiowide', 'Faster One',
    'Lobster', 'Modak', 'Bungee Inline', 'Bungee Outline',
)


def test_retro_selection_survives_restart_and_has_its_own_bitmap(tmp_path, monkeypatch):
    app, player, _ = setup_studio(tmp_path, monkeypatch)
    import nbxweb

    panel = nbxweb.panel().decode().replace('" +\n    "', '')
    samples = set()
    for name in RETRO:
        body = edit(app)
        body['options']['ui_font'] = name
        assert app.local.request('update', body)[0] == 200, name
        app.overlay.show_channel_bug(5, 'Horizons')
        assert rf'\fn{name}\b0' in player.overlays[1]
        view = app.local.studio.view()
        assert name in view['fonts']
        assert not view['font_samples']  # don't resend built-in previews with every refresh
        marker = f'"{name}": "data:image/webp;base64,'
        assert marker in panel
        encoded = panel.split(marker, 1)[1].split('"', 1)[0]
        image = Image.open(io.BytesIO(base64.b64decode(encoded)))
        assert image.size == (1280, 720)
        for box in [(216, 0, 1064, 250), (0, 510, 700, 620), (500, 300, 780, 450)]:
            assert image.crop(box).getbbox()
        samples.add(image.tobytes())
    assert len(samples) == len(RETRO)
    app.shutdown()
    app, player, _ = setup_studio(tmp_path, monkeypatch)
    try:
        assert edit(app)['options']['ui_font'] == RETRO[-1]
        app.overlay.show_volume(40, False)
        assert rf'\fn{RETRO[-1]}\b0' in player.overlays[2]
    finally:
        app.shutdown()


def test_libmpv_really_resolves_bundled_fonts(tmp_path, monkeypatch):
    pytest.importorskip('mpv')
    from nostalgiabox.config import UiConfig
    from nostalgiabox.overlay import _channel_bug_ass
    from nostalgiabox.player import MpvPlayer

    monkeypatch.setenv('HOME', str(tmp_path))
    monkeypatch.setenv('XDG_CONFIG_HOME', str(tmp_path / 'config'))
    monkeypatch.setenv('NBX_DISPLAY', 'headless')
    player = MpvPlayer(fonts_dir=FONTS)
    try:
        def bounds(family):
            ass = _channel_bug_ass(5, 'Horizons', UiConfig(font=family, glow=False))
            box = player._mpv.command('osd-overlay', id=11, format='ass-events',
                                      data=ass, res_x=1280, res_y=720,
                                      compute_bounds=True, hidden=True)
            assert 160 <= box['x0'] < box['x1'] <= 1120
            return tuple(box.values())

        fallback = bounds('Not a real typeface')
        faces = {bounds(name) for name in ('VT323', *RETRO)}
        assert fallback not in faces and len(faces) == len(RETRO) + 1
    finally:
        player.close()


def test_catalog_omits_missing_bundled_and_system_fonts(tmp_path, monkeypatch):
    from nostalgiabox import tv_fonts

    monkeypatch.setattr(tv_fonts, 'ASSETS', tmp_path)
    monkeypatch.setattr(tv_fonts, 'DEJAVU', tmp_path)
    vt = 'VT323-Regular.ttf'
    (tmp_path / vt).write_bytes((FONTS / vt).read_bytes())
    names, _ = tv_fonts.catalog({})
    assert list(names) == ['VT323']


def test_font_picker_has_no_install_prompts_in_either_language():
    import nbxweb

    panel = nbxweb.panel().decode()
    assert 'L’aperçu fonctionne hors ligne avec les polices disponibles sur le lecteur.' in panel
    assert 'The preview works offline with fonts available on the player.' in panel
    for obsolete in ('missing_fonts', 'À installer sur le lecteur', 'Install on the player',
                     'polices grisées', 'For unavailable fonts', 'TTF ou OTF', 'TTF or OTF'):
        assert obsolete not in panel


def test_two_vonique_styles_have_distinct_menu_labels():
    from nostalgiabox.tv_fonts import OPTIONAL
    assert OPTIONAL['Vonique64'] != OPTIONAL['Vonique 64']


def test_local_faces_use_verified_names_not_filenames_and_never_export_files(tmp_path, monkeypatch):
    from nostalgiabox import tv_fonts

    folder = tmp_path / 'state/fonts'
    folder.mkdir(parents=True)
    licensed = folder / 'user face.TTF'
    # Exercise the private font path with a real, redistributable fixture.
    licensed.write_bytes((FONTS / 'Silkscreen-Regular.ttf').read_bytes())
    (folder / 'ARCADE_N.TTF').write_bytes((FONTS / 'VT323-Regular.ttf').read_bytes())
    (folder / 'Prisma.otf').write_bytes(b'broken')
    (folder / 'link.ttf').symlink_to(FONTS / 'PressStart2P-Regular.ttf')
    assert hasattr(tv_fonts, 'OPTIONAL')
    expected = {'Arcade Normal', 'Arcade Interlaced', 'Arcade Rounded', 'Arcade Classic',
                'ArcadeClassic', 'VCR OSD Mono', 'Bayshore', 'lazer84', 'TeleVision',
                'Cooper Black', 'Alba', 'Vonique 64', 'Vonique64', 'Boogie Nights Shadow', 'Boogie Nights ShadowNF', 'Prisma'}
    assert expected <= tv_fonts.OPTIONAL.keys()
    monkeypatch.setattr(tv_fonts, 'RETRO', tuple(n for n in RETRO if n not in ('Silkscreen', 'Press Start 2P')))
    for name in ('Silkscreen', 'Press Start 2P'):
        monkeypatch.setitem(tv_fonts.OPTIONAL, name, name)
    app, _, _ = setup_studio(tmp_path, monkeypatch)
    view = app.local.studio.view()
    assert 'missing_fonts' not in view
    assert not expected.intersection(view['fonts'])
    assert 'Press Start 2P' not in view['fonts']
    assert view['font_samples']['Silkscreen'].startswith('data:image/png;base64,')
    assert 'user face' not in str(view) and str(tmp_path) not in str(view)
    body = edit(app)
    body['options']['ui_font'] = 'Arcade Normal'
    assert app.local.request('update', body)[0] == 400
    body['options']['ui_font'] = 'Silkscreen'
    body['channels'][0]['name'] = 'TEST'
    assert app.local.request('update', body)[0] == 200
    assert 'font_samples' not in app.local.settings.read_text()
    app.shutdown()
    licensed.unlink()
    app, _, _ = setup_studio(tmp_path, monkeypatch)
    try:
        assert edit(app)['options']['ui_font'] == 'VT323'
        assert edit(app)['channels'][0]['name'] == 'TEST'
    finally:
        app.shutdown()

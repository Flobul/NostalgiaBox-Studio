"""Synthetic TV input and off-screen renders. No hardware or real media."""
from dataclasses import replace
from types import SimpleNamespace

import pytest

from nostalgiabox import tv_osd
from tests import test_television
from tests.test_pairing import tv  # noqa: F401 - synthetic remote fixture


LANGS = ("fr", "en", "de", "es", "it", "nl", "pt")


@pytest.fixture
def box(monkeypatch):
    monkeypatch.delenv("NBX_UI_LOCALE", raising=False)
    tv = test_television.TVTest()
    tv.setUp()
    tv.local.features = dict(art_guide=True, live_guide=True, episode_browser=True,
                             now_next=True, crt_remote=True, bedtime=True)
    tv.local.studio.options["language"] = "en"
    try:
        yield tv
    finally:
        tv.doCleanups()


@pytest.mark.parametrize("lang,guide,live,episodes,back,empty", [
    ("fr", "Guide TV", "À l’antenne", "Épisodes", "Retour", "Aucun épisode"),
    ("en", "TV Guide", "On air", "Episodes", "Back", "No episodes"),
    ("de", "TV-Programm", "Jetzt im TV", "Folgen", "Zurück", "Keine Folgen"),
    ("es", "Guía de TV", "En emisión", "Episodios", "Atrás", "Sin episodios"),
    ("it", "Guida TV", "In onda", "Episodi", "Indietro", "Nessun episodio"),
    ("nl", "Tv-gids", "Nu op tv", "Afleveringen", "Terug", "Geen afleveringen"),
    ("pt", "Guia de TV", "No ar", "Episódios", "Voltar", "Sem episódios"),
])
def test_menu_language_in_ass_and_bitmap(box, monkeypatch, lang, guide, live, episodes, back, empty):
    draw = pytest.importorskip("PIL.ImageDraw").ImageDraw
    from nostalgiabox import tv_art

    seen = []
    paint = draw.text

    def record(self, xy, text, *args, **kwargs):
        seen.append(text)
        return paint(self, xy, text, *args, **kwargs)

    monkeypatch.setattr(draw, "text", record)
    monkeypatch.setenv("NBX_UI_LOCALE", lang.upper() + "_XX.UTF-8")
    for key, title in (("GUIDE", guide), ("LIVE_GUIDE", live), ("BROWSE", episodes + " · Série 1")):
        seen.clear()
        box.key(key)
        page = box.tv.page
        assert page.heading == title and back in page.keys
        assert title in box.screen() and back in box.screen() and "Série 1" in box.screen()
        assert tv_art.render_page(page).size == (1280, 720)
        assert title in seen and " ".join(page.keys.split()) in seen
    page = replace(page, items=(), total=0)
    assert empty in tv_osd.ass_page(page)
    tv_art.render_page(page)
    assert empty in seen
    assert box.local.studio.options["language"] == "en"


def test_default_and_legacy_pages(box, monkeypatch):
    for lang in (None, "xx", "", "fraud", "english"):
        if lang is not None:
            monkeypatch.setenv("NBX_UI_LOCALE", lang)
        box.key("GUIDE")
        assert box.tv.page.heading == "Guide TV"
        box.key("BACK")
    monkeypatch.setenv("NBX_UI_LOCALE", "de-AT")
    box.key("GUIDE")
    page = box.tv.page
    monkeypatch.setenv("NBX_UI_LOCALE", "en")
    assert "Zurück" in tv_osd.ass_page(page)
    assert "Back" in tv_osd.Page("art_guide", "Guide", (), 0, 0, True, True).keys
    assert "Retour" in tv_osd.Page("art_guide", "Guide", (), 0, 0, english=False).keys


@pytest.mark.parametrize("lang,now,next_label,standby,mute,picture,missing", [
    ("fr", "EN COURS", "À SUIVRE", "VEILLE", "Muet", "IMAGE", "CHAÎNE INCONNUE"),
    ("en", "NOW", "NEXT", "STANDBY", "Mute", "PICTURE", "NO CHANNEL"),
    ("de", "JETZT", "DANACH", "STANDBY", "Stumm", "BILD", "SENDER UNBEKANNT"),
    ("es", "AHORA", "DESPUÉS", "REPOSO", "Silencio", "IMAGEN", "CANAL DESCONOCIDO"),
    ("it", "ORA", "A SEGUIRE", "STANDBY", "Muto", "IMMAGINE", "CANALE SCONOSCIUTO"),
    ("nl", "NU", "HIERNA", "STAND-BY", "Gedempt", "BEELD", "ONBEKENDE ZENDER"),
    ("pt", "AGORA", "A SEGUIR", "EM ESPERA", "Sem som", "IMAGEM", "CANAL DESCONHECIDO"),
])
def test_tv_notices(box, tmp_path, monkeypatch, lang, now, next_label, standby, mute, picture, missing):
    from tests.test_app import build_app

    monkeypatch.setenv("NBX_UI_LOCALE", lang)
    box.tv.zap()
    assert now in box.screen() and next_label in box.screen()
    box.key("BEDTIME")
    assert standby in box.screen() and "15 min" in box.screen()
    box.step(600)
    assert "5 min" in box.screen()
    box.setup_crt()
    box.key("CRT")
    assert picture in box.screen()
    app, player, _ = build_app(tmp_path)
    app.start()
    try:
        app.overlay.show_volume(10, True)
        assert mute in player.overlays[2]
        app.overlay.show_standby()
        assert standby in player.overlays[3]
        assert not app.select_channel_number(99)
        assert missing in player.overlays[4] and "99" in player.overlays[4]
    finally:
        app.shutdown()


@pytest.mark.parametrize("lang,remote,cancel,shutdown", [
    ("fr", "Télécommande", "Annuler", "ÉTEINDRE ?"),
    ("en", "Remote control", "Cancel", "POWER OFF?"),
    ("de", "Fernbedienung", "Abbrechen", "ABSCHALTEN?"),
    ("es", "Mando a distancia", "Cancelar", "¿APAGAR?"),
    ("it", "Telecomando", "Annulla", "SPEGNERE?"),
    ("nl", "Afstandsbediening", "Annuleren", "UITZETTEN?"),
    ("pt", "Comando", "Cancelar", "DESLIGAR?"),
])
def test_local_pairing_and_power_prompts(tv, monkeypatch, lang, remote, cancel, shutdown):
    monkeypatch.setenv("NBX_UI_LOCALE", lang)
    from nostalgiabox.tv_i18n import tr
    tv.press()
    assert remote in tv.screen() and "…" not in tv.screen()
    assert tv.screen().count(tr("mute_key", lang)) == 2  # tap to cancel, hold to confirm
    tv.press(103)
    tv.press()
    assert "> " + cancel in tv.screen() and "…" not in tv.screen()
    tv.press()
    assert not tv.screen()
    power = tv.local.ir_power
    monkeypatch.setattr(power, "request", lambda: pytest.fail("power request"))
    monkeypatch.setattr(type(power), "device", property(lambda _: tv.device))
    power.down = SimpleNamespace(when=tv.clock() - power.HOLD, device=tv.device)
    power.deadline = tv.clock() + 10
    power.tick(tv.clock())
    assert shutdown in tv.player.overlays[23]
    power.armed, power.down = power.down, None
    power.tick(tv.clock())
    prompt = tv.player.overlays[23]
    assert cancel.upper() in prompt and "10 s" in prompt and "POWER" in prompt and "…" not in prompt
    power.cancel()


def test_offline_studio_previews():
    import base64
    import io
    import json
    import nbxweb
    from PIL import Image
    from nostalgiabox import tv_fonts
    from nostalgiabox.tv_i18n import tr

    panel = nbxweb.panel().decode().replace('" +\n    "', '')
    data, _ = json.JSONDecoder().raw_decode(panel.split("const tvSamples = ", 1)[1])
    keys = {"art_guide", "art_guide_browse", "live_guide", "live_guide_browse", "episode_browser"}
    assert set(LANGS) <= data.keys()
    assert set(data["notices"]) == set(LANGS)
    assert set(data['pages']) == set(LANGS)
    styles = {f'{kind}_{size}_{mode}' for size in (4, 6)
              for kind, choices in [('art_guide', (0, 1)), ('mosaic', ('channel', 'program'))]
              for mode in choices}
    styles.update(f'teletext_{palette}_{large}' for palette in ('classic', 'amber') for large in (0, 1))
    for lang in LANGS:
        samples = data['pages'][lang]
        assert set(samples) == styles
        frames = set()
        for image_url in samples.values():
            image = Image.open(io.BytesIO(base64.b64decode(image_url.split(',')[1], validate=True)))
            assert image.format == 'WEBP' and image.size == (512, 288)
            frames.add(image.tobytes())
        assert len(frames) == len(styles)
    seen = set()
    for lang in LANGS:
        assert set(data[lang]) == keys
        for encoded in data[lang].values():
            image = Image.open(io.BytesIO(base64.b64decode(encoded.split(",")[1], validate=True)))
            assert image.format == "WEBP" and image.size == (512, 288)
            seen.add(image.tobytes())
        assert data["notices"][lang]["bedtime"][1][1] == tr("press_again", lang)
    assert len(seen) == len(keys) * len(LANGS)
    for name in tv_fonts.STANDARD + tv_fonts.RETRO:
        mask = Image.open(io.BytesIO(base64.b64decode(data[name].split(",")[1])))
        for area in [(0, 510, 700, 620), (0, 300, 490, 450), (790, 300, 1280, 450)]:
            assert mask.crop(area).getbbox(), name

def test_preview_notices_in_panel_language():
    import shutil
    import subprocess
    import nbxweb

    if not shutil.which("node"):
        pytest.skip("Requires Node.js")
    panel = nbxweb.panel().decode()
    samples = panel.split("const tvSamples = ", 1)[1].split(";\n", 1)[0]
    preview = panel[panel.index("let previewTick;"):panel.index("function playDisplay(")]
    js = "const tvSamples = " + samples + ";\n" + preview + """
      const assert = require('node:assert/strict');
      const view='display', t=s=>s, demoScene=()=>{}, printed=[];
      const canvas = {removeAttribute(){}, getContext(){return {
        save(){}, scale(){}, restore(){}, fillRect(){}, fillText(s){printed.push(s)}
      }}};
      for(const localeCode of ['fr','en','de','es','it','nl','pt']) {
        globalThis.locale=localeCode;
        for(const id of ['now_next','bedtime','crt_remote']) {
          printed.length=0;previewFeature(canvas,id);
          assert.deepEqual(printed,tvSamples.notices[locale][id].flat());
        }
      }
      // An old asset bundle has only the menu bitmaps, not the notices.
      delete tvSamples.notices;
      previewFeature(canvas,'now_next');
    """
    subprocess.run(["node"], input=js, text=True, check=True)

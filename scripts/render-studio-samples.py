"""Build Studio's offline examples with the production TV renderer and demo content.

Run from the root with Pillow and the same DejaVu fonts as the player:
python scripts/render-studio-samples.py [directory containing DejaVu*.ttf]
Only rendered pixels, not system fonts or private frames, are distributed.
"""
import base64
from dataclasses import replace
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from nostalgiabox import tv_art, tv_fonts
from nostalgiabox.tv_i18n import LANGUAGES, tr
from nostalgiabox.tv_osd import Page, Item, text_sheets


def encoded(image):
    out = io.BytesIO()
    image.save(out, format='WEBP', lossless=image.width==1280, quality=91, method=5)
    return 'data:image/webp;base64,' + base64.b64encode(out.getvalue()).decode('ascii')


def demo_tile(folder, index):
    # Synthetic channel art, matching the local browser fixture.
    colors = ('#247475', '#d67159', '#676cb2', '#a35738', '#24669a', '#688857')
    image = Image.new('RGB', (800, 450), colors[index])
    pen = ImageDraw.Draw(image)
    sun = 580 - 55 * index
    pen.ellipse((sun, 62, sun + 152, 214), fill='#ffe4a0')
    for layer, tone in enumerate(('#eeb176', '#214b52', '#172e42')):
        y, shift = 185 + layer * 75, index * 49 + layer * 74
        ridge = [(s * 74, y + (s * 103 + shift) % 104) for s in range(-1, 13)]
        pen.polygon([(-200, 480), *ridge, (1000, 480)], fill=tone)
    path = folder / f'{index}.png'
    image.save(path)
    return path


# Synthetic names only. The actual player never translates library metadata.
DEMO = {
    'fr': (('Horizons', 'Planètes', 'Voyages', 'Sur les rails', 'Océan', 'Nature'),
           ('Le départ', 'Tous à bord', 'La traversée', 'Train de nuit', 'Le rivage', 'La forêt'), 'Saison 1'),
    'en': (('Horizons', 'Planets', 'Voyages', 'On Rails', 'Ocean', 'Wildlife'),
           ('Departure', 'All aboard', 'The crossing', 'Night train', 'The shore', 'Deep forest'), 'Season 1'),
    'de': (('Horizonte', 'Planeten', 'Reisen', 'Auf Schienen', 'Ozean', 'Natur'),
           ('Die Abfahrt', 'Alle an Bord', 'Die Überfahrt', 'Nachtzug', 'Das Ufer', 'Der Wald'), 'Staffel 1'),
    'es': (('Horizontes', 'Planetas', 'Viajes', 'Sobre raíles', 'Océano', 'Naturaleza'),
           ('La partida', 'Todos a bordo', 'La travesía', 'Tren nocturno', 'La orilla', 'El bosque'), 'Temporada 1'),
    'it': (('Orizzonti', 'Pianeti', 'Viaggi', 'Sui binari', 'Oceano', 'Natura'),
           ('La partenza', 'Tutti a bordo', 'La traversata', 'Treno notturno', 'La riva', 'Il bosco'), 'Stagione 1'),
    'nl': (('Horizonten', 'Planeten', 'Reizen', 'Op het spoor', 'Oceaan', 'Natuur'),
           ('Het vertrek', 'Allemaal aan boord', 'De overtocht', 'Nachttrein', 'De oever', 'Het bos'), 'Seizoen 1'),
    'pt': (('Horizontes', 'Planetas', 'Viagens', 'Sobre carris', 'Oceano', 'Natureza'),
           ('A partida', 'Todos a bordo', 'A travessia', 'Comboio noturno', 'A margem', 'A floresta'), 'Temporada 1'),
}


# Keep the sample summary distinct from both the channel and the programme title.
SUMMARIES = {
    'fr': 'À l’aube, le premier train quitte la vallée. Au-delà du col, les voyageurs découvrent la mer.',
    'en': 'At dawn the first train leaves the valley. Beyond the pass, the passengers catch sight of the sea.',
    'de': 'Im Morgengrauen verlässt der erste Zug das Tal. Hinter dem Pass sehen die Reisenden das Meer.',
    'es': 'Al amanecer, el primer tren sale del valle. Al cruzar el puerto, los viajeros divisan el mar.',
    'it': 'All’alba il primo treno lascia la valle. Oltre il valico, i viaggiatori scorgono il mare.',
    'nl': 'Bij zonsopgang vertrekt de eerste trein uit het dal. Voorbij de bergpas zien de reizigers de zee.',
    'pt': 'Ao amanhecer, o primeiro comboio sai do vale. Depois da serra, os passageiros avistam o mar.',
}


def preview(page):
    return encoded(tv_art.render_page(page).resize((512, 288), Image.Resampling.LANCZOS))


def page_examples(lang, tiles):
    names, shows, _ = DEMO[lang]
    items = tuple(Item(i+1, name, shows[i], None, i == 0, poster=tiles[i],
                       following='' if i else shows[1], summary='' if i else SUMMARIES[lang],
                       progress=None if i else 42) for i, name in enumerate(names))
    for size in (4, 6):
        visible = items[:size]
        for summary in (0, 1):
            cards = visible if summary else (replace(items[0], summary=''), *visible[1:])
            page = Page('art_guide', tr('art_guide', lang), cards, 0, len(items), locale=lang, capacity=size)
            yield f'art_guide_{size}_{summary}', preview(page)
        for labels in ('channel', 'program'):
            page = Page('mosaic', tr('mosaic', lang), visible, 0, len(items), locale=lang,
                        capacity=size, labels=labels)
            yield f'mosaic_{size}_{labels}', preview(page)
    for large in (False, True):
        sheets = text_sheets(items[0], '', lang, large=large)
        for palette in ('classic', 'amber'):
            page = Page('teletext', tr('teletext', lang), items[:1], 0, len(items), locale=lang,
                        sheets=sheets, large=large, palette=palette)
            yield f'teletext_{palette}_{int(large)}', preview(page)


def notices(lang):
    shows = DEMO[lang][1]
    return {
        'now_next': [(tr('now', lang), shows[0]), (tr('next', lang), shows[1])],
        'bedtime': [(tr('standby', lang), tr('at_end', lang)), (tr('cancel', lang), tr('press_again', lang))],
        'crt_remote': [(tr('picture', lang), tr('soft_crt', lang))],
    }


def examples(lang, tiles):
    names, shows, season = DEMO[lang]
    for kind in ('art_guide', 'live_guide', 'episode_browser'):
        episodes = kind == 'episode_browser'
        title = tr(kind, lang) + (' · ' + names[0] if episodes else '')
        items = tuple(Item(i+1, shows[i] if episodes else names[i],
                           season if episodes else shows[i],
                           None, i == 0, poster=tiles[i], following=shows[1] if not i and not episodes else '',
                           progress=42 if not i and kind == 'art_guide' else None) for i in range(6))
        for browse in ([False] if episodes else [False, True]):
            page = Page(kind, title, items, 0, len(items), browse, locale=lang)
            yield kind + ('_browse' if browse else ''), preview(page)


def build(fonts):
    original = tv_art._font
    tv_art._font = lambda size, pixel=False: (original(size, True) if pixel else
        ImageFont.truetype(str(fonts / 'DejaVuSans-Bold.ttf'), size))
    try:
        with TemporaryDirectory() as folder:
            tiles = [demo_tile(Path(folder), i) for i in range(6)]
            assets = {lang: dict(examples(lang, tiles)) for lang in LANGUAGES}
            assets['pages'] = {lang: dict(page_examples(lang, tiles)) for lang in LANGUAGES}
    finally:
        tv_art._font = original
    assets['notices'] = {lang: notices(lang) for lang in LANGUAGES}
    for name in tv_fonts.STANDARD + tv_fonts.RETRO:
        path = tv_fonts.face_path(name, fonts)
        mask = tv_fonts.sample_mask(path, standard=name in tv_fonts.STANDARD, stroke=int(name == 'VT323'))
        assets[name] = encoded(mask.convert('RGBA'))
    return assets


if __name__ == '__main__':
    path = Path(sys.argv[1]) if len(sys.argv)>1 else Path('/usr/share/fonts/truetype/dejavu')
    data = json.dumps(build(path), indent=2)
    # Chunk long data URLs so the generated source remains readable in editors.
    import re
    data = re.sub(r'"(data:image/[^"]+)"', lambda m: ' +\n    '.join(
        json.dumps(m[1][i:i+100]) for i in range(0, len(m[1]), 100)), data)
    (ROOT / 'web/tv-samples.js').write_text('// Generated by scripts/render-studio-samples.py\nconst tvSamples = '+data+';\n', encoding='utf8')

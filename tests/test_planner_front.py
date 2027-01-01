"""Exercise the shipped schedule editor with synthetic local media only."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / 'web'
SOURCE = (WEB / 'template.html').read_text(encoding='utf-8')


def check(js):
    if not shutil.which('node'):
        pytest.skip('Requires Node.js')
    code = """
    const assert=require('node:assert/strict'), pad=n=>String(n).padStart(2,'0');
    const t=(s,args={})=>s.replace(/\\{(\\w+)\\}/g,(_,k)=>args[k]);
    const a='a'.repeat(20), b='b'.repeat(20), c='c'.repeat(20);
    const files=ch=>ch.number===0?[{id:a,title:'A'},{id:b,title:'B'}]:[{id:c,title:'C'}];
    const data={schedule:[]},draft={channels:[{number:0,name:'TV',selection:[]},
      {number:3,name:'Cinema',selection:[]}],options:{video_extensions:['mp4']}};
    const sun={time:'23:30',end:'00:30',days:[7],channel:0,episode:a};
    const mon={time:'00:00',days:[1],channel:3,episode:null};
    const valid=(...rows)=>{draft.schedule=rows;return validation()===''};
    """ + SOURCE[SOURCE.index('function validation()'):SOURCE.index('async function save(')] + js
    result = subprocess.run(['node'], input=code, text=True, capture_output=True, timeout=10)
    assert result.returncode == 0, result.stderr


def test_overnight_conflicts_exception_priority_and_bounds():
    check("""
    assert(!valid(sun,mon));
    assert(valid(sun,{...mon,time:'00:30'}));
    const special={...mon,date:'2027-01-04'};
    assert(valid(sun,special));
    assert(!valid({...sun,date:'2027-01-03'},special));
    assert(valid({...sun,date:'2027-01-10'},special));
    assert(valid(mon,special));
    assert(!valid(mon,{...mon}));
    assert(!valid({...mon,date:'2027-02-29'}));
    assert(!valid({...mon,date:'2027-01-05'}));
    assert(!valid({...sun,end:'23:30'}));
    assert(!valid({...mon,fill:true}));
    assert(!valid({...mon,overrun:'finish'}));
    assert(!valid({...mon,time:'24:00'}));
    assert(!valid({...mon,days:[1,1]}));
    assert(!valid({...sun,label:' '.repeat(2)}));
    assert(!valid({...sun,label:'a'.repeat(81)}));
    assert(!valid({...sun,episode:c}));
    assert(!valid({...sun,trailer:'file:///vid'}));
    assert(!valid({...sun,trailer:c}));
    assert(valid({...sun,overrun:'finish',fill:true,trailer:b,label:'Night'}));
    draft.channels[0].selection=[a];assert(!valid({...sun,trailer:b}));
    const many=Array.from({length:97},(_,i)=>({...mon,time:pad(Math.floor(i/60))+':'+pad(i%60)}));
    assert(!valid(...many));assert(valid(...many.slice(1)));
    """)


def test_unlock_with_missing_media_and_no_silent_override():
    check("""
    const special={...mon,date:'2027-01-04'};
    assert(!valid({...sun,locked:true},special));
    data.schedule=[{...sun,locked:true}];
    assert(!valid(sun,special));
    draft.channels[0].selection=[b];
    assert(valid({...sun}));
    assert(!valid({...sun,episode:c}));
    data.schedule=[];
    assert(!valid(sun));
    assert(!valid({...mon,date:'1969-12-29'}));
    """)


def test_saved_lock_requires_separate_unlock_even_after_channel_edits():
    check("""
    data.schedule=[{...sun,locked:true}];
    assert(!valid());assert(!valid({...sun,channel:3,episode:null}));
    assert(!valid({...sun,time:'23:00'}));
    assert(valid({...sun,locked:true}));assert(valid({...sun}));
    """)


@pytest.fixture(scope='module')
def browser():
    runtime = pytest.importorskip('playwright.sync_api')
    with runtime.sync_playwright() as pw:
        exe = os.environ.get('CHROME')
        if not exe and not Path(pw.chromium.executable_path).exists():
            pytest.skip('Set CHROME to a local Chromium executable')
        b = pw.chromium.launch(headless=True, executable_path=exe)
        yield b
        b.close()


@pytest.fixture
def page(browser):
    import nbxweb
    assert Path(nbxweb.__file__).resolve().parent == ROOT
    html = nbxweb.panel().decode()
    # Install only the initial editor data, before login. No HTTP, storage or API.
    old = next(s for s in re.findall(r'<script>(.*?)</script>', html, re.S) if 'function drawTimes(' in s)
    boot = """
      window.loadRows=(schedule=[])=>{
        data={revision:1,channels:[{name:'TV',folder:'TV',selection:[],number:0}],
          options:{video_extensions:['mp4']},schedule,library:{TV:['A','B','C'].map((title,i)=>({title,id:'abc'[i].repeat(20)}))}};
        draft=clone(data);view='schedule';dirty=false;
        $('entry').hidden=true;for(const id of ['console','editor','schedule'])$(id).hidden=false;
        drawPrograms();
      };
      window.rows=()=>draft.schedule;window.saved=()=>data.schedule;loadRows();
    """
    new = old.replace("if(location.protocol==='https:')connect('session');else localOnly();", boot)

    def digest(script):
        return base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()

    p = browser.new_page(locale='fr-FR', offline=True, has_touch=True)
    p.set_default_timeout(2000)
    errors = []
    p.on('pageerror', lambda e: errors.append(str(e)))
    p.on('request', lambda r: errors.append(r.url))
    p.set_content(html.replace(old, new).replace(digest(old), digest(new)))
    assert not errors
    yield p
    p.close()
    assert not errors


def test_legacy_controls_optional_fields_and_locked_rows(page):
    page.click('#newTime')
    page.locator('.slot button', has_text='Week-end').click()
    page.locator('.slot input[type=time]').fill('10:30')
    page.select_option('.pickEpisode', index=1)
    row = dict(time='10:30', days=[6, 7], channel=0, episode='a' * 20)
    assert page.evaluate('rows()') == [row]
    assert page.locator('.planLimit').count() == 1
    page.check('.planLimit')
    page.fill('.planEnd', '00:20')
    page.select_option('.planOverrun', 'finish')
    page.check('.planFill')
    page.fill('.planDate', '2027-01-04')
    page.fill('.planLabel', '<b>Encore</b>')
    page.select_option('.planTrailer', 'b' * 20)
    row.update(end='00:20', overrun='finish', fill=True, date='2027-01-04', days=[1],
               label='<b>Encore</b>', trailer='b' * 20)
    assert page.evaluate('rows()') == [row]
    assert page.evaluate('saved()') == []
    assert page.locator('.pickdays button:enabled').count() == 0
    page.uncheck('.planLimit')
    assert not {'end', 'overrun', 'fill'} & page.evaluate('rows()[0]').keys()
    page.check('.planLock')
    assert page.locator('.slot .danger').is_disabled()
    page.evaluate('loadRows(rows())')
    page.uncheck('.planLock')
    assert page.locator('.planLabel').is_disabled()
    assert 'locked' not in page.evaluate('rows()[0]')
    page.evaluate('loadRows(rows())')
    assert page.locator('.planLabel').is_enabled()


def test_resolved_week_and_non_destructive_move():
    check("""
    const p=tvPlanner, first=p.date('2027-01-04');
    const once={...mon,date:'2027-01-04'};
    assert.equal(typeof p.window,'function');
    assert.deepEqual(p.window([sun,once],first-1,2).map(x=>x.r),[once]);
    assert.deepEqual(p.window([sun,once],first-1,1),[]);
    assert.deepEqual(p.window([mon,{...sun,date:'2027-01-03'}],first,1),[]);
    const series={...sun,days:[2,7],trailer:b,fill:true};
    const split=p.move([series],0,7,3,'22:45');
    assert.deepEqual(series.days,[2,7]);assert.deepEqual(split[0].days,[2]);
    assert.deepEqual(split[1],{...series,days:[3],time:'22:45',end:'23:45'});
    const moved=p.move([once],0,1,7,'11:25');
    assert.deepEqual(moved,[{...once,date:'2027-01-10',time:'11:25',days:[7]}]);
    assert(!p.move([{...series,locked:true}],0,2,7,'11:25'));
    assert(!p.move([series],0,2,7,'23:35'));
    """)


def test_week_drag_tap_keyboard_and_responsive_layout(page):
    page.evaluate("loadRows([{time:'10:15',end:'11:30',channel:0,episode:null,days:[1,3],label:'X'.repeat(80)}])")
    assert page.locator('.planDay').count() == 7
    for width in (360, 820, 1220):
        page.set_viewport_size(dict(width=width, height=920))
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert page.evaluate("document.querySelector('#schedule').scrollWidth <= document.querySelector('#schedule').clientWidth")
    page.drag_and_drop('[data-day="1"] .planEvent', '[data-day="2"] [data-hour="15"]')
    assert page.evaluate('rows().map(x=>[x.days,x.time,x.end])') == [[[3], '10:15', '11:30'], [[2], '15:00', '16:15']]
    page.tap('[data-day="2"] .planEvent')
    page.select_option('#planMoveDay', '3')
    page.fill('#planMoveTime', '10:20')
    page.press('#planMove', 'Enter')
    assert page.evaluate('rows()[1].days') == [2]
    assert page.locator('#planMoveError').inner_text()
    page.fill('#planMoveTime', '23:45')
    page.press('#planMove', 'Enter')
    assert page.evaluate('rows()[1].end') == '01:00'
    assert page.evaluate('rows()[1].days') == [3]
    assert len(page.evaluate('saved()')) == 1


def test_copy_of_resolved_day_and_week_is_previewed_before_append(page):
    page.evaluate("""loadRows([
      {time:'18:00',days:[1,2],channel:0,episode:null},
      {date:'2027-01-04',time:'18:00',end:'19:20',days:[1],channel:0,episode:'a'.repeat(20),fill:true}
    ])""")
    assert page.locator('#planTools').count() == 1
    page.click('#planTools summary')
    page.select_option('#planMode', 'copyDay')
    page.fill('#planFrom', '2027-01-04')
    page.fill('#planTo', '2027-01-11')
    page.click('#planPreview')
    assert page.locator('.planProposed').count() == 1
    assert '2027-01-11' in page.inner_text('#planPreviewBox')
    assert 'Récurrences remplacées' in page.inner_text('#planPreviewBox')
    assert page.evaluate('JSON.stringify(rows())===JSON.stringify(saved())')
    page.select_option('#planMode', 'copyWeek')
    assert page.locator('#planApply').count() == 0
    page.click('#planPreview')
    assert page.locator('.planProposed').count() == 2
    page.click('#planApply')
    rows = page.evaluate('rows()')
    assert rows[2] == dict(rows[1], date='2027-01-11')
    assert rows[3] == dict(rows[0], days=[2], date='2027-01-12')
    page.click('#planPreview')
    assert page.locator('#planApply').count() == 0
    assert 'chevauchent' in page.inner_text('#planPreviewBox')
    assert page.evaluate('rows()') == rows
    assert len(page.evaluate('saved()')) == 2


def test_generator_calendar_selection_and_limits():
    check("""
    const p=tvPlanner, n=p.date('2028-02-28'), chosen=[{channel:0,episode:b},{channel:0,episode:a}];
    const make=(mode,until=n+2,picks=chosen)=>p.generate(mode,n,until,'23:45',30,picks,[0,3],96);
    assert.equal(typeof p.generate,'function');
    const auto=make('week',NaN,[]);
    assert.deepEqual(auto.map(r=>r.channel),[0,3,0,3,0,3,0]);
    assert.equal(auto[1].date,'2028-02-29');assert.equal(auto[1].days[0],2);
    assert.deepEqual(make('holiday').map(r=>r.episode),[b,a,b]);
    assert.deepEqual(make('season').map(r=>r.date),['2028-02-28','2028-02-29','2028-03-01']);
    assert.equal(typeof make('season',n,[]),'string');
    assert.equal(typeof make('holiday',n-1),'string');
    assert.equal(typeof make('holiday',n+999999),'string');
    const theme=make('theme');assert.deepEqual(theme.map(r=>r.episode),[b,a]);
    assert.equal(theme[1].time,'00:15');assert.equal(theme[1].date,'2028-02-29');
    assert.deepEqual(make('marathon').map(r=>r.episode),[a,b]);
    assert.equal(typeof p.generate('week',n,n,'10:00',30,[],[0],6),'string');
    assert.equal(typeof p.generate('week',n,n,'10:00',1440,[],[0],96),'string');
    """)


def test_season_preview_edits_and_cancellation(page):
    page.set_viewport_size(dict(width=360, height=800))
    page.click('#planTools summary')
    assert page.locator('#planMode option[value=season]').count() == 1
    page.select_option('#planMode', 'season')
    page.fill('#planFrom', '2027-12-24')
    page.fill('#planUntil', '2027-12-26')
    page.fill('#planStart', '18:30')
    page.fill('#planDuration', '45')
    page.locator('.planChoice').nth(1).check()
    page.locator('.planChoice').first.check()
    page.click('#planPreview')
    assert page.locator('.planProposed').count() == 3
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.fill('#planDuration', '55')
    assert page.locator('#planApply').count() == 0
    assert not page.evaluate('rows().length')
    page.click('#planPreview')
    page.click('#planApply')
    assert page.evaluate('rows().map(x=>x.episode[0])') == ['b', 'a', 'b']
    assert page.evaluate('rows()[0].end') == '19:25'
    assert not page.evaluate('saved().length')


def test_planner_locales_are_complete():
    sections = [SOURCE[SOURCE.index(a):SOURCE.index(b)] for a, b in (
        ('function validation()', 'async function save('), ('function drawTimes(', 'function facts('))]
    keys = set(re.findall(r"\bt\('([^'\n]*)'", '\n'.join(sections)))
    for language in ('de', 'en', 'es', 'it', 'nl', 'pt'):
        catalog = json.loads((WEB / f'studio.{language}.json').read_text(encoding='utf-8'))
        missing = sorted(key for key in keys if not catalog.get(key, '').strip())
        assert not missing, f'{language}: {missing}'

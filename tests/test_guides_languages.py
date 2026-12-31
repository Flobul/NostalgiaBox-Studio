from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]

def test_localised_guides_keep_commands_images_and_links():
    for lang in ('de','en','es','it','nl','pt'):
        for stem in ('GUIDE','INSTALLATION','INTEGRATIONS','MIGRATION','MAINTENANCE','README'):
            folder = ROOT if stem == 'README' else ROOT / 'docs'
            fr = (folder / (stem + '.md')).read_text().split('## Documentation historique')[0]
            text = (folder / (stem + '.' + lang + '.md')).read_text()
            assert f']({stem}.{lang}.md)' in fr
            assert text != fr and not re.search(r'(?<!\d)91\d\d(?!\d)|<unk>|[\u4e00-\u9fff]|\[truncated\]',text)
            for pattern in (r'```[\s\S]*?```',r'`[^`\n]+`',r'!\[[^\]]+\]\(([^)]+)\)',r'^#{1,4} ',r'^\|',r'https?://[^\s)>`]+'):
                assert sorted(re.findall(pattern,fr,re.M))==sorted(re.findall(pattern,text,re.M)), (stem,lang,pattern)
            for target in re.findall(r'\]\(([^)]+)\)',text):
                if '://' not in target:
                    assert (folder / target.split('#')[0]).exists(),target
            assert 'GUIDE.'+lang+'.md' in text or stem=='GUIDE'

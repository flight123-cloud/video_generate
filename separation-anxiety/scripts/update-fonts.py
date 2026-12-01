"""Download Google Fonts subset to exactly the characters used in src/*.tsx.

Re-run after changing any on-screen Chinese text:  python3 scripts/update-fonts.py
"""
import glob
import re
import urllib.parse
import urllib.request

text = ''.join(open(f, encoding='utf-8').read() for f in glob.glob('src/*.tsx'))
chars = ''.join(sorted({c for c in text if ord(c) > 127})) + '0123456789:·…“”，。！？（）—→abcdefghijklmnopqrstuvwxyz'
ua = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36'
for fam, w, out in [
    ('ZCOOL KuaiLe', '400', 'zcool.woff2'),
    ('Noto Sans SC', '400', 'noto400.woff2'),
    ('Noto Sans SC', '700', 'noto700.woff2'),
]:
    url = 'https://fonts.googleapis.com/css2?family=' + urllib.parse.quote(f'{fam}:wght@{w}') + '&text=' + urllib.parse.quote(chars)
    css = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': ua})).read().decode()
    (font_url,) = re.findall(r'url\((https[^)]+)\)', css)
    data = urllib.request.urlopen(font_url).read()
    open('public/fonts/' + out, 'wb').write(data)
    print(out, len(data), 'bytes')

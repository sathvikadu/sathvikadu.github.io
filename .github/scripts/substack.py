"""Fetch the Substack RSS feed named in substack.txt and write posts.json for the website."""
import json, re, urllib.request, xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

url = open('substack.txt').read().strip().rstrip('/') if __import__('os').path.exists('substack.txt') else ''
out = {'url': url, 'posts': []}
if url:
    req = urllib.request.Request(url + '/feed', headers={'User-Agent': 'Mozilla/5.0 (website feed sync)'})
    xml = urllib.request.urlopen(req, timeout=30).read()
    root = ET.fromstring(xml)
    ns = {'content': 'http://purl.org/rss/1.0/modules/content/'}
    for it in root.iter('item'):
        def t(tag):
            e = it.find(tag, ns)
            return (e.text or '').strip() if e is not None else ''
        enc = it.find('enclosure')
        img = enc.get('url') if enc is not None and (enc.get('type') or '').startswith('image') else ''
        if not img:
            m = re.search(r'<img[^>]+src="(https://[^"]+)"', t('content:encoded'))
            img = m.group(1) if m else ''
        try:
            date = parsedate_to_datetime(t('pubDate')).isoformat()
        except Exception:
            date = ''
        out['posts'].append({'title': t('title'), 'subtitle': t('description'), 'link': t('link'),
                             'date': date, 'image': img, 'html': t('content:encoded')})
with open('posts.json', 'w') as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print(f"{len(out['posts'])} posts from {url or '(no Substack set)'}")

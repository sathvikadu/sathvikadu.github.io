"""Fetch the Substack feed named in substack.txt and write posts.json for the website.

Substack sometimes blocks requests from GitHub's servers, so this tries the feed directly
first and then a public RSS-to-JSON service. If both fail, the existing posts are kept."""
import json, os, re, sys, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36',
      'Accept': 'application/rss+xml, application/xml, text/xml, */*'}
url = open('substack.txt').read().strip().rstrip('/') if os.path.exists('substack.txt') else ''
try:
    old = json.load(open('posts.json'))
except Exception:
    old = {'url': '', 'posts': []}

def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30).read()

def first_img(html):
    m = re.search(r'<img[^>]+src="(https://[^"]+)"', html or '')
    return m.group(1) if m else ''

def iso(d):
    try:
        return parsedate_to_datetime(d).isoformat()
    except Exception:
        return d or ''

def from_rss(xml):
    ns = {'content': 'http://purl.org/rss/1.0/modules/content/'}
    posts = []
    for it in ET.fromstring(xml).iter('item'):
        t = lambda tag: ((it.find(tag, ns).text or '').strip() if it.find(tag, ns) is not None else '')
        enc = it.find('enclosure')
        img = enc.get('url') if enc is not None and (enc.get('type') or '').startswith('image') else first_img(t('content:encoded'))
        posts.append({'title': t('title'), 'subtitle': t('description'), 'link': t('link'), 'date': iso(t('pubDate')), 'image': img, 'html': t('content:encoded')})
    return posts

def from_rss2json(data):
    d = json.loads(data)
    if d.get('status') != 'ok':
        raise ValueError(d.get('message', 'rss2json error'))
    return [{'title': i.get('title', ''), 'subtitle': re.sub('<[^>]+>', '', i.get('description', ''))[:300], 'link': i.get('link', ''),
             'date': (i.get('pubDate', '') or '').replace(' ', 'T'), 'image': (i.get('enclosure') or {}).get('link') or i.get('thumbnail') or first_img(i.get('content', '')),
             'html': i.get('content', '')} for i in d.get('items', [])]

posts, ok = old.get('posts', []), not url
if url:
    for name, fn in (('direct feed', lambda: from_rss(get(url + '/feed'))),
                     ('rss2json', lambda: from_rss2json(get('https://api.rss2json.com/v1/api.json?rss_url=' + urllib.parse.quote(url + '/feed', safe=''))))):
        try:
            posts = fn(); ok = True; print(f'{name}: {len(posts)} posts'); break
        except Exception as e:
            print(f'{name} failed: {e}', file=sys.stderr)
json.dump({'url': url, 'posts': posts}, open('posts.json', 'w'), ensure_ascii=False, indent=1)
print('posts.json written' + ('' if ok else ' (kept previous posts; feed unreachable this run)'))

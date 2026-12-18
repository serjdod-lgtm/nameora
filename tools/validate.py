#!/usr/bin/env python3
"""Dependency-free validation for the static Nameora project."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
from xml.etree import ElementTree
import json,re,unicodedata,sys
ROOT=Path(__file__).resolve().parent.parent
LANGS=['en','de','es','fr','it','uk']
EXPECTED_NAMES=800
EXPECTED_MAIN_PAGES=16
MIN_SOURCE_COVERAGE=58.0
class PageParser(HTMLParser):
    def __init__(self): super().__init__(); self.links=[]; self.assets=[]; self.keys=[]; self.titles=[]; self.h1=0; self.descriptions=[]; self.canonicals=[]; self.og=[]; self.og_urls=[]; self.hreflangs=[]; self.robots=[]; self.html_lang=[]; self.in_title=False
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='h1': self.h1+=1
        if tag=='html': self.html_lang.append(a.get('lang',''))
        if tag=='title': self.in_title=True
        if tag=='a' and a.get('href'): self.links.append(a['href'])
        if tag in ['script','img','link']:
            value=a.get('src') or a.get('href')
            if value: self.assets.append(value)
        for k,v in a.items():
            if k.startswith('data-i18n') and k!='data-i18n-aria' and v: self.keys.append(v)
            if k in ['data-i18n-aria','data-i18n-title','data-i18n-placeholder'] and v: self.keys.append(v)
        if tag=='meta' and a.get('name')=='description': self.descriptions.append(a.get('content',''))
        if tag=='link' and a.get('rel')=='canonical': self.canonicals.append(a.get('href',''))
        if tag=='link' and a.get('rel')=='alternate': self.hreflangs.append((a.get('hreflang',''),a.get('href','')))
        if tag=='meta' and a.get('name')=='robots': self.robots.append(a.get('content',''))
        if tag=='meta' and a.get('property','').startswith('og:'): self.og.append(a.get('property'))
        if tag=='meta' and a.get('property')=='og:url': self.og_urls.append(a.get('content',''))
    def handle_endtag(self,tag):
        if tag=='title': self.in_title=False
    def handle_data(self,data):
        if self.in_title: self.titles.append(data)

def normalize(s): return ''.join(c for c in unicodedata.normalize('NFKD',s) if not unicodedata.combining(c)).lower()
def normalize_catalogue(s):
    value=''.join(c for c in unicodedata.normalize('NFD',s) if unicodedata.category(c)!='Mn')
    return value.casefold().replace('ß','ss').replace('ø','o').replace('ł','l').replace('đ','d').replace('æ','ae').replace('œ','oe').strip()
def public_locale_path(lang,path):
    if path=='index.html':
        return '' if lang=='en' else f'{lang}/'
    return path if lang=='en' else f'{lang}/{path}'
def main():
    errors=[]
    names=json.loads((ROOT/'data/names/names.json').read_text())
    if len(names)!=EXPECTED_NAMES: errors.append(f'Exactly {EXPECTED_NAMES} names required')
    ids=[n['id'] for n in names]; normalized=[normalize(n['name']) for n in names]
    if len(ids)!=len(set(ids)): errors.append('Duplicate IDs')
    if len(normalized)!=len(set(normalized)): errors.append('Duplicate normalized names')
    translations={l:json.loads((ROOT/'data/translations'/f'{l}.json').read_text()) for l in LANGS}
    keys=set(translations['en'])
    for l,d in translations.items():
        if set(d)!=keys: errors.append(f'Translation key mismatch: {l}')
        if any(not isinstance(value,str) or not value.strip() for value in d.values()):
            errors.append(f'Empty or non-text translation value: {l}')
    sources=json.loads((ROOT/'data/names/sources.json').read_text(encoding='utf-8'))
    name_ids=set(ids)
    memberships=json.loads((ROOT/'data/names/catalogues.json').read_text(encoding='utf-8'))
    traditions={'french','english','german','italian','spanish','ukrainian'}
    catalogues=memberships.get('catalogues')
    if memberships.get('version')!=1 or not isinstance(catalogues,dict) or set(catalogues)!=traditions:
        errors.append('Invalid catalogue structure')
    else:
        legacy_owners=set()
        for tradition,entries in catalogues.items():
            if not isinstance(entries,list):
                errors.append(f'Invalid catalogue entries: {tradition}')
                continue
            seen=set()
            seen_names=set()
            for entry in entries:
                if not isinstance(entry,dict):
                    errors.append(f'Invalid membership in {tradition}')
                    continue
                name_id=entry.get('id')
                urls=entry.get('sources')
                if (not isinstance(name_id,str) or not re.fullmatch(r'[a-z0-9-]+',name_id) or name_id in seen
                    or not isinstance(entry.get('name'),str) or not entry['name'].strip()
                    or entry.get('gender') not in ('girl','boy')
                    or not all(isinstance(entry.get(field),dict)
                               and set(entry[field])==set(LANGS)
                               and all(isinstance(value,str) and value.strip() for value in entry[field].values())
                               for field in ('meaning','etymology','description'))
                    or ('legacyOwner' in entry and entry['legacyOwner'] is not True)
                    or (entry.get('legacyOwner') is True and name_id in legacy_owners)
                    or not isinstance(entry.get('categories'),list)
                    or not all(c in ('popular','rare','classic') for c in entry['categories'])
                    or not isinstance(urls,list) or not urls
                    or not all(isinstance(url,str) and urlsplit(url).scheme=='https' and urlsplit(url).netloc for url in urls)):
                    errors.append(f'Invalid catalogue entry: {tradition}/{name_id}')
                seen.add(name_id)
                if isinstance(entry.get('name'),str) and entry.get('gender') in ('girl','boy'):
                    name_key=(entry['gender'],unicodedata.normalize('NFC',entry['name'].strip()).casefold())
                    if name_key in seen_names:
                        errors.append(f'Duplicate catalogue name: {tradition}/{entry["gender"]}/{entry["name"]}')
                    seen_names.add(name_key)
                if entry.get('legacyOwner') is True: legacy_owners.add(name_id)
    sourced_ids=set(sources.get('nameReferences',{}))
    source_coverage=100*len(name_ids&sourced_ids)/len(names) if names else 0
    if source_coverage<MIN_SOURCE_COVERAGE:
        errors.append(f'Name-specific source coverage {source_coverage:.2f}% is below {MIN_SOURCE_COVERAGE:.1f}%')
    for name_id,refs in sources.get('nameReferences',{}).items():
        if name_id not in name_ids or not isinstance(refs,list) or not refs or not all(isinstance(url,str) and url.startswith('https://') for url in refs):
            errors.append(f'Invalid name reference: {name_id}')
    for n in names:
        if not re.fullmatch(r'[a-z0-9-]+',n['id']): errors.append(f'Invalid ID: {n["id"]}')
        if n['gender'] not in ['girl','boy','unisex']: errors.append(f'Invalid gender: {n["id"]}')
        if not n['origin']: errors.append(f'Missing origin: {n["id"]}')
        if not isinstance(n.get('pronunciation',''),str): errors.append(f'Invalid pronunciation: {n["id"]}')
        for field in ['meaning','originLabels']:
            if set(n.get(field,{}))!=set(LANGS) or not all(isinstance(value,str) for value in n[field].values()): errors.append(f'Missing localized {field}: {n["id"]}')
        if set(n.get('meaning',{}))==set(LANGS) and any(n['meaning'].values()) and not all(n['meaning'].values()):
            errors.append(f'Incomplete localized meaning: {n["id"]}')
        description=n.get('description',{})
        if set(description)!=set(LANGS) or not all(isinstance(value,str) for value in description.values()):
            errors.append(f'Invalid localized description: {n["id"]}')
        elif any(description.values()) and not all(description.values()):
            errors.append(f'Incomplete localized description: {n["id"]}')
        for field in ['etymology','meaningNote']:
            localized_field=n.get(field)
            if localized_field is not None and (
                not isinstance(localized_field,dict)
                or set(localized_field)!=set(LANGS)
                or not all(isinstance(value,str) for value in localized_field.values())
                or (any(localized_field.values()) and not all(localized_field.values()))
            ):
                errors.append(f'Incomplete localized {field}: {n["id"]}')
        for o in n['origin']:
            if 'origin.'+o not in keys: errors.append(f'Missing origin translation: {o}')
        for c in n['categories']:
            if c not in ['popular','rare','international','classic']: errors.append(f'Invalid category: {c}')
        for c in n['meaningCategories']:
            if 'meaningCategory.'+c not in keys: errors.append(f'Missing meaning category: {c}')
        for item in n.get('popularity',[]):
            if item.get('country') not in ['US','DE','FR'] or not isinstance(item.get('year'),int) or not isinstance(item.get('rank'),int):
                errors.append(f'Invalid popularity snapshot: {n["id"]}')
            if not item.get('source') or not item.get('sourceName'):
                errors.append(f'Popularity source missing: {n["id"]}')
            note=item.get('note')
            if note is not None and (
                not isinstance(note,dict)
                or set(note)!=set(LANGS)
                or not all(isinstance(value,str) for value in note.values())
                or (any(note.values()) and not all(note.values()))
            ):
                errors.append(f'Incomplete localized popularity note: {n["id"]}')
        detail_path=ROOT/'names'/f'{n["id"]}.html'
        if not detail_path.exists():
            errors.append(f'Missing detail page: {n["id"]}')
        else:
            detail_html=detail_path.read_text(encoding='utf-8')
            if 'No verified ranking available' in detail_html or 'Historical origin is not verified' in detail_html:
                errors.append(f'Fallback content presented as name data: {n["id"]}')
            if not any(n.get('description',{}).values()) and 'id="detail-description-section" hidden' not in detail_html:
                errors.append(f'Empty description section is visible: {n["id"]}')
            if not any(n.get('meaning',{}).values()) and 'id="detail-meaning" hidden' not in detail_html:
                errors.append(f'Empty meaning field is visible: {n["id"]}')
            if not n.get('pronunciation') and (
                'id="detail-pronunciation-heading" hidden' not in detail_html
                or 'id="detail-pronunciation-fact" hidden' not in detail_html
            ):
                errors.append(f'Empty pronunciation field is visible: {n["id"]}')
            if not any(n.get('meaning',{}).values()) and 'class="meaning"></p>' in detail_html:
                errors.append(f'Empty meaning card is visible: {n["id"]}')
            if not n.get('etymology') and 'id="detail-etymology-section" hidden' not in detail_html:
                errors.append(f'Empty etymology section is visible: {n["id"]}')
            if not n.get('popularity') and 'id="detail-popularity-fact" hidden' not in detail_html:
                errors.append(f'Empty popularity field is visible: {n["id"]}')
    main_pages=list(ROOT.glob('*.html'))
    detail_pages=[ROOT/'names'/f'{name_id}.html' for name_id in ids if (ROOT/'names'/f'{name_id}.html').exists()]
    expected_detail_pages={f'{name_id}.html' for name_id in ids}
    actual_detail_pages={path.name for path in detail_pages}
    if len(main_pages)!=EXPECTED_MAIN_PAGES:
        errors.append(f'Expected {EXPECTED_MAIN_PAGES} main HTML pages, found {len(main_pages)}')
    if actual_detail_pages!=expected_detail_pages:
        missing=sorted(expected_detail_pages-actual_detail_pages)
        unexpected=sorted(actual_detail_pages-expected_detail_pages)
        if missing: errors.append(f'Missing generated detail pages: {", ".join(missing[:10])}')
        if unexpected: errors.append(f'Unexpected generated detail pages: {", ".join(unexpected[:10])}')
    expected_scoped={
        f'{tradition}--{entry["id"]}.html'
        for tradition,entries in catalogues.items() for entry in entries
    }
    scoped_pages=[ROOT/'names'/filename for filename in expected_scoped if (ROOT/'names'/filename).exists()]
    missing_scoped=expected_scoped-{path.name for path in scoped_pages}
    if missing_scoped: errors.append(f'Missing tradition detail pages: {", ".join(sorted(missing_scoped)[:10])}')
    unexpected_pages={path.name for path in (ROOT/'names').glob('*.html')}-expected_detail_pages-expected_scoped
    if unexpected_pages: errors.append(f'Unexpected detail pages require review: {", ".join(sorted(unexpected_pages)[:10])}')
    for path in detail_pages:
        if '<meta name="robots" content="noindex,follow">' not in path.read_text(encoding='utf-8'):
            errors.append(f'{path.name}: legacy detail page must not be indexed')
    locale_main_pages=[]
    locale_scoped_pages=[]
    for language in LANGS[1:]:
        for page in main_pages:
            target=ROOT/language/page.name
            if not target.exists(): errors.append(f'Missing {language} page: {target.relative_to(ROOT)}')
            else: locale_main_pages.append(target)
        for filename in expected_scoped:
            target=ROOT/language/'names'/filename
            if not target.exists(): errors.append(f'Missing {language} detail page: {target.relative_to(ROOT)}')
            else: locale_scoped_pages.append(target)
    pages=main_pages+detail_pages+scoped_pages+locale_main_pages+locale_scoped_pages
    titles=[]; descriptions=[]
    metadata={}
    indexed_urls=set()
    link_targets={}
    home_parser=PageParser(); home_parser.feed((ROOT/'index.html').read_text(encoding='utf-8'))
    home_canonical=home_parser.canonicals[0] if home_parser.canonicals else ''
    base_url=home_canonical if home_canonical.endswith('/') else ''
    catalogue_unique={(normalize_catalogue(entry['name']),entry['gender']) for entries in catalogues.values() for entry in entries}
    expected_counts={'girl':sum(gender=='girl' for _,gender in catalogue_unique),'boy':sum(gender=='boy' for _,gender in catalogue_unique)}
    home_names=[entry['id'] for entry in catalogues['english'] if entry['gender']=='girl'][:4]
    for path in pages:
        p=PageParser(); p.feed(path.read_text())
        relative_path=path.relative_to(ROOT).as_posix()
        if p.h1!=1: errors.append(f'{path.relative_to(ROOT)}: expected one h1')
        if len(p.titles)!=1: errors.append(f'{path.relative_to(ROOT)}: missing title')
        if len(p.descriptions)!=1: errors.append(f'{path.relative_to(ROOT)}: missing description')
        if len(p.canonicals)!=1: errors.append(f'{path.relative_to(ROOT)}: missing canonical')
        if len(p.og_urls)!=1: errors.append(f'{path.relative_to(ROOT)}: missing og:url')
        if len(p.canonicals)==1 and len(p.og_urls)==1 and p.canonicals[0]!=p.og_urls[0]:
            errors.append(f'{path.relative_to(ROOT)}: canonical and og:url differ')
        if p.titles and not p.titles[0].strip(): errors.append(f'{relative_path}: empty title')
        if p.descriptions and not p.descriptions[0].strip(): errors.append(f'{relative_path}: empty description')
        if 'og:title' not in p.og or 'og:image' not in p.og: errors.append(f'{path.relative_to(ROOT)}: missing OG metadata')
        expected_lang=relative_path.split('/')[0] if relative_path.split('/')[0] in LANGS else 'en'
        if p.html_lang!=[expected_lang]: errors.append(f'{relative_path}: html lang does not match its locale')
        metadata[relative_path]=(p.canonicals[0] if p.canonicals else '',p.og_urls[0] if p.og_urls else '')
        is_favorites=path.name=='favorites.html'
        if is_favorites and p.robots!=['noindex, follow']:
            errors.append(f'{relative_path}: favorites page must be noindex, follow')
        if p.robots==['index,follow'] or is_favorites:
            if p.robots==['index,follow']:
                titles.extend(p.titles); descriptions.extend(p.descriptions)
                indexed_urls.add(p.canonicals[0] if p.canonicals else '')
            route_parts=relative_path.split('/')
            route_path='/'.join(route_parts[1:]) if route_parts[0] in LANGS[1:] else relative_path
            expected_alternates={(language,base_url+public_locale_path(language,route_path)) for language in LANGS}
            expected_alternates.add(('x-default',base_url+public_locale_path('en',route_path)))
            if set(p.hreflangs)!=expected_alternates or len(p.hreflangs)!=len(expected_alternates):
                errors.append(f'{relative_path}: invalid or incomplete hreflang alternates')
        elif p.hreflangs:
            errors.append(f'{relative_path}: noindex page must not advertise hreflang alternates')
        html=path.read_text(encoding='utf-8')
        if re.search(r'https://[^/"\s]+\.github\.io/nameora/',html,re.IGNORECASE):
            errors.append(f'{relative_path}: stale GitHub Pages URL remains in page metadata')
        if relative_path.endswith('index.html'):
            if 'Loading names…' in html or 'id="popularity-availability"' in html:
                errors.append(f'{relative_path}: homepage contains a loading placeholder or popularity section')
            if relative_path in ('index.html',)+tuple(f'{lang}/index.html' for lang in LANGS[1:]):
                rendered_ids=re.findall(r'href="names/english--([a-z0-9-]+)\.html"',html)
                if rendered_ids.count(home_names[0])<2 or any(name_id not in rendered_ids for name_id in home_names):
                    errors.append(f'{relative_path}: initial name cards are not in source HTML')
                count_values=[int(value) for value in re.findall(r'data-global-name-count="(\d+)"',html)]
                if count_values!=[expected_counts['girl'],expected_counts['boy']]:
                    errors.append(f'{relative_path}: global category counts are incorrect')
                if any(href.endswith(('popular-names.html','unique-names.html')) for href in p.links):
                    errors.append(f'{relative_path}: homepage links to unsupported popularity pages')
        elif any(href.endswith(('popular-names.html','unique-names.html')) for href in p.links):
            errors.append(f'{relative_path}: page links to unsupported popularity pages')
        for k in p.keys:
            if k not in keys: errors.append(f'{path.relative_to(ROOT)}: missing translation key {k}')
        for ref in p.links+p.assets:
            u=urlsplit(ref)
            if u.scheme or u.netloc or ref.startswith('#') or ref.startswith('data:'): continue
            target_key=(path.parent,u.path)
            exists=link_targets.get(target_key)
            if exists is None:
                exists=(path.parent/unquote(u.path)).resolve().exists()
                link_targets[target_key]=exists
            if not exists: errors.append(f'{path.relative_to(ROOT)}: broken {ref}')
    if len(titles)!=len(set(titles)): errors.append('Duplicate page titles')
    if len(descriptions)!=len(set(descriptions)): errors.append('Duplicate meta descriptions')
    if not base_url:
        errors.append('Homepage canonical URL must be a trailing-slash site root')
    else:
        for path,canonical_pair in metadata.items():
            route_parts=path.split('/')
            language=route_parts[0] if route_parts[0] in LANGS[1:] else 'en'
            route_path='/'.join(route_parts[1:]) if language!='en' else path
            expected_url=base_url+public_locale_path(language,route_path)
            if canonical_pair[0]!=expected_url:
                errors.append(f'{path}: canonical URL does not match its page path')
            if canonical_pair[1]!=expected_url:
                errors.append(f'{path}: og:url does not match its page path')
        expected_sitemap_url=base_url+'sitemap.xml'
        robots_path=ROOT/'robots.txt'
        if not robots_path.exists():
            errors.append('Missing robots.txt')
        else:
            robots=robots_path.read_text(encoding='utf-8')
            if 'Allow: /' not in robots.splitlines():
                errors.append('robots.txt must allow crawling from the site root')
            if f'Sitemap: {expected_sitemap_url}' not in robots.splitlines():
                errors.append('robots.txt sitemap URL does not match the canonical base URL')
        sitemap_path=ROOT/'sitemap.xml'
        if not sitemap_path.exists():
            errors.append('Missing sitemap.xml')
        else:
            try:
                sitemap_root=ElementTree.parse(sitemap_path).getroot()
            except ElementTree.ParseError as error:
                errors.append(f'Invalid sitemap.xml: {error}')
            else:
                namespace='{http://www.sitemaps.org/schemas/sitemap/0.9}'
                entries=sitemap_root.findall(f'{namespace}url')
                locations=[entry.findtext(f'{namespace}loc','') for entry in entries]
                if any(urlsplit(location).path.endswith('/favorites.html') for location in locations):
                    errors.append('Sitemap must not include favorites pages')
                expected_locations=indexed_urls
                if len(locations)!=len(expected_locations):
                    errors.append(f'Sitemap count {len(locations)} != {len(expected_locations)}')
                if len(locations)!=len(set(locations)):
                    errors.append('Duplicate sitemap URLs')
                if len(locations)!=len(indexed_urls):
                    errors.append(f'Sitemap URL count {len(locations)} != expected indexable count {len(indexed_urls)}')
                if set(locations)!=expected_locations:
                    errors.append('Sitemap URLs do not match generated page canonicals')
                for entry in entries:
                    lastmod=entry.findtext(f'{namespace}lastmod','')
                    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',lastmod):
                        errors.append('Sitemap contains an invalid lastmod date')
                        break
    if errors:
        print('\n'.join(errors)); return 1
    print(f'OK: {len(names)} original names, {len(main_pages)+len(locale_main_pages)} main pages across six locales, {len(detail_pages)} noindex legacy pages, {len(scoped_pages)+len(locale_scoped_pages)} tradition detail pages, {len(indexed_urls)} sitemap URLs, {len(keys)} translation keys; links, metadata and hreflang valid.')
    return 0
if __name__=='__main__': sys.exit(main())

#!/usr/bin/env python3
"""Generate static, SEO-friendly Nameora pages. Run from any directory with Python 3."""
from pathlib import Path
from html import escape
from html.parser import HTMLParser
import json
import os
import re
import unicodedata
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent.parent
DOMAIN = os.environ.get('NAMEORA_SITE_URL','https://nameora.net/').rstrip('/')+'/'
LANGUAGES = ('en','de','es','fr','it','uk')
SHOW_POPULARITY_FEATURES = False
ICONS = {
 'logo':'<path d="M15 15C6 15 3 11 4 6c1-3 5-4 8-1 3 3 3 6 3 10Zm2 0c0-9 4-12 9-11 3 1 4 5 1 8-3 3-6 3-10 3Zm0 2c9 0 12 4 11 9-1 3-5 4-8 1-3-3-3-6-3-10Zm-2 0c0 9-4 12-9 11-3-1-4-5-1-8 3-3 6-3 10-3Z"/>',
 'sparkles':'<path d="m12 3 1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3ZM19 2v4m-2-2h4M5 17v4m-2-2h4"/>',
 'arrow-right':'<path d="M4 12h15m-6-6 6 6-6 6"/>', 'arrow-up-right':'<path d="M6 18 18 6M6 6h12v12"/>',
 'chevron-down':'<path d="m6 9 6 6 6-6"/>', 'chevron-right':'<path d="m9 6 6 6-6 6"/>',
 'globe':'<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a15 15 0 0 1 0 18 15 15 0 0 1 0-18Z"/>',
 'moon':'<path d="M20.5 13A8.5 8.5 0 0 1 11 3.5 8.5 8.5 0 1 0 20.5 13Z"/>',
 'sun':'<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5"/>',
 'heart':'<path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1.1-1.1a5.5 5.5 0 0 0-7.8 7.8L12 21l8.8-8.6a5.5 5.5 0 0 0 0-7.8Z"/>',
 'search':'<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/>', 'x':'<path d="m6 6 12 12M6 18 18 6"/>',
 'menu':'<path d="M4 6h16M4 12h16M4 18h16"/>', 'rotate':'<path d="M20 7v5h-5M4 17v-5h5"/><path d="M6 7a7 7 0 0 1 11-2l3 3M4 16l3 3a7 7 0 0 0 11-2"/>',
 'filter':'<path d="M4 7h16M7 12h10M10 17h4"/>', 'check':'<path d="m5 12 4 4L19 6"/>',
 'copy':'<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h3"/>',
 'share':'<path d="M12 15V3m-4 4 4-4 4 4M5 12v7a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-7"/>',
 'leaf':'<path d="M20 3C9 2 3 8 5 15c2 7 13 6 15-12ZM4 21 15 10"/>',
 'flower':'<path d="M12 9C4 1 1 9 8 12c-8 3-3 11 4 3 3 8 11 3 4-3 8-3 3-11-4-3Z"/><circle cx="12" cy="12" r="2"/>',
 'star':'<path d="m12 3 2.7 5.5 6.1.9-4.4 4.3 1 6.1-5.4-2.9-5.4 2.9 1-6.1-4.4-4.3 6.1-.9L12 3Z"/>',
 'play':'<path d="m9 5 11 7-11 7V5Z"/>', 'book':'<path d="M12 6C9 3 5 3 2 4v15c3-1 7-1 10 2 3-3 7-3 10-2V4c-3-1-7-1-10 2Zm0 0v15"/>',
 'shield':'<path d="m12 3 8 3v6c0 5-8 9-8 9s-8-4-8-9V6l8-3Z"/><path d="m8 12 3 3 5-6"/>',
 'sunrise':'<path d="M3 17h18M5 21h14M7 17a5 5 0 0 1 10 0M12 3v4M3 8l3 3m15-3-3 3"/>',
 'infinity':'<path d="M12 12c-3-5-9-5-9 0s6 5 9 0 9-5 9 0-6 5-9 0Z"/>',
 'compass':'<circle cx="12" cy="12" r="9"/><path d="m16 8-2 6-6 2 2-6 6-2Z"/>',
 'mail':'<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 6 9 7 9-7"/>',
 'snowflake':'<path d="M12 2v20M3.3 7l17.4 10M3.3 17 20.7 7M9 4l3 3 3-3M9 20l3-3 3 3M4 10l4-1-1-4M17 19l-1-4 4-1M4 14l4 1-1 4M17 5l-1 4 4 1"/>',
 'pumpkin':'<path d="M12 6c-4-4-10 0-9 7 1 7 5 8 9 7 4 1 8 0 9-7 1-7-5-11-9-7Zm0 0c-3 0-4 6-3 10 1 4 2 4 3 4 1 0 2 0 3-4 1-4 0-10-3-10ZM12 6V3m0 1c2-2 4-2 5-1"/>'
}

def icon(name, cls=''):
    return f'<svg class="icon {cls}" aria-hidden="true"><use href="#i-{name}"></use></svg>'

def sprite():
    return '<svg xmlns="http://www.w3.org/2000/svg" width="0" height="0" style="position:absolute;overflow:hidden" aria-hidden="true"><defs>' + ''.join(f'<symbol id="i-{k}" viewBox="0 0 {32 if k=='logo' else 24} {32 if k=='logo' else 24}">{v}</symbol>' for k,v in ICONS.items()) + '</defs></svg>'

def home_href(prefix=''):
    return prefix if prefix else './'

def logo(prefix=''):
    return f'<a href="{home_href(prefix)}" class="brand" aria-label="Nameora home"><svg class="brand-mark" viewBox="0 0 32 32" aria-hidden="true"><use href="#i-logo"></use></svg><span>nameora<span class="brand-dot">.</span></span></a>'

NAV = [('index.html','nav.discover','Discover'),('girl-names.html','nav.girls','Girl names'),('boy-names.html','nav.boys','Boy names')]
EXPLORE = [('name-meanings.html','nav.meanings','Name meanings'),('german-names.html','nav.german','German names'),('french-names.html','nav.french','French names'),('spanish-names.html','nav.spanish','Spanish names'),('italian-names.html','nav.italian','Italian names')]
POPULARITY_LINKS = [('unique-names.html','nav.unique','Unique names'),('popular-names.html','nav.popular','Popular names')]

def header(page, prefix='', language_urls=None):
    language_urls = language_urls or {}
    nav = ''.join(f'<a href="{home_href(prefix) if href == "index.html" else prefix + href}" data-i18n="{key}"' + (' class="active" aria-current="page"' if page == href else '') + f'>{text}</a>' for href,key,text in NAV)
    explore_items=EXPLORE+(POPULARITY_LINKS if SHOW_POPULARITY_FEATURES else [])
    menu = ''.join(f'<a href="{prefix}{href}" data-i18n="{key}"' + (' aria-current="page"' if page == href else '') + f'>{text}</a>' for href,key,text in explore_items)
    if page=='index.html':
        menu += ''.join(f'<a href="{prefix}{href}" data-i18n="{key}">{text}</a>' for href,key,text in [('english-names.html','nav.english','English names'),('ukrainian-names.html','nav.ukrainian','Ukrainian names')])
    langs = ''.join(f'<button type="button" data-language="{code}" data-language-url="{language_urls.get(code,"")}" role="menuitemradio" aria-checked="{str(code=="en").lower()}"><span>{name}</span><span>{code.upper()}</span></button>' for code,name in [('en','English'),('de','Deutsch'),('es','Español'),('fr','Français'),('it','Italiano'),('uk','Українська')])
    return f'''<a class="skip-link" href="#main" data-i18n="skip">Skip to content</a><header class="site-header"><div class="container header-inner">{logo(prefix)}<nav class="primary-nav" id="primary-nav" aria-label="Main navigation" data-i18n-aria="nav.main">{nav}<div class="nav-dropdown"><button type="button" id="explore-toggle" aria-expanded="false" aria-controls="explore-menu"><span data-i18n="nav.explore">Explore</span>{icon('chevron-down')}</button><div class="dropdown-panel" id="explore-menu" hidden><div class="menu-label" data-i18n="nav.more">More to discover</div>{menu}</div></div></nav><div class="header-actions"><div class="language-control"><button type="button" class="language-button" id="language-button" aria-expanded="false" aria-controls="language-menu" aria-label="Choose language" data-i18n-aria="language.choose">{icon('globe')}<span id="language-code">EN</span>{icon('chevron-down','chevron')}</button><div class="language-menu" id="language-menu" role="menu" hidden>{langs}</div></div><button type="button" class="icon-button" id="theme-toggle" aria-label="Switch to dark mode" title="Switch to dark mode" data-i18n-aria="theme.dark" data-i18n-title="theme.dark">{icon('moon','theme-icon-light')}{icon('sun','theme-icon-dark')}</button><span class="header-divider"></span><a href="{prefix}favorites.html" class="header-favorites" aria-label="Favorites" data-i18n-aria="nav.favorites">{icon('heart')}<span data-i18n="nav.favorites">Favorites</span><span class="favorite-count" hidden>0</span></a><button type="button" class="icon-button mobile-toggle" id="mobile-toggle" aria-expanded="false" aria-controls="primary-nav" aria-label="Open menu" data-i18n-aria="nav.open">{icon('menu')}</button></div></div></header>'''

def footer(prefix='', home=False):
    discover_links=[('girl-names.html','nav.girls','Girl names'),('boy-names.html','nav.boys','Boy names')]
    if SHOW_POPULARITY_FEATURES:
        discover_links.extend(POPULARITY_LINKS)
    cols = [("footer.discover","Discover",discover_links),('footer.world','Naming traditions',[('german-names.html','nav.german','German names'),('french-names.html','nav.french','French names'),('spanish-names.html','nav.spanish','Spanish names'),('italian-names.html','nav.italian','Italian names')]),('footer.about','A little about us',[('about.html','nav.about','About Nameora'),('favorites.html','nav.favorites','Favorites'),('privacy.html','nav.privacy','Privacy')])]
    if home:
        cols[1][2].extend([('english-names.html','nav.english','English names'),('ukrainian-names.html','nav.ukrainian','Ukrainian names')])
    col_html = ''.join(f'<div class="footer-column"><h2 data-i18n="{key}">{title}</h2>'+''.join(f'<a href="{prefix}{href}" data-i18n="{k}">{t}</a>' for href,k,t in links)+ ('<button type="button" id="seasonal-toggle" class="seasonal-setting" role="switch" aria-checked="true"><span class="seasonal-switch"></span><span data-i18n="seasonal.setting">Seasonal touches</span></button>' if key=='footer.about' else '') + '</div>' for key,title,links in cols)
    return f'''<footer class="site-footer"><div class="container"><div class="footer-grid"><div class="footer-brand">{logo(prefix)}<p data-i18n="footer.tagline">{'Find a name. Discover its meaning.' if home else 'Find a Name. Discover Its Meaning.'}</p></div>{col_html}</div><div class="footer-bottom"><p>© 2026 Nameora. <span data-i18n="footer.rights">Made with meaning. For every beginning.</span></p><p data-i18n="footer.note">Thoughtfully curated. No sign-up needed.</p></div></div></footer><div class="toast" id="toast" role="status" aria-live="polite"></div>'''

INITIAL = []
COLORS = ['#e9eddf','#f6e4d7','#eee8f3','#e4edf2','#f5edda','#e8eddf','#f6e4d7','#eee8f3','#e4edf2','#f5edda','#e8eddf','#f6e4d7']

def wheel_svg():
    import math
    center=220; radius=204; step=30
    paths=[]
    for i,name in enumerate(INITIAL):
        a=math.radians(i*step-90-step/2); b=math.radians((i+1)*step-90-step/2)
        x1=center+radius*math.cos(a); y1=center+radius*math.sin(a); x2=center+radius*math.cos(b); y2=center+radius*math.sin(b)
        angle=i*step; flip=180 if 90<angle<270 else 0
        paths.append(f'<g data-segment="{i}"><path class="segment" d="M{center},{center} L{x1:.3f},{y1:.3f} A{radius},{radius} 0 0 1 {x2:.3f},{y2:.3f} Z" fill="{COLORS[i]}"/><text x="220" y="82" text-anchor="middle" dominant-baseline="middle" transform="rotate({angle} 220 220) rotate({flip} 220 82)">{name}</text></g>')
    return '<svg class="wheel-svg" id="name-wheel" viewBox="0 0 440 440" role="img" aria-label="Name wheel" data-i18n-aria="wheel.aria"><circle cx="220" cy="220" r="212" fill="#fff"/>' + ''.join(paths) + '<circle cx="220" cy="220" r="204" fill="none" stroke="#fff" stroke-width="3"/></svg>'

def category_card(href,key,title,count,index,art,translations):
    count_markup=count if index in (3,4) else f'<p data-global-name-count="{count}">{escape(translations["count.names"].replace("{count}",str(count)))}</p>'
    return f'<a class="category-card" href="{href}"><span class="category-index">0{index} /</span>{icon(art,"category-art")}<div><h3 data-i18n="{key}">{title}</h3>{count_markup}</div><span class="category-arrow">{icon("arrow-up-right")}</span></a>'

def home(total_names, girl_count, boy_count, catalogue_names, translations, lang):
    cats=''.join([category_card('girl-names.html','nav.girls','Girl names',girl_count,1,'flower',translations),category_card('boy-names.html','nav.boys','Boy names',boy_count,2,'sunrise',translations),category_card('name-meanings.html','nav.meanings','Name meanings','',3,'book',translations),category_card('favorites.html','nav.favorites','Favorites','',4,'heart',translations)])
    countries=''.join(f'<a class="country-card" href="{href}"><span class="country-code">{code}</span><div><strong data-i18n="{key}">{title}</strong><small data-i18n="{subkey}">{sub}</small></div>{icon("arrow-up-right")}</a>' for href,code,key,title,subkey,sub in [('german-names.html','DE','nav.german','German names','country.german','Timeless & grounded'),('french-names.html','FR','nav.french','French names','country.french','Elegant & effortless'),('spanish-names.html','ES','nav.spanish','Spanish names','country.spanish','Warm & expressive'),('italian-names.html','IT','nav.italian','Italian names','country.italian','Melodic & full of life'),('english-names.html','EN','nav.english','English names','country.english','Classic & versatile'),('ukrainian-names.html','UA','nav.ukrainian','Ukrainian names','country.ukrainian','Poetic & resilient')])
    initial_names=''.join(static_catalogue_card(name,translations,lang) for name in catalogue_names[:4])
    popularity = '''<section class="popularity-availability" id="popularity-availability" aria-labelledby="popularity-heading"><div><h2 id="popularity-heading" data-i18n="popularity.heading">Browse by popularity</h2><p id="popularity-unavailable" data-i18n="popularity.unavailable">Reliable popularity data is not yet available. Names are not assigned to these categories.</p></div><div class="popularity-categories"><button type="button" disabled aria-describedby="popularity-unavailable" data-i18n="popularity.popular">Popular names</button><button type="button" disabled aria-describedby="popularity-unavailable" data-i18n="popularity.moderate">Moderately popular names</button><button type="button" disabled aria-describedby="popularity-unavailable" data-i18n="popularity.rare">Rare names</button></div></section>''' if SHOW_POPULARITY_FEATURES else ''
    return f'''<main id="main"><section class="hero"><div class="container hero-grid"><div class="hero-copy"><p class="eyebrow">{icon('sparkles')}<span data-i18n="hero.eyebrow">Every great story starts with a name</span></p><h1 data-i18n-html="hero.title">Find a name.<br>Discover its <br><em>meaning.</em></h1><p class="hero-description" data-i18n="hero.description">Explore French, English, German, Italian, Spanish and Ukrainian names in six separate traditions.</p><div class="hero-actions"><a class="button button-primary" href="#browse"><span data-i18n="hero.explore">Explore names</span>{icon('arrow-right')}</a><a class="text-link" href="#how-it-works"><span data-i18n="hero.how">How it works</span></a></div><div class="hero-proof"><div class="proof-icons"><span class="proof-icon">{icon('globe')}</span><span class="proof-icon">{icon('heart')}</span><span class="proof-icon">{icon('sparkles')}</span></div><p><strong data-i18n="hero.proofStrong">Thoughtfully curated.</strong> <span data-i18n="hero.proof">Freely explored.</span></p></div></div><div class="wheel-area" id="wheel-area"><div class="wheel-backdrop" aria-hidden="true"></div><p class="wheel-topline"><span class="mini-dot"></span><span data-i18n="wheel.topline">A little chance. A lot of possibility.</span></p><div class="wheel-gender" role="group" aria-label="Choose name gender" data-i18n-aria="wheel.gender"><button type="button" data-gender="girl" data-i18n="nav.girls">Girl names</button><button type="button" data-gender="boy" data-i18n="nav.boys">Boy names</button><button type="button" data-gender="all" hidden class="active" aria-pressed="true" data-i18n="wheel.all">All names</button></div><div class="wheel-stage"><div class="wheel-pointer" aria-hidden="true"></div>{wheel_svg()}<div class="wheel-hub" aria-hidden="true"><svg class="brand-mark" viewBox="0 0 32 32"><use href="#i-logo"></use></svg></div>{icon('sparkles','wheel-deco one')}{icon('sparkles','wheel-deco two')}<span class="wheel-deco three"></span><span class="wheel-deco four"></span></div><button type="button" class="button button-primary spin-button" id="spin-wheel">{icon('rotate')}<span data-i18n="wheel.spin">Spin the wheel</span></button><p class="wheel-note" id="wheel-status" role="status" aria-live="polite" data-i18n="wheel.note">No wrong turns. Just beautiful possibilities.</p><button type="button" id="reset-exclusions" class="reset-exclusions" hidden data-i18n="wheel.resetExclusions">Reset excluded names</button></div></div><div id="seasonal-decorations" aria-hidden="true"></div></section><section class="result-section container" id="wheel-result" hidden aria-live="polite"></section><div class="trust-strip"><div class="container trust-inner"><div class="trust-item">{icon('book')}<span><strong>{total_names}</strong> <span data-i18n="trust.names">names in this selection</span></span></div><div class="trust-item">{icon('globe')}<span><strong>6</strong> <span data-i18n="trust.languages">languages to explore</span></span></div><div class="trust-item">{icon('compass')}<span><strong>6</strong> <span data-i18n="trust.origins">naming traditions</span></span></div><div class="trust-item">{icon('heart')}<span data-i18n="trust.free">Free. No sign-up needed.</span></div></div></div><section class="section browse-section" id="browse"><div class="container"><div class="section-head"><div><p class="eyebrow" data-i18n="browse.eyebrow">A good place to begin</p><h2 class="section-title" data-i18n="browse.title">Explore by category.</h2><p class="section-subtitle" data-i18n="browse.subtitle">Start with what feels right.</p></div><a class="text-link" href="name-meanings.html"><span data-i18n="browse.all">Browse all names</span>{icon('arrow-right')}</a></div><div class="category-grid">{cats}</div></div></section><section class="section popular-section"><div class="container"><div class="section-head"><div><p class="eyebrow" data-i18n="popular.eyebrow">The shortlist</p><h2 class="section-title" data-i18n="popular.title">A few names to fall in love with.</h2></div></div><div class="names-grid" id="home-names">{initial_names}</div></div></section>{popularity}<aside class="ad-slot" data-ad-slot="home-between" data-ad-type="adsense" aria-hidden="true"></aside><section class="origins-section"><div class="container origins-grid"><div class="origins-copy"><p class="eyebrow" data-i18n="origins.eyebrow">Every name has roots</p><h2 class="section-title" data-i18n-html="origins.title">Six separate<br>naming traditions.</h2><p data-i18n="origins.description">Choose French, English, German, Italian, Spanish or Ukrainian in the naming tradition selector.</p></div><div class="country-grid">{countries}</div></div></section><section class="section how-section" id="how-it-works"><div class="container"><div class="section-head"><div><p class="eyebrow" data-i18n="how.eyebrow">A little serendipity</p><h2 class="section-title" data-i18n="how.title">Finding the one can be fun.</h2></div></div><div class="how-grid"><div class="how-step"><span class="step-number">01</span><div><h3 data-i18n="how.oneTitle">Make it yours</h3><p data-i18n="how.one">Choose a naming tradition and gender.</p></div></div><div class="how-step"><span class="step-number">02</span><div><h3 data-i18n="how.twoTitle">Give it a spin</h3><p data-i18n="how.two">Our wheel finds a genuinely random name from your selection.</p></div></div><div class="how-step"><span class="step-number">03</span><div><h3 data-i18n="how.threeTitle">Meet your match</h3><p data-i18n="how.three">Discover its meaning, save it, and share a little possibility.</p></div></div></div></div></section><section class="cta-section"><div class="container"><div class="cta-panel"><div><h2 data-i18n="cta.title">A name worth keeping.</h2><p data-i18n="cta.description">Collect the names you love. Your favorites list stays right here, just for you.</p></div><a href="favorites.html" class="button">{icon('heart')}<span data-i18n="cta.button">Explore your favorites</span>{icon('arrow-right')}</a></div></div></section></main>'''

PAGES = {
 'index.html':('Nameora — Find a Name. Discover Its Meaning.','Discover names from six separate French, English, German, Italian, Spanish and Ukrainian traditions.','home',None),
 'girl-names.html':('Girl Names: Meanings & Origins | Nameora','Explore girl names, meanings and origins in your selected naming tradition.','catalogue','girl'),
 'boy-names.html':('Boy Names: Meanings & Origins | Nameora','Explore boy names, meanings and origins in your selected naming tradition.','catalogue','boy'),
 'unisex-names.html':('Browse Names in Six Traditions | Nameora','Browse names in one of six naming traditions and select a gender.','catalogue','all'),
 'unique-names.html':('Rare Names | Nameora','Rare-name classifications are not available without reliable popularity data.','catalogue','unique'),
 'popular-names.html':('Popular Baby Names | Nameora','Popular-name classifications are not available without reliable popularity data.','catalogue','popular'),
 'name-meanings.html':('Baby Name Meanings & Origins | Nameora','Search names by name or meaning in the selected naming tradition and gender.','catalogue','all'),
 'german-names.html':('German Baby Names: Meanings & Origins | Nameora','Explore German baby names and names from German naming traditions. Discover meanings, origins and pronunciation.','catalogue','german'),
 'french-names.html':('French Baby Names: Meanings & Origins | Nameora','Discover French baby names, their meanings and origins. Browse elegant names from French naming traditions.','catalogue','french'),
 'spanish-names.html':('Spanish Baby Names: Meanings & Origins | Nameora','Explore Spanish baby names with meaningful origins. Find names from Spanish-speaking naming traditions.','catalogue','spanish'),
 'italian-names.html':('Italian Baby Names: Meanings & Origins | Nameora','Discover Italian baby names and their meanings. Browse melodic names from Italian naming traditions.','catalogue','italian'),
 'english-names.html':('English Baby Names: Meanings & Origins | Nameora','Explore names and their meanings in the English naming tradition.','catalogue','english'),
 'ukrainian-names.html':('Ukrainian Baby Names: Meanings & Origins | Nameora','Explore names and their meanings in the Ukrainian naming tradition.','catalogue','ukrainian'),
 'favorites.html':('Your Favorite Baby Names | Nameora','Keep the names you love in one place. Save, copy and share your favorite baby names without signing up.','favorites',None),
 'about.html':('About Nameora | Find a Name. Discover Its Meaning.','Learn about Nameora, an independent baby name discovery website that celebrates names, meanings and naming traditions.','about',None),
 'privacy.html':('Privacy & Your Preferences | Nameora','Nameora stores favorites and preferences in your browser only. Learn how local storage and sharing work.','privacy',None),
}
PAGE_COPY = {
 'girl':('Girl names','Explore girl names in the selected naming tradition.'),
 'boy':('Boy names','Big dreams start with a little name. Discover boy names, their origins and the stories they carry.'),
 'unisex':('Unisex names','Names without boundaries. Explore gender-neutral names that are open to every possibility.'),
 'unique':('Unique names','Reliable popularity data is not yet available. Names are not assigned to these categories.'),
 'popular':('Popular names','Reliable popularity data is not yet available. Names are not assigned to these categories.'),
 'all':('Name meanings','Every name has a story. Browse names by meaning and origin, or search for something that feels just right.'),
 'german':('German names','Timeless, grounded and full of character. Explore names associated with German naming traditions.'),
 'french':('French names','Elegant, effortless and full of charm. Discover names associated with French naming traditions.'),
 'spanish':('Spanish names','Warm, expressive and full of life. Explore names associated with Spanish-speaking naming traditions.'),
 'italian':('Italian names','Melodic names with a sense of history. Discover names associated with Italian naming traditions.'),
 'english':('English names','Explore names and their meanings in the English naming tradition.'),
 'ukrainian':('Ukrainian names','Explore names and their meanings in the Ukrainian naming tradition.'),
 'favorites':('Your favorites','A little collection of possibilities. The names you love, saved right here in your browser.'),
 'about':('A little about Nameora','Names are more than words. They are beginnings, connections and stories worth discovering.'),
 'privacy':('Privacy & preferences','A thoughtful experience, without an account. Here is how Nameora uses your browser storage.'),
}

def filters(favorites=False):
    return f'''<form class="search-form" id="search-form" role="search"><div class="field search-main"><label for="name-search" data-i18n="search.label">Search names</label><div class="search-field">{icon('search')}<input id="name-search" type="search" placeholder="Search a name…" data-i18n-placeholder="search.placeholder" autocomplete="off"></div></div><div class="field"><label for="gender-filter" data-i18n="search.gender">Gender</label><select id="gender-filter"><option value="all" hidden data-i18n="search.allGenders">All genders</option><option value="girl" data-i18n="gender.girl">Girl</option><option value="boy" data-i18n="gender.boy">Boy</option><option value="unisex" hidden data-i18n="gender.unisex">Unisex</option></select></div><div class="field"><label for="origin-filter" data-i18n="search.origin">Origin</label><select id="origin-filter"><option value="all" data-i18n="search.allOrigins">All origins</option></select></div><div class="field"><label for="meaning-filter" data-i18n="search.meaning">Meaning</label><select id="meaning-filter"><option value="all" data-i18n="search.allMeanings">All meanings</option></select></div><div class="field sort-field"><label for="sort-filter" data-i18n="search.sort">Sort by</label><select id="sort-filter"><option value="az" data-i18n="search.az">A–Z</option><option value="za" data-i18n="search.za">Z–A</option><option value="origin" data-i18n="search.byOrigin">Origin</option></select></div></form>'''

def page_hero(key,title,desc):
    return f'<section class="page-hero"><div class="container"><div class="breadcrumb"><a href="./" data-i18n="nav.discover">Discover</a>{icon("chevron-right")}<span data-i18n="page.{key}.title">{title}</span></div><h1 data-i18n="page.{key}.title">{title}</h1><p data-i18n="page.{key}.description">{desc}</p></div></section>'

def catalogue(kind):
    title,desc=PAGE_COPY[kind]
    actions = f'<div class="favorites-actions"><button type="button" class="button button-secondary" id="copy-favorites">{icon("copy")}<span data-i18n="favorites.copy">Copy list</span></button><button type="button" class="button button-secondary" id="share-favorites">{icon("share")}<span data-i18n="favorites.share">Share list</span></button></div>' if kind=='favorites' else ''
    return f'<main id="main">{page_hero(kind,title,desc)}<section class="catalogue-section"><div class="container">{actions}{filters(kind=="favorites")}<div class="filter-summary"><span id="result-count" role="status" aria-live="polite" data-i18n="loading">Loading names…</span><button type="button" id="clear-filters" data-i18n="search.clear">Clear filters</button></div><div class="names-grid catalogue-grid" id="catalogue-names"><div class="empty-state"><p data-i18n="loading">Loading names…</p></div></div><nav class="pagination" id="pagination" aria-label="Name pages" data-i18n-aria="search.pages" hidden></nav></div></section><aside class="ad-slot" data-ad-slot="catalogue-bottom" data-ad-type="sponsored" aria-hidden="true"></aside></main>'

def about(privacy=False):
    kind='privacy' if privacy else 'about'; title,desc=PAGE_COPY[kind]
    if privacy:
        content='<h2 data-i18n="privacy.storageTitle">What stays in your browser</h2><p data-i18n="privacy.storage">Your favorites, language, theme and seasonal preference are stored in LocalStorage on this device. They are not sent to a server. Clearing your browser’s site data resets them.</p><h2 data-i18n="privacy.shareTitle">Sharing is your choice</h2><p data-i18n="privacy.share">Sharing opens your device’s share sheet when available, or copies a link to your clipboard. We do not track what you share. External services follow their own privacy policies.</p><h2 data-i18n="privacy.adsTitle">No advertising, no accounts</h2><p data-i18n="privacy.ads">Nameora does not currently use advertising, analytics, cookies or registration. The site can be hosted on GitHub Pages; your hosting provider may process standard access logs.</p>'
    else:
        content='<h2 data-i18n="about.storyTitle">Every name has a story</h2><p data-i18n="about.story">Nameora brings together names from different languages and cultures in a calm, welcoming space. We believe finding a name should feel like discovery, not a task. Start with a little curiosity, give the wheel a spin, and see what speaks to you.</p><h2 data-i18n="about.dataTitle">Thoughtfully curated, honestly explained</h2><p data-i18n="about.data">The six separate catalogues are being researched. Each published membership has sources; uncertain records remain under review. Meanings and origins can vary between sources.</p><h2 data-i18n="about.languageTitle">One world, six languages</h2><p data-i18n="about.language">Explore in English, German, Spanish, French, Italian or Ukrainian. Your interface language is independent of the naming traditions you browse. Names themselves are never artificially translated.</p><h2 data-i18n="about.sourcesTitle">Sources & further reading</h2><p data-i18n="about.sources">Name meanings are based on established onomastic references. Consult Behind the Name and Oxford’s Dictionary of First Names for further context. Pronunciation guides are approximate English respellings; local pronunciation can differ.</p><p><a href="https://www.behindthename.com/" target="_blank" rel="noopener noreferrer">Behind the Name ↗</a> · <a href="https://www.oxfordreference.com/" target="_blank" rel="noopener noreferrer">Oxford Reference ↗</a></p>'
    return f'<main id="main">{page_hero(kind,title,desc)}<article class="about-content container">{content}</article></main>'

def static_catalogue_card(entry, translations, lang):
    meaning = escape(entry['meaning'][lang])
    meaning_html = f'<p class="meaning">{meaning}</p>' if meaning else ''
    gender = escape(translations[f'gender.{entry["gender"]}'])
    origin = escape(translations[f'origin.{entry["tradition"]}'])
    label = escape(translations['favorites.add'])
    view = escape(translations['detail.view'])
    name = escape(entry['name'])
    href = f'names/{entry["tradition"]}--{entry["id"]}.html'
    return f'<article class="name-card"><div class="name-card-top"><span class="origin-label"><span class="origin-dot {entry["gender"]}"></span>{origin}</span><button type="button" class="favorite-button" data-favorite="{entry["id"]}" aria-label="{label}: {name}">{icon("heart")}</button></div><h3><a href="{href}">{name}</a></h3>{meaning_html}<div class="name-card-bottom"><span class="gender-pill">{gender}</span><a class="text-link" href="{href}">{view}{icon("arrow-right")}</a></div></article>'


class LocalizedHTMLParser(HTMLParser):
    VOID_ELEMENTS = {'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}

    def __init__(self, translations):
        super().__init__(convert_charrefs=False)
        self.translations = translations
        self.output = []
        self.skipped = []

    def handle_starttag(self, tag, attrs):
        if self.skipped:
            if tag not in self.VOID_ELEMENTS:
                self.skipped.append(tag)
            return
        values = dict(attrs)
        html_key = values.get('data-i18n-html')
        text_key = values.get('data-i18n')
        for attr,key in (('aria-label','data-i18n-aria'),('title','data-i18n-title'),('placeholder','data-i18n-placeholder')):
            if values.get(key):
                values[attr] = self.translations[values[key]]
        if html_key or text_key:
            self.output.append(self.get_starttag_text())
            value = self.translations[html_key or text_key]
            self.output.append(value if html_key else escape(value))
            if tag not in self.VOID_ELEMENTS:
                self.skipped.append(tag)
            else:
                self.output.append(f'</{tag}>')
            return
        if any(key in values for key in ('data-i18n-aria','data-i18n-title','data-i18n-placeholder')):
            self.output.append('<' + tag + ''.join(
                f' {key}' if value is None else f' {key}="{escape(value, quote=True)}"'
                for key,value in attrs if key not in ('aria-label','title','placeholder')
            ) + ''.join(
                f' {key}="{escape(values[key], quote=True)}"'
                for key in ('aria-label','title','placeholder') if key in values
            ) + '>')
            return
        self.output.append(self.get_starttag_text())

    def handle_startendtag(self, tag, attrs):
        if not self.skipped:
            self.output.append(self.get_starttag_text())

    def handle_endtag(self, tag):
        if self.skipped:
            current = self.skipped.pop()
            if not self.skipped:
                self.output.append(f'</{tag}>')
            return
        self.output.append(f'</{tag}>')

    def handle_data(self, data):
        if not self.skipped:
            self.output.append(data)

    def handle_entityref(self, name):
        if not self.skipped:
            self.output.append(f'&{name};')

    def handle_charref(self, name):
        if not self.skipped:
            self.output.append(f'&#{name};')

    def handle_comment(self, data):
        if not self.skipped:
            self.output.append(f'<!--{data}-->')

    def handle_decl(self, decl):
        if not self.skipped:
            self.output.append(f'<!{decl}>')

    def localized(self, source):
        self.feed(source)
        if self.skipped:
            raise ValueError(f'Unclosed translated HTML element: {self.skipped[-1]}')
        return ''.join(self.output)


def normalize_name(value):
    value = ''.join(char for char in unicodedata.normalize('NFD', value) if unicodedata.category(char) != 'Mn')
    return value.casefold().replace('ß','ss').replace('ø','o').replace('ł','l').replace('đ','d').replace('æ','ae').replace('œ','oe').strip()


def static_card(n):
    meaning=(n.get('meaning') or {}).get('en','')
    meaning_html=f'<p class="meaning">{escape(meaning)}</p>' if meaning else ''
    return f'<article class="name-card"><div class="name-card-top"><span class="origin-label"><span class="origin-dot {n["gender"]}"></span>{escape(n["originLabels"]["en"].split(" · ")[0])}</span><button type="button" class="favorite-button" data-favorite="{n["id"]}" aria-label="Add to favorites: {escape(n["name"])}">{icon("heart")}</button></div><h3><a href="{n["id"]}.html">{escape(n["name"])}</a></h3>{meaning_html}<div class="name-card-bottom"><span class="gender-pill">{ {"girl":"Girl","boy":"Boy","unisex":"Unisex"}[n["gender"]] }</span><a class="text-link" href="{n["id"]}.html">Discover name{icon("arrow-right")}</a></div></article>'

def detail(n, all_names):
    name=escape(n['name']); meaning=escape((n.get('meaning') or {}).get('en','')); desc=escape((n.get('description') or {}).get('en','')); origin=escape((n.get('originLabels') or {}).get('en','')); pron=escape(n.get('pronunciation') or ''); etym=escape(((n.get('etymology') or {}).get('en')) or ''); gender=n['gender']; gender_label={'girl':'Girl','boy':'Boy','unisex':'Unisex'}[gender]
    related=sorted([x for x in all_names if x['id']!=n['id']],key=lambda x: (-(len(set(x['origin'])&set(n['origin']))*3+len(set(x['meaningCategories'])&set(n['meaningCategories']))+(2 if x['gender']==n['gender'] else 0)),x['name'].casefold()))[:4]
    related_html=''.join(static_card(x) for x in related)
    note=escape((n.get('meaningNote') or {}).get('en',''))
    pop=''
    if n.get('popularity'):
        pop='<br>'.join(f'#{p["rank"]} in { {"US":"United States","DE":"Germany","FR":"France"}[p["country"]] } ({p["year"]}) <a class="text-link" href="{escape(p["source"],quote=True)}" target="_blank" rel="noopener noreferrer">{escape(p["sourceName"])} ↗</a>'+ (f'<small class="detail-note">{escape(p["note"]["en"])}</small>' if p.get('note') else '') for p in n['popularity'])
    pronunciation_note=n.get('pronunciationLanguage','en')=='en' and bool(pron)
    return f'''<main id="main" data-name-id="{n['id']}"><section class="page-hero detail-hero"><div class="container"><div class="breadcrumb"><a href="../index.html" data-i18n="nav.discover">Discover</a>{icon('chevron-right')}<a href="../name-meanings.html" data-i18n="nav.meanings">Name meanings</a>{icon('chevron-right')}<span>{name}</span></div><div class="detail-heading"><div><p class="eyebrow" data-i18n="detail.eyebrow">A name with a story</p><h1>{name}</h1><p class="detail-meaning" id="detail-meaning" {'hidden' if not meaning else ''}>{f"“{meaning}”" if meaning else ''}</p><p class="detail-pronunciation" id="detail-pronunciation-heading" {'hidden' if not pron else ''}><span data-i18n="detail.pronunciation">Pronunciation</span>: <span id="detail-pronunciation-value">{pron}</span></p><p class="detail-note" id="detail-meaning-note" {'hidden' if not note else ''}>{note}</p></div><div class="detail-actions"><button type="button" class="button button-primary" data-favorite="{n['id']}">{icon('heart')}<span data-i18n="favorites.add">Add to favorites</span></button><button type="button" class="button button-secondary" data-share="{n['id']}">{icon('share')}<span data-i18n="share.name">Share name</span></button><button type="button" class="button button-secondary" data-pin="{n['id']}">{icon('share')}<span data-i18n="share.pin">Pin on Pinterest</span></button></div></div></div></section><section class="container detail-content"><article class="detail-panel"><section id="detail-description-section" {'hidden' if not desc else ''}><h2 data-i18n="detail.story">The story behind {name}</h2><p id="detail-description">{desc}</p></section><section id="detail-etymology-section" {'hidden' if not etym else ''}><h2 data-i18n="detail.etymology">Etymology & history</h2><p id="detail-etymology">{etym}</p></section></article><aside class="detail-panel"><h2 data-i18n="detail.atGlance">At a glance</h2><dl class="facts"><div><dt data-i18n="detail.gender">Gender</dt><dd id="detail-gender">{gender_label}</dd></div><div id="detail-origin-fact" {'hidden' if not origin else ''}><dt data-i18n="detail.origin">Language / origin</dt><dd id="detail-origin">{escape(origin)}</dd></div><div id="detail-pronunciation-fact" {'hidden' if not pron else ''}><dt data-i18n="detail.pronunciation">Pronunciation</dt><dd id="detail-pronunciation-fact-value">{pron}</dd></div><div id="detail-popularity-fact" {'hidden' if not pop else ''}><dt data-i18n="detail.popularity">Popularity</dt><dd id="detail-popularity">{pop}</dd></div></dl><p class="detail-note" id="detail-pronunciation-note" {'hidden' if not pronunciation_note else ''} data-i18n="detail.pronNote">Pronunciation is an approximate English respelling; local accents and traditions may differ.</p></aside></section><section class="section related-section"><div class="container"><div class="section-head"><div><p class="eyebrow" data-i18n="detail.more">Keep discovering</p><h2 class="section-title" data-i18n="detail.related">More names to love.</h2></div><a class="text-link" href="../name-meanings.html"><span data-i18n="browse.all">Browse all names</span>{icon('arrow-right')}</a></div><div class="names-grid" id="related-names">{related_html}</div></div></section><aside class="ad-slot" data-ad-slot="detail-bottom" data-ad-type="amazon" aria-hidden="true"></aside></main>'''

def static_detail_card(entry, translations, lang):
    meaning = escape(entry['meaning'][lang])
    meaning_html = f'<p class="meaning">{meaning}</p>' if meaning else ''
    gender = escape(translations[f'gender.{entry["gender"]}'])
    origin = escape(translations[f'origin.{entry["tradition"]}'])
    label = escape(translations['favorites.add'])
    view = escape(translations['detail.view'])
    name = escape(entry['name'])
    href = f'{entry["tradition"]}--{entry["id"]}.html'
    return f'<article class="name-card"><div class="name-card-top"><span class="origin-label"><span class="origin-dot {entry["gender"]}"></span>{origin}</span><button type="button" class="favorite-button" data-favorite="{entry["id"]}" aria-label="{label}: {name}">{icon("heart")}</button></div><h3><a href="{href}">{name}</a></h3>{meaning_html}<div class="name-card-bottom"><span class="gender-pill">{gender}</span><a class="text-link" href="{href}">{view}{icon("arrow-right")}</a></div></article>'

def safe_detail(n, translations, lang, related_entries):
    from urllib.parse import urlsplit
    name=escape(n['name'])
    tradition=n['tradition']
    meaning=escape(n['meaning'][lang])
    desc=escape(n['description'][lang])
    etym=escape(n['etymology'][lang])
    gender_label=escape(translations[f'gender.{n["gender"]}'])
    origin_label=escape(translations[f'origin.{tradition}'])
    sources_html=''.join(
        f'<li><a class="text-link" href="{escape(url,quote=True)}" target="_blank" rel="noopener noreferrer">{escape(urlsplit(url).netloc)} {idx} {icon("arrow-up-right")}</a></li>'
        for idx,url in enumerate(n['sources'],1)
    )
    related_html=''.join(static_detail_card(item,translations,lang) for item in related_entries)
    related_hidden='' if related_entries else ' hidden'
    return f'''<main id="main" data-name-id="{n['id']}" data-original-name="{escape(n['name'],quote=True)}"><section class="page-hero detail-hero"><div class="container"><div class="breadcrumb"><a href="../" data-i18n="nav.discover">Discover</a>{icon('chevron-right')}<a href="../name-meanings.html" data-i18n="nav.meanings">Name meanings</a>{icon('chevron-right')}<span>{name}</span></div><div class="detail-heading"><div><h1>{name}</h1><p id="detail-unavailable" data-i18n="detail.unavailable" hidden>This name is not available in the selected provisional catalogue.</p></div></div></div></section><div id="detail-available"><section class="container detail-content"><article class="detail-panel"><p id="detail-english-facts" data-i18n="detail.englishFacts" hidden>Meaning and etymology are currently available in English.</p><section class="detail-meaning-section"><h2 data-i18n="detail.meaning">Meaning</h2><p class="detail-meaning" id="detail-meaning">{meaning}</p></section><section id="detail-description-section"><p id="detail-description">{desc}</p></section><section id="detail-etymology-section"><h2 data-i18n="detail.etymology">Etymology & history</h2><p id="detail-etymology">{etym}</p></section><section><h2 data-i18n="detail.sources">Sources</h2><ul id="detail-sources">{sources_html}</ul></section><p id="detail-meaning-note" hidden></p></article><aside class="detail-panel"><h2 data-i18n="detail.atGlance">At a glance</h2><dl class="facts"><div><dt data-i18n="detail.gender">Gender</dt><dd id="detail-gender">{gender_label}</dd></div><div id="detail-origin-fact"><dt data-i18n="wheel.tradition">Naming tradition</dt><dd id="detail-origin">{origin_label}</dd></div><div id="detail-pronunciation-fact" hidden><dd id="detail-pronunciation-fact-value"></dd></div><div id="detail-popularity-fact" hidden><dd id="detail-popularity"></dd></div></dl><p id="detail-pronunciation-heading" hidden><span id="detail-pronunciation-value"></span></p><p id="detail-pronunciation-note" hidden></p><div class="detail-actions"><button type="button" class="button button-primary" data-favorite="{n['id']}">{icon('heart')}<span data-i18n="favorites.add">Add to favorites</span></button><button type="button" class="button button-secondary" data-share="{n['id']}">{icon('share')}<span data-i18n="share.name">Share name</span></button><button type="button" class="button button-secondary" data-pin="{n['id']}">{icon('share')}<span data-i18n="share.pin">Pin on Pinterest</span></button></div></aside></section><section class="section related-section" id="detail-related-section"{related_hidden}><div class="container"><h2 class="section-title" data-i18n="detail.related">More names to love.</h2><div class="names-grid" id="related-names">{related_html}</div></div></section></div></main>'''

def locale_path(lang, path):
    return path if lang == 'en' else f'{lang}/{path}'

def public_locale_path(lang, path):
    if path == 'index.html':
        return '' if lang == 'en' else f'{lang}/'
    return locale_path(lang, path)

def relative_locale_path(current_path, target_path):
    return Path(os.path.relpath(target_path, Path(current_path).parent)).as_posix()

def localized_meta(path, page, lang, translations, name=None):
    if name:
        tradition = translations[f'origin.{name["tradition"]}']
        title = translations['meta.catalogueDetailTitle'].format(name=name['name'],tradition=tradition)
        base_desc = translations['meta.catalogueDetailDescription'].format(name=name['name'],tradition=tradition).rstrip('.')
        meaning = (name.get('meaning') or {}).get(lang,'').strip()
        etym = (name.get('etymology') or {}).get(lang,'').strip()
        parts = [base_desc]
        if meaning:
            parts.append(f"{translations['detail.meaning']}: {meaning}.")
        if etym:
            parts.append(etym)
        return title, ' '.join(parts)
    if lang == 'en':
        return page[0], page[1]
    _,_,kind,key = page
    page_key = key if kind == 'catalogue' else kind
    if kind == 'home':
        return translations['meta.homeTitle'],translations['meta.homeDescription']
    return translations[f'page.{page_key}.title'],translations[f'page.{page_key}.description']

def html_page(path,title,desc,kind,body,name=None,lang='en',page_path=None,indexable=True,translations=None):
    page_path = page_path or locale_path(lang,path)
    route_prefix='../' if path.startswith('names/') else ''
    asset_prefix=route_prefix if lang=='en' else ('../../' if path.startswith('names/') else '../')
    canonical=DOMAIN+public_locale_path(lang,path)
    language_urls={code:relative_locale_path(page_path,locale_path(code,path)) for code in LANGUAGES}
    hreflang = ''.join(f'<link rel="alternate" hreflang="{code}" href="{DOMAIN}{public_locale_path(code,path)}">' for code in LANGUAGES) + f'<link rel="alternate" hreflang="x-default" href="{DOMAIN}{public_locale_path("en",path)}">' if indexable else ''
    locale_name={'en':'en_US','de':'de_DE','es':'es_ES','fr':'fr_FR','it':'it_IT','uk':'uk_UA'}[lang]
    robots='noindex, follow' if path=='favorites.html' else ('index,follow' if indexable else 'noindex,follow')
    schema={'@context':'https://schema.org','@type':'WebSite','name':'Nameora','url':DOMAIN,'description':desc,'potentialAction':{'@type':'SearchAction','target':DOMAIN+locale_path(lang,'name-meanings.html')+'?q={search_term_string}','query-input':'required name=search_term_string'},'inLanguage':lang}
    if name:
        schema={'@context':'https://schema.org','@type':'DefinedTerm','name':name['name'],'description':name['meaning'][lang] or (name.get('description') or {}).get(lang,''),'inDefinedTermSet':DOMAIN+locale_path(lang,'name-meanings.html'),'url':canonical,'inLanguage':lang}
    html=f'''<!doctype html>
<html lang="{lang}" data-theme="light"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="light dark"><meta name="theme-color" content="#285746"><title>{escape(title)}</title><meta name="description" content="{escape(desc)}"><link rel="canonical" href="{canonical}">{hreflang}<meta name="robots" content="{robots}"><meta property="og:type" content="{'article' if name else 'website'}"><meta property="og:site_name" content="Nameora"><meta property="og:title" content="{escape(title)}"><meta property="og:description" content="{escape(desc)}"><meta property="og:url" content="{canonical}"><meta property="og:image" content="{DOMAIN}assets/images/og-cover.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="Nameora — Find a Name. Discover Its Meaning."><meta name="pinterest:image" content="{DOMAIN}assets/images/pinterest-cover.png"><meta property="og:locale" content="{locale_name}"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{escape(title)}"><meta name="twitter:description" content="{escape(desc)}"><meta name="twitter:image" content="{DOMAIN}assets/images/og-cover.png"><meta name="twitter:image:alt" content="Nameora — Find a Name. Discover Its Meaning."><link rel="icon" href="{asset_prefix}assets/images/favicon.svg" type="image/svg+xml"><link rel="preload" href="{asset_prefix}assets/fonts/dm-sans-latin.woff2" as="font" type="font/woff2" crossorigin><link rel="preload" href="{asset_prefix}assets/fonts/lora-latin.woff2" as="font" type="font/woff2" crossorigin><link rel="stylesheet" href="{asset_prefix}assets/css/styles.css?v={"20261214-1" if path=="index.html" else "20261213-2"}"><script src="{asset_prefix}assets/js/theme.js"></script><script type="application/ld+json">{json.dumps(schema,ensure_ascii=False,separators=(',',':'))}</script></head><body data-page="{kind}" data-prefix="{asset_prefix}" data-route-prefix="{route_prefix}" data-locale="{lang}">{sprite()}{header(path,route_prefix,language_urls)}{body}{footer(route_prefix,path=='index.html')}<script type="module" src="{asset_prefix}assets/js/site.js?v={"20261214-1" if path=="index.html" else "20261213-5"}"></script></body></html>'''
    if path in PAGES and PAGES[path][2] in ('catalogue','favorites'):
        html=html.replace('assets/js/site.js?v=20261213-5','assets/js/site.js?v=20261218-1')
    if path == 'index.html':
        html=html.replace('assets/js/site.js?v=20261214-1','assets/js/site.js?v=20261215-1')
    if lang != 'en':
        if translations is None:
            translations=json.loads((ROOT/'data/translations'/f'{lang}.json').read_text(encoding='utf-8'))
        html=LocalizedHTMLParser(translations).localized(html)
    return html

def main():
    memberships=json.loads((ROOT/'data/names/catalogues.json').read_text(encoding='utf-8'))['catalogues']
    translations={lang:json.loads((ROOT/'data/translations'/f'{lang}.json').read_text(encoding='utf-8')) for lang in LANGUAGES}
    unique_names={(normalize_name(entry['name']),entry['gender']) for entries in memberships.values() for entry in entries}
    girl_count=sum(gender=='girl' for _,gender in unique_names)
    boy_count=sum(gender=='boy' for _,gender in unique_names)
    initial_names=[dict(entry,tradition='english') for entry in memberships['english'] if entry['gender']=='girl'][:4]
    scoped_paths=[]
    nonindexable={'unisex-names.html'}
    if not SHOW_POPULARITY_FEATURES:
        nonindexable.update({'unique-names.html','popular-names.html'})
    for lang in LANGUAGES:
        for path,page in PAGES.items():
            title,desc,kind,key=page
            page_kind=key if kind=='catalogue' else kind
            if kind=='home':
                body=home(sum(entry['gender']=='girl' for entry in memberships['english']),girl_count,boy_count,initial_names,translations[lang],lang)
            elif kind=='catalogue': body=catalogue(key)
            elif kind=='favorites': body=catalogue('favorites')
            elif kind in ('about','privacy'): body=about(kind=='privacy')
            translated_title,translated_desc=localized_meta(path,page,lang,translations[lang])
            page_path=locale_path(lang,path)
            page_html=html_page(
                path,translated_title,translated_desc,page_kind,body,
                lang=lang,page_path=page_path,indexable=path not in nonindexable,
                translations=translations[lang],
            )
            target=ROOT/page_path
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_text(page_html,encoding='utf-8')
    names_dir=ROOT/'names'; names_dir.mkdir(parents=True,exist_ok=True)
    for tradition,entries in memberships.items():
        for entry in entries:
            entry=dict(entry,tradition=tradition)
            display=entry['name']
            path=f"names/{tradition}--{entry['id']}.html"
            related_entries=[
                dict(other,tradition=tradition)
                for other in entries
                if other['id']!=entry['id'] and other['gender']==entry['gender']
            ][:4]
            for lang in LANGUAGES:
                localized_body=safe_detail(entry,translations[lang],lang,related_entries)
                page_title=f"{display}: {tradition.title()} Name Meaning & Origin | Nameora"
                page_desc=f"Discover {display} in the {tradition} naming tradition: {entry['etymology']['en']}"
                translated_title,translated_desc=localized_meta(path,(page_title,page_desc,'detail',None),lang,translations[lang],entry)
                page_path=locale_path(lang,path)
                page_html=html_page(
                    path,translated_title,translated_desc,'detail',localized_body,entry,
                    lang=lang,page_path=page_path,translations=translations[lang],
                )
                target=ROOT/page_path
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_text(page_html,encoding='utf-8')
            scoped_paths.append(path)
    for path in names_dir.glob('*.html'):
        if path.name in {f'{tradition}--{entry["id"]}.html' for tradition,entries in memberships.items() for entry in entries}:
            continue
        contents=path.read_text(encoding='utf-8')
        if not SHOW_POPULARITY_FEATURES:
            contents=re.sub(r'<a href="\.\./(?:unique|popular)-names\.html"[^>]*>.*?</a>','',contents)
        contents=re.sub(r'https://[^/"\s]+\.github\.io/nameora/',DOMAIN,contents)
        relative=path.relative_to(ROOT).as_posix()
        canonical=DOMAIN+relative
        contents=re.sub(r'(<link rel="canonical" href=")[^"]+(">)',rf'\g<1>{canonical}\g<2>',contents,count=1)
        contents=re.sub(r'(<meta property="og:url" content=")[^"]+(">)',rf'\g<1>{canonical}\g<2>',contents,count=1)
        path.write_text(contents,encoding='utf-8')
    paths=[path for path in PAGES if path not in nonindexable and path!='favorites.html'] + scoped_paths
    sitemap_paths=[public_locale_path(lang,path) for lang in LANGUAGES for path in paths]
    (ROOT/'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {DOMAIN}sitemap.xml\n',encoding='utf-8')
    today=datetime.now(timezone.utc).date().isoformat()
    sitemap='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'<url><loc>{DOMAIN}{p}</loc><lastmod>{today}</lastmod><changefreq>{"weekly" if not p or p.endswith("/") else "monthly"}</changefreq></url>\n' for p in sitemap_paths)+'</urlset>\n'
    (ROOT/'sitemap.xml').write_text(sitemap,encoding='utf-8')
    print(f'Built {len(PAGES)*len(LANGUAGES)} main pages and {len(scoped_paths)*len(LANGUAGES)} catalogue pages across {len(LANGUAGES)} languages ({girl_count} unique girl names, {boy_count} unique boy names).')

if __name__=='__main__': main()

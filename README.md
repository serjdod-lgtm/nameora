# NAMEORA

**Find a Name. Discover Its Meaning.**

A complete, responsive, multilingual baby-name discovery website. The site is static: HTML5, CSS3, vanilla JavaScript modules, JSON and browser LocalStorage. There is no React, Vue, Angular, Node.js application, database, account system, API key or paid service.

## Open the site

- Start a local HTTP server as described under [Local testing](#local-testing), then open the site in your browser.
- Start here: [`index.html`](index.html).
- The complete project archive is [`nameora.zip`](nameora.zip).
- Complete project inventory: [`FILES.md`](FILES.md).
- Test results and manual checklist: [`TESTING.md`](TESTING.md).

## What is included

- **800 distinct names:** 331 girl names, 326 boy names and 143 unisex names, across 44 origin codes. The 380-name expansion preserved the original 420 entries.
- **814 HTML pages:** 14 main pages and 800 static, shareable name-detail pages.
- **Six UI and content languages:** English (default), German, Spanish, French, Italian and Ukrainian. Original name spellings and accents are preserved.
- **Genuine random wheel:** girl/boy/all selection; Popular, Rare, International and Classic filters; winner aligned to the pointer; simultaneous spins prevented; spin again, exclude and reset exclusions.
- **Name details:** meaning, gender, origin, pronunciation guide, name-specific descriptions where verified, etymology when available, dated popularity where verified, and related names. Generic placeholder descriptions are omitted.
- **Catalogue:** accent-insensitive search; gender, origin and meaning filters; A–Z, Z–A and origin sorting; 12 names per page; URL-backed filter/search/pagination state.
- **Favorites:** save/remove across cards, wheel results and detail pages; persistent shortlist; copy and share list; clipboard fallback and native sharing where supported.
- **Sharing:** share individual names and open Pinterest’s real share flow. No account or posting is automated.
- **Preferences:** persisted language, light/dark theme and seasonal setting. Light is the default; the saved theme is restored before paint.
- **Seasonal touches:** optional calendar-based decorations for Christmas, Valentine’s Day, Easter, Halloween and New Year. The footer switch disables them.
- **SEO:** unique English titles/descriptions, canonical and Open Graph/Twitter metadata, JSON-LD, `sitemap.xml` and `robots.txt`.
- **Accessibility:** semantic landmarks, one H1 per page, keyboard navigation, visible focus, Escape handling, live feedback, reduced-motion support and contrast-tested light/dark themes.
- **Assets:** self-hosted fonts and SVG/PNG images; no runtime CDN dependency. Ad positions are reserved but hidden; no fake ads or affiliate links are rendered.

## Local testing

Use an HTTP server. Do not double-click `index.html`: browser ES modules and JSON `fetch()` require HTTP, and `file://` will not work reliably.

```bash
# From the project root, using Python 3
python3 -m http.server 3000 --bind 0.0.0.0
```

Open `http://localhost:3000/`. On Windows, the command may be `py -m http.server 3000`. Stop the server with `Ctrl+C`.

Run the dependency-free structural validator:

```bash
python3 tools/validate.py
```

The latest structural validation was run after the expansion to 800 names. The source file contains 471 name-specific reference mappings. All 380 added names have individual references; existing entries without individual citations were preserved.

Expected result:

```text
OK: 800 unique names, 14 main pages, 800 detail pages, 266 translation keys in 6 languages; source coverage 58.88% (minimum 58.0%); links, sitemap and metadata valid.
```

This structural check verifies every generated detail page and local link. The browser results in [`TESTING.md`](TESTING.md) are historical snapshots from before the expansion and do not claim that every name was individually browser-tested. Python is only a local-server and maintenance tool; the deployed website has no Python or Node.js runtime requirement.

For the complete automated audit—including live source-URL checks, reproducible generated-file checks and browser smoke tests—see the setup instructions in [`TESTING.md`](TESTING.md).

## Deployment status

The generator is currently configured with `https://serjdod-lgtm.github.io/nameora/` as its canonical base URL. A previous availability check reported a 404; hosting was not retested or troubleshot during this documentation phase. GitHub Pages and custom-domain publication remain deferred. Before publication, confirm the final public URL, set `NAMEORA_SITE_URL` to that verified URL, then rebuild and validate so canonical metadata and the sitemap match it.

## Edit and expand the data

### Name data

Edit [`data/names/names.json`](data/names/names.json), then run:

```bash
python3 tools/build_site.py
python3 tools/validate.py
```

The validator requires exactly 800 names. The generator creates a detail page for every name and removes stale generated detail pages when an ID is removed. Do not hand-edit files under `names/`; they are generated.

Each entry uses this shape (abbreviated):

```json
{
  "id": "amelia",
  "name": "Amelia",
  "gender": "girl",
  "origin": ["german", "english"],
  "pronunciation": "ah-MEE-lee-ah",
  "pronunciationLanguage": "en",
  "categories": ["popular", "classic", "international"],
  "meaningCategories": ["virtue"],
  "meaning": {"en": "Work; industrious", "de": "Arbeit; fleißig", "es": "Trabajo; laborioso", "fr": "Travail; industrieux", "it": "Lavoro; industrioso", "uk": "Праця; працьовитість"},
  "originLabels": {"en": "German · English", "de": "Deutsch · Englisch", "es": "Alemán · Inglés", "fr": "Allemand · Anglais", "it": "Tedesco · Inglese", "uk": "Німецьке · Англійське"},
  "description": {"en": "A localized description", "de": "…", "es": "…", "fr": "…", "it": "…", "uk": "…"},
  "etymology": {"en": "From Germanic amal, meaning ‘work’.", "de": "Aus germanisch amal, ‘Arbeit’.", "es": "Del germánico amal, ‘trabajo’.", "fr": "Du germanique amal, ‘travail’.", "it": "Dal germanico amal, ‘lavoro’.", "uk": "Від германського amal — ‘праця’."},
  "popularity": []
}
```

- `gender`: `girl`, `boy` or `unisex`.
- `id`: unique lowercase slug using letters, numbers and hyphens. Avoid collisions after accent removal (for example, do not add both `Leon` and `Léon` as separate IDs).
- `origin`: known origin-code array. Add corresponding `origin.<code>` keys to all languages if introducing a new code.
- `categories`: any of `popular`, `rare`, `international`, `classic`. These are editorial collections, not live statistical rankings.
- `meaningCategories`: `nature`, `light`, `strength`, `virtue`, `love`, `joy`, `faith`, `royalty`, `wisdom`, `beauty`, `peace`, `other`.
- `meaning`, `description` and `originLabels`: all six locale keys are required. If a meaning cannot be verified, leave all six `meaning` values empty; the detail card and name cards hide the empty field. Keep original name spelling in `name`.
- `etymology`: optional localized object (`en`, `de`, `es`, `fr`, `it`, `uk`) or `null` when unverified.
- `meaningNote`: optional localized object for ambiguity, such as Japanese kanji-dependent meanings.
- `popularity`: optional array of snapshots. Each entry has `country` (`US`, `DE` or `FR`), `year`, numeric `rank`, `source` URL, `sourceName` and optional localized `note`. Do not invent rankings.
- `pronunciationLanguage`: currently `en`; pronunciation guides are approximate English respellings, not IPA or audio. Leave `pronunciation` empty when a reliable guide is unavailable; the UI hides it.

If you add a new origin or meaning category, update the translation dictionary and the catalogue’s category list as appropriate. The validator checks IDs, normalized duplicates, locale completeness and known origin/category keys.

### UI translations

Edit the editable table in [`tools/build_translations.py`](tools/build_translations.py), then run:

```bash
python3 tools/build_translations.py
python3 tools/validate.py
```

This rewrites `data/translations/{en,de,es,fr,it,uk}.json`. Do not edit generated translation JSON separately unless you also update the table. The interface language is independent of a name’s origin.

### Sources and accuracy

[`data/names/sources.json`](data/names/sources.json) contains methodology, general references, official popularity references and name-specific references. Every name added in the 420-to-800 expansion has an individual reference. Dated popularity snapshots are shown only when available; otherwise the site explicitly says no verified ranking is available. Uncertain meanings are qualified or left empty rather than invented.

## Browser storage

- `nameora.favorites`: JSON array of saved name IDs.
- `nameora.excluded`: JSON array of wheel exclusions.
- `nameora.seasonal`: JSON boolean.
- `nameora.lang`: raw language code (`en`, `de`, `es`, `fr`, `it`, `uk`).
- `nameora.theme`: raw `light` or `dark`.

Data stays in the visitor’s browser and is not sent to a server. It is scoped to the current origin (scheme, host and port); different domains or ports have separate favorites. Clearing site data resets preferences. If LocalStorage is unavailable, favorites use an in-memory fallback for the current session.

## Limitations and launch notes

- Static English HTML is supplied for crawlers and direct links; selecting another language updates the interface and name content at runtime. There are no separate localized URL routes.
- Popular/Rare/International/Classic are editorial collections. Popularity snapshots are dated, not live; 36 names currently have verified snapshots.
- Pronunciation guides are approximate English respellings. They are not audio and can differ from local pronunciation.
- The site does not provide accounts, cross-device sync, analytics, advertising or affiliate monetization. Ad slots remain hidden and inactive.
- Native sharing depends on browser/device support; otherwise the site copies text/links. Pinterest opens its real share URL; no posting is automated or tested with an account.
- Automated accessibility scans are not a certification or a substitute for a manual screen-reader audit. Browser testing was performed in Chromium; Safari/Firefox were not tested here.
- The configured public base URL has not been verified as a working deployment; see [Deployment status](#deployment-status).

## Font licenses

DM Sans and Lora are self-hosted. Their SIL Open Font License files are included in `assets/fonts/DM-Sans-OFL.txt` and `assets/fonts/Lora-OFL.txt`.

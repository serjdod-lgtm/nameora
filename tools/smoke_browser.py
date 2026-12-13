#!/usr/bin/env python3
"""Run local browser smoke tests with the test-only Playwright dependency."""
from __future__ import annotations

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading
from typing import TYPE_CHECKING, BinaryIO

ROOT = Path(__file__).resolve().parent.parent
LANGUAGES = ('en', 'de', 'es', 'fr', 'it', 'uk')

if TYPE_CHECKING:
    from playwright.sync_api import Page


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_: object) -> None:
        return

    def copyfile(self, source: BinaryIO, outputfile: BinaryIO) -> None:
        try:
            super().copyfile(source, outputfile)
        except (BrokenPipeError, ConnectionAbortedError):
            return


def wait_for_ready(page: Page) -> None:
    page.wait_for_function(
        "document.documentElement.dataset.ready === 'true'",
        timeout=15000,
    )
    page.evaluate("() => document.fonts.ready.then(() => true)")


def assert_no_horizontal_overflow(page: Page, label: str) -> None:
    metrics = page.evaluate(
        "() => ({width: innerWidth, clientWidth: document.documentElement.clientWidth, "
        "scrollWidth: document.documentElement.scrollWidth})"
    )
    if metrics['scrollWidth'] > metrics['clientWidth']:
        raise AssertionError(
            f'{label} overflows horizontally at {metrics["width"]}px '
            f'(scrollWidth {metrics["scrollWidth"]}, clientWidth {metrics["clientWidth"]})'
        )


def main() -> int:
    try:
        from playwright.sync_api import Error as PlaywrightError
        from playwright.sync_api import sync_playwright
    except ImportError:
        print('Playwright is missing. Install it with: python -m pip install -r requirements-test.txt')
        return 1

    translations = {
        language: json.loads(
            (ROOT / 'data/translations' / f'{language}.json').read_text(encoding='utf-8')
        )
        for language in LANGUAGES
    }
    server = ThreadingHTTPServer(
        ('127.0.0.1', 0),
        partial(QuietHandler, directory=str(ROOT)),
    )
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    base_url = f'http://127.0.0.1:{server.server_port}'
    browser = None
    try:
        with sync_playwright() as playwright:
            try:
                browser = playwright.chromium.launch()
            except PlaywrightError as error:
                print(
                    'Chromium is unavailable. Install it with: '
                    'python -m playwright install chromium'
                )
                print(error)
                return 1
            context = browser.new_context(
                viewport={'width': 1440, 'height': 1000},
                reduced_motion='reduce',
            )
            page = context.new_page()
            browser_errors: list[str] = []
            page.on('pageerror', lambda error: browser_errors.append(str(error)))
            page.on(
                'console',
                lambda message: browser_errors.append(message.text)
                if message.type == 'error' else None,
            )
            page.on(
                'response',
                lambda response: browser_errors.append(
                    f'HTTP {response.status}: {response.url}'
                )
                if response.status >= 400 and response.url.startswith(base_url)
                else None,
            )
            page.on(
                'requestfailed',
                lambda request: browser_errors.append(
                    f'Failed request: {request.url} ({request.failure})'
                )
                if request.url.startswith(base_url) and request.failure != 'net::ERR_ABORTED'
                else None,
            )

            page.goto(f'{base_url}/index.html', wait_until='domcontentloaded')
            page.evaluate('localStorage.clear()')
            page.reload(wait_until='domcontentloaded')
            wait_for_ready(page)
            if page.locator('.trust-item strong').first.inner_text().strip() != '800':
                raise AssertionError('Homepage did not report all 800 names')
            page.locator('#home-names .name-card').first.wait_for()
            if page.locator('#home-names .name-card').count() != 4:
                raise AssertionError('Homepage featured-name cards did not load')
            for width in (1440, 390, 360, 320):
                page.set_viewport_size({'width': width, 'height': 900})
                assert_no_horizontal_overflow(page, 'homepage')
            print('PASS: homepage loads 800 names and has no overflow at desktop/mobile widths.')

            page.set_viewport_size({'width': 1440, 'height': 1000})
            page.locator('#home-names [data-favorite="amelia"]').click()
            if page.evaluate("JSON.parse(localStorage.getItem('nameora.favorites') || '[]')") != ['amelia']:
                raise AssertionError('Favorite was not persisted in LocalStorage')
            page.locator('#spin-wheel').click()
            page.locator('#wheel-result').wait_for(state='visible', timeout=10000)
            selected_id = page.locator('#name-wheel').get_attribute('data-selected-id')
            if not selected_id:
                raise AssertionError('Wheel did not record its selected name')
            if page.locator(f'#wheel-result a[href="names/{selected_id}.html"]').count() != 1:
                raise AssertionError('Wheel result does not link to the selected detail page')
            print('PASS: favorites persist and the wheel produces a matching detail link.')

            page.goto(f'{base_url}/name-meanings.html', wait_until='domcontentloaded')
            wait_for_ready(page)
            page.locator('#name-search').fill('chloe')
            if page.locator('#catalogue-names .name-card').count() != 1:
                raise AssertionError('Catalogue accent-insensitive search did not return one match')
            if 'Chloé' not in page.locator('#catalogue-names').inner_text():
                raise AssertionError('Catalogue search returned the wrong name')
            for language in LANGUAGES:
                page.locator('#language-button').click()
                page.locator(f'#language-menu [data-language="{language}"]').click()
                page.wait_for_function(
                    "(language) => document.querySelector('#language-code').textContent === language",
                    arg=language.upper(),
                )
                actual = page.locator('[data-i18n="nav.discover"]').first.inner_text().strip()
                expected = translations[language]['nav.discover']
                if actual != expected:
                    raise AssertionError(
                        f'{language} navigation translation mismatch: {actual!r} != {expected!r}'
                    )
            print('PASS: catalogue search works and all six interface languages render.')

            page.goto(f'{base_url}/favorites.html', wait_until='domcontentloaded')
            wait_for_ready(page)
            if page.locator('#catalogue-names .name-card').count() != 1:
                raise AssertionError('Favorites page did not restore the saved name')
            if 'Amelia' not in page.locator('#catalogue-names').inner_text():
                raise AssertionError('Favorites page restored an unexpected name')
            print('PASS: favorites page restores the saved name after navigation.')

            page.goto(f'{base_url}/names/amelia.html', wait_until='domcontentloaded')
            wait_for_ready(page)
            if page.locator('#main[data-name-id="amelia"] h1').inner_text().strip() != 'Amelia':
                raise AssertionError('Name detail page did not render Amelia')
            for width in (1440, 390, 360, 320):
                page.set_viewport_size({'width': width, 'height': 900})
                assert_no_horizontal_overflow(page, 'detail page')
            print('PASS: detail page loads and has no overflow at desktop/mobile widths.')

            if browser_errors:
                details = '\n'.join(browser_errors[:20])
                raise AssertionError(f'Browser errors or failed local resources:\n{details}')
            print('PASS: no browser console errors, page errors, or failed local resources.')
            context.close()
            browser.close()
            browser = None
    finally:
        if browser is not None:
            browser.close()
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=5)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

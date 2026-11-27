"""Testy strony w przeglądarce (Playwright + Chromium) z symulowanym odtwarzaczem YouTube.

Uruchom po `python tools/build.py`:
    python tools/test_app.py
Opcjonalnie CHROME_PATH=/ścieżka/do/chrome, żeby użyć zainstalowanej przeglądarki.
Zrzuty ekranu trafiają do shots/.
"""
import functools
import http.server
import os
import pathlib
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIST = ROOT / 'dist'
SHOTS = ROOT / 'shots'
PORT = int(os.environ.get('TEST_PORT', '8765'))
MOCK = (ROOT / 'tools' / 'mock_yt.js').read_text(encoding='utf-8')
URL = f'http://127.0.0.1:{PORT}/index.html'

if not (DIST / 'index.html').exists():
    sys.exit('Brak dist/index.html – najpierw uruchom python tools/build.py')


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


server = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), functools.partial(QuietHandler, directory=str(DIST)))
threading.Thread(target=server.serve_forever, daemon=True).start()
SHOTS.mkdir(exist_ok=True)
results = []


def check(name, cond, extra=''):
    results.append(bool(cond))
    print(('PASS ' if cond else 'FAIL ') + name + (f'  [{extra}]' if extra and not cond else ''), flush=True)


def until(page, js, timeout=15000):
    try:
        page.wait_for_function(js, timeout=timeout)
        return True
    except Exception:
        return False


def setup(ctx):
    ctx.route('https://www.youtube.com/iframe_api',
              lambda r: r.fulfill(status=200, content_type='text/javascript', body=MOCK))
    ctx.route('https://fonts.googleapis.com/**', lambda r: r.abort())
    ctx.route('https://fonts.gstatic.com/**', lambda r: r.abort())


launch = {'args': ['--no-sandbox']}
if os.environ.get('CHROME_PATH'):
    launch['executable_path'] = os.environ['CHROME_PATH']

with sync_playwright() as p:
    browser = p.chromium.launch(**launch)
    ctx = browser.new_context(viewport={'width': 1440, 'height': 900})
    setup(ctx)
    page = ctx.new_page()
    errors = []
    page.on('console', lambda m: errors.append(m.text) if m.type == 'error' and 'ERR_FAILED' not in m.text else None)
    page.on('pageerror', lambda e: errors.append('PAGEERROR ' + str(e)))

    # Plan progresji
    page.goto(URL)
    check('plan: nagłówek', until(page, "document.querySelector('#vPlan h1')?.textContent.includes('ścieżka z nagraniami')"))
    check('plan: 15 etapów', page.locator('.stg').count() == 15)
    check('spis: 30 technik i 10 modułów',
          page.locator('#nav a[data-r^="t/"]').count() == 30 and page.locator('#nav a[data-r^="m/"]').count() == 10)
    page.screenshot(path=str(SHOTS / 'plan_desktop.png'))

    # Pierwsza technika i odtwarzacz
    page.click('.cta .btn.primary')
    check('start prowadzi do pierwszej techniki', until(page, "location.hash === '#t/punkt-mocy'"))
    check('odtwarzacz utworzony z zakresem 84–258',
          until(page, "window.__ytCalls && JSON.stringify(__ytCalls[0]) === JSON.stringify(['new','KoTG-0_smTE',84,258])"))
    check('3 fragmenty i 10 podpowiedzi',
          page.locator('#clipTabs button').count() == 3 and page.locator('#list .row').count() == 10)
    check('pierwsza podpowiedź widoczna od startu', 'Punkt mocy' in page.inner_text('#tipTxt'))
    check('odtwarzacz gotowy', until(page, 'window.__ytPlayer && __ytPlayer.s === 5'))
    page.screenshot(path=str(SHOTS / 'item_desktop.png'))

    page.click('#bPlay')
    check('podpowiedzi przesuwają się z czasem',
          until(page, "+(document.querySelector('#list .row[aria-current=true]')?.dataset.i) >= 1"))
    check('przycisk pokazuje Pauza', until(page, "document.getElementById('bPlay').textContent === 'Pauza'", 5000))
    page.locator('#list .row').nth(6).click()
    check('klik w podpowiedź: skok i właściwy tekst',
          until(page, "__ytCalls.some(c => c[0] === 'seek' && c[1] === 181.05) && "
                      "document.getElementById('tipTxt').textContent.includes('Obciąż punkt mocy')", 5000))
    page.click('#bPlay')
    until(page, '__ytPlayer.s === 2', 5000)
    t0 = page.evaluate('__ytPlayer.t')
    page.click('#bBack')
    check('−3 s cofa o 3 sekundy',
          until(page, f"(() => {{ const s = __ytCalls.filter(c => c[0] === 'seek').pop(); return s && Math.abs(s[1] - ({t0} - 3)) < 0.6; }})()", 5000),
          t0)
    page.click('[data-rate="0.5"]')
    check('tempo 0,5×', until(page, "__ytCalls.some(c => c[0] === 'rate' && c[1] === 0.5)", 3000))
    page.click('[data-rate="1"]')
    page.screenshot(path=str(SHOTS / 'item_playing.png'))

    page.locator('#clipTabs button').nth(1).click()
    check('zakładka fragmentu ładuje 6IUF 88–182',
          until(page, "__ytCalls.some(c => c[0] === 'load' && c[1] === '6IUF1HrYUJ8' && c[2] === 88 && c[3] === 182) && "
                      "document.querySelectorAll('#list .row').length === 5", 5000))
    check('adres pamięta fragment', page.evaluate('location.hash') == '#t/punkt-mocy/1')

    # Postęp i nawigacja
    page.click('#status button[data-s="2"]')
    check('status Opanowane widoczny w spisie',
          until(page, "!!document.querySelector('#nav a[data-r=\"t/punkt-mocy\"] .dot.s2') && "
                      "document.getElementById('progTxt').textContent.includes('Opanowane 1 z 30')", 3000))
    page.click('#nextLink')
    check('Następna technika: fragment wczytany bez autostartu',
          until(page, "location.hash === '#t/krawedz-tarcie' && "
                      "__ytCalls.some(c => c[0] === 'cue' && c[1] === 'KoTG-0_smTE' && c[2] === 258 && c[3] === 453)", 5000))
    check('tytuł strony', page.title().startswith('Krawędziowanie i tarcie'))

    # Pętla i koniec fragmentu
    page.evaluate("location.hash = '#t/stopy-przed-rekami'")
    until(page, "__ytCalls.some(c => c[0] === 'cue' && c[1] === 'zxW-b2pFu5U' && c[2] === 271)", 5000)
    page.click('#bPlay')
    check('pętla wraca na początek fragmentu', until(page, "__ytCalls.some(c => c[0] === 'seek' && c[1] === 271)", 20000))
    page.click('#bLoop')
    check('bez pętli zatrzymuje się na końcu',
          until(page, "[0, 2].includes(__ytPlayer.s) && __ytPlayer.t >= 309 && "
                      "document.getElementById('time').textContent.split(' / ')[1] === '5:10'", 20000),
          page.inner_text('#time'))

    # Moduł bez transkrypcji, przycięcie do długości filmu
    page.evaluate("location.hash = '#m/deska'")
    check('moduł: notka o rozdziałach', until(page, "!document.getElementById('chNote').hidden", 5000))
    check('koniec fragmentu przycięty do długości filmu',
          until(page, "document.getElementById('time').textContent.endsWith('5:30')", 8000), page.inner_text('#time'))
    check('moduł: nagłówki Jak to wdrożyć i Cel',
          page.inner_text('#howH') == 'Jak to wdrożyć' and page.inner_text('#nextH') == 'Cel')

    # Źródła, trwałość postępu, wszystkie pozycje
    page.evaluate("location.hash = '#zrodla'")
    check('źródła: 22 filmy', until(page, "document.querySelectorAll('.srclist > li').length === 22", 5000))
    page.reload()
    check('postęp przetrwał przeładowanie', until(page, "!!document.querySelector('#nav a[data-r=\"t/punkt-mocy\"] .dot.s2')", 5000))
    routes = page.evaluate('[...document.querySelectorAll("#nav a[data-r]")].map(a => a.dataset.r).filter(r => r.includes("/"))')
    for r in routes:
        page.evaluate(f'location.hash = "#{r}"')
        page.wait_for_timeout(50)
    check('wszystkie 40 pozycji otwierają się bez błędów', len(routes) == 40 and not errors, f'{len(routes)} pozycji, błędy: {errors[:3]}')

    # Ciemny motyw
    dctx = browser.new_context(viewport={'width': 1440, 'height': 900}, color_scheme='dark')
    setup(dctx)
    dark = dctx.new_page()
    dark.goto(URL + '#t/hak-pieta')
    until(dark, 'window.__ytPlayer && __ytPlayer.s === 5', 8000)
    dark.screenshot(path=str(SHOTS / 'item_dark.png'))

    # Telefon
    mctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    setup(mctx)
    mob = mctx.new_page()
    mob.goto(URL)
    until(mob, "!!document.querySelector('#vPlan h1')", 5000)
    over = mob.evaluate('document.scrollingElement.scrollWidth - innerWidth')
    check('telefon: plan bez poziomego przewijania', over <= 0, over)
    check('telefon: spis zwinięty', not mob.evaluate('document.getElementById("toc").open'))
    mob.screenshot(path=str(SHOTS / 'plan_mobile.png'))
    mob.click('#tocSum')
    mob.click('#nav a[data-r="t/flagowanie"]')
    check('telefon: wybór techniki zamyka spis',
          until(mob, "location.hash === '#t/flagowanie' && !document.getElementById('toc').open", 5000))
    over = mob.evaluate('document.scrollingElement.scrollWidth - innerWidth')
    check('telefon: technika bez poziomego przewijania', over <= 0, over)
    mob.screenshot(path=str(SHOTS / 'item_mobile.png'))

    # Plik otwarty z dysku
    fctx = browser.new_context()
    setup(fctx)
    fpage = fctx.new_page()
    fpage.goto((DIST / 'index.html').as_uri())
    check('plik z dysku pokazuje instrukcję', fpage.locator('#fileBanner').is_visible())
    browser.close()

server.shutdown()
passed = sum(results)
print(f'\n{passed}/{len(results)} OK')
sys.exit(0 if passed == len(results) else 1)

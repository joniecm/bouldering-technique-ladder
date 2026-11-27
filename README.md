# Technika wspinaczkowa – ścieżka z nagraniami

Jednostronicowa aplikacja z 30 technikami w trzech poziomach i 10 modułami treningowymi na podstawie playlisty Lattice Training [„Improve Climbing Technique”](https://www.youtube.com/playlist?list=PLiZDfsSZ2zD0XvyD2SQzrCzzOFdU7uc06). Fragmenty filmów odtwarzają się z YouTube, a podpowiedzi pojawiają się pod obrazem w chwili, gdy dzieje się to, co opisują. Postęp zapisuje się w przeglądarce.

## Struktura

| Ścieżka | Co zawiera |
|---|---|
| `src/shell.html` | szablon strony: HTML, CSS i logika odtwarzacza |
| `src/data1.js` | poziomy, lista filmów i techniki poziomu 1 |
| `src/data2.js` | techniki poziomów 2 i 3 |
| `src/data3.js` | moduły treningowe i plan etapami |
| `tools/build.py` | składa stronę do `dist/index.html` |
| `tools/check.js` | sprawdza składnię i dane (zakresy fragmentów, kolejność podpowiedzi, plan) |
| `tools/test_app.py`, `tools/mock_yt.js` | testy w Chromium z symulowanym odtwarzaczem YouTube |
| `.github/workflows/pages.yml` | pipeline: build → walidacja → testy → wdrożenie |

## Pipeline

- **Push na `main`:** build, walidacja danych, testy w przeglądarce, a potem wdrożenie na GitHub Pages.
- **Pull request:** build, walidacja i testy, bez wdrożenia.
- **Ręcznie:** zakładka Actions → „Strona na GitHub Pages” → Run workflow.

Zrzuty ekranu z testów (komputer, telefon, tryb ciemny) są w artefakcie `zrzuty-ekranu` każdego uruchomienia.

## Pierwsze wdrożenie

1. Utwórz repozytorium na GitHubie. Na darmowym koncie GitHub Pages działa tylko w repozytorium publicznym.
2. Włącz Pages ze źródłem „GitHub Actions”: **Settings → Pages → Build and deployment → Source: GitHub Actions**.
   Z terminala to samo robi (podmień `OWNER/REPO`):
   ```bash
   gh api -X POST repos/OWNER/REPO/pages -f build_type=workflow
   ```
3. Wypchnij kod:
   ```bash
   git init -b main
   git add .
   git commit -m "Technika wspinaczkowa: strona i pipeline GitHub Pages"
   git remote add origin git@github.com:OWNER/REPO.git
   git push -u origin main
   ```
4. Po kilku minutach strona będzie pod adresem `https://OWNER.github.io/REPO/`. Link pojawia się też w podsumowaniu joba „Wdrożenie na GitHub Pages”.

Jeśli wypchniesz kod przed włączeniem Pages, job wdrożenia się nie powiedzie. Wtedy włącz Pages (krok 2) i kliknij **Re-run failed jobs**.

## Lokalnie

```bash
python3 tools/build.py
node tools/check.js
python3 -m http.server -d dist 8000      # potem http://localhost:8000
```

Testy w przeglądarce:

```bash
python3 -m pip install -r tools/requirements.txt
python3 -m playwright install chromium
python3 tools/test_app.py
```

Plik `dist/index.html` otwarty prosto z dysku (file://) nie odtworzy filmów, bo YouTube wymaga strony serwowanej przez http(s). Linki „Otwórz na YouTube” działają zawsze.

## Edycja treści

Każda technika w `src/data*.js` ma fragmenty (`clips`) w formacie:

```js
{ v: 'ID_FILMU', a: 84, b: 258, n: 'Nazwa zakładki', tips: [
  [84, 'i', 'Tekst podpowiedzi'],   // [sekunda, rodzaj, tekst]
] }
```

Rodzaje podpowiedzi: `i` – kontekst, `k` – klucz, `o` – dobrze, `b` – błąd, `l` – patrz. Fragment z `ch: 1` pochodzi z filmu bez transkrypcji, więc jego podpowiedzi oznaczają rozdziały filmu. Po zmianie zrób push na `main`, a pipeline sprawdzi dane, przetestuje stronę i ją wdroży.

## Uwagi

- Odtwarzacz to oficjalny osadzony YouTube. Pasek przewijania i skróty klawiszowe są wyłączone, ale tytuł i przycisk odtwarzania po najechaniu myszą pokazuje YouTube – jego zasady nie pozwalają ich zasłonić.
- Filmy należą do Lattice Training. Podpowiedzi, opisy, ćwiczenia i plan to własne streszczenia po polsku.
- Postęp zapisuje się w pamięci przeglądarki osobno dla każdego adresu i urządzenia.

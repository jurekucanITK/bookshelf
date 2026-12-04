# 002 Napredek branja: tehnični načrt

## Kontekst

US-09 (spec `docs/specs/002-napredek-branja/spec.md`) ni implementirana. Stolpca `edition_id` (FK na `editions`, `SET NULL`) in `current_page` ter omejitev `current_page_check` (`current_page >= 0`) v `reading_sessions` že obstajajo (`backend/app/models.py`, `ReadingSession`), prav tako `Edition.page_count` (`page_count > 0`). Manjkata API in uporabniški vmesnik. Po ADR 0008 je branje vezano na delo (`ReadingEntry`), število strani pa na izdajo, zato napredek hranimo na tekočem branju (`ReadingSession` z `finished_at IS NULL`, `ReadingEntry.open_session`), ki kaže na izbrano izdajo.

## Pristop

- Napredek je podvir statusa branja, zato gre v obstoječi router `reading` kot `PUT /reading/{work_id}/progress`, enako kot `/reading/{work_id}/review` iz specifikacije 001. Endpoint deluje na tekočem branju dela in vrne `ReadingEntryOut`, ki ga frontend že hrani.
- `PUT` je popolna zamenjava napredka: pošlje se izbrana izdaja in stran **ali** odstotek. Če ni ne strani ne odstotka, se stran izbriše. Tako zamenjava izdaje (frontend pošlje samo novo `edition_id`) izbriše vpisano stran brez posebne veje v kodi.
- Odstotek se pretvori v stran na backendu z novo čisto funkcijo `percent_to_page` v `backend/app/services/progress.py` (`Decimal`, zaokroževanje `ROUND_HALF_UP`, da je 50 % od 349 = 175; Pythonov `round` bi dal 174). Shrani se samo `current_page`.
- Pravila preveri backend: obseg strani in odstotka ter izključnost obeh Pydantic shema (422); izdaja istega dela in vidna uporabniku, stran ≤ `page_count`, odstotek samo pri znanem `page_count` endpoint (422); tekoče branje s statusom "trenutno berem" endpoint (409); lastništvo poizvedba po `user.id` (404). `current_page_check` v bazi ostane zadnja varovalka.
- Vnaprejšnja izbira izdaje: `set_reading_status` ob začetku **novega** branja nastavi `edition_id` na izdajo tega dela iz uporabnikove knjižnice (nazadnje dodan izvod). Uporabnik jo lahko zamenja.
- Zaključeno branje: `PUT .../progress` vrne 409, `PATCH /reading/sessions/{id}` pa napredka ne sprejema (shema `ReadingSessionUpdate` ostane brez teh polj), zato ga ni mogoče spreminjati. Ob statusu "prebrano" ostaneta `edition_id` in `current_page` zaključenega branja shranjena.
- Frontend: nova komponenta `ReadingProgress` znotraj `ReadingStatusPicker`, prikazana samo pri tekočem branju s statusom `reading`. Logika (povzetek napredka, sestava zahteve, izbira izdaj, zadnja stran, sporočila napak) gre v čiste funkcije v `frontend/src/progress.js`.

## API

Vsi endpointi zahtevajo prijavo (`get_current_user`) in delajo samo z vnosi prijavljenega uporabnika.

### `PUT /reading/{work_id}/progress`

Nastavi izdajo in stran tekočega branja (popolna zamenjava).

- Vhod `ReadingProgressUpdate`:
  - `edition_id`: `int | None` (brez izdaje je dovoljena samo stran),
  - `page`: `int | None`, `ge=0`,
  - `percent`: `Decimal | None`, `ge=0`, `le=100`, `decimal_places=2`; sprejme število ali niz,
  - `model_validator`: `page` in `percent` hkrati → 422.
- Izhod `200`: `ReadingEntryOut` (tekoče branje v `sessions` ima `edition_id`, `current_page` in `edition`).
- Napake:
  - `404 "No reading status for this book"`: uporabnik za delo nima vnosa branja (brez statusa, neobstoječe delo ali vnos drugega uporabnika; isto sporočilo kot pri `/review`),
  - `409 "not_reading"`: vnos obstaja, a status ni `reading` ali ni tekočega branja (ključ v snake_case, frontend se odloča po njem),
  - `422 "Edition does not belong to this book"`: izdaja ne obstaja, pripada drugemu delu ali uporabniku ni vidna (ni `approved` in je ni dodal sam; isto pravilo kot `add_to_library`),
  - `422 "Page cannot be greater than the number of pages"`: `page` > `edition.page_count`,
  - `422 "Percent needs an edition with a known number of pages"`: `percent` brez izdaje ali pri izdaji z `page_count = None`,
  - `422` (Pydantic): `page < 0`, `percent` izven 0–100 ali ni število, `page` in `percent` hkrati; `IntegrityError` ob `commit` (`current_page_check`) se ujame z `db.rollback()` in vrne 422.

### Spremenjeni obstoječi odgovori

- `ReadingSessionOut` dobi `edition_id: int | None`, `current_page: int | None` in `edition: EditionOut | None` (frontend iz nje vzame `page_count` in podatke za izbiro, tudi za izdajo, ki je ni med potrjenimi v `BookDetail`). S tem jih vračajo `GET /reading/{work_id}`, `PUT /reading/{work_id}`, `PUT /reading/{work_id}/review`, `GET /reading` (prek `ReadingItemOut`) in `PATCH /reading/sessions/{id}`. Javni profil (`users`) teh shem ne uporablja, zato napredek tam ni viden (izven obsega).
- `PUT /reading/{work_id}` (`set_reading_status`): pri začetku novega branja (`reading` brez tekočega) se `edition_id` nastavi na izdajo iz knjižnice. Vhod, izhod in napake ostanejo enaki.

## Backend

- `backend/app/services/progress.py` (nova): `percent_to_page(percent: Decimal, page_count: int) -> int` = `(percent * page_count / 100).quantize(Decimal(1), ROUND_HALF_UP)`; docstring slovenski brez šumnikov.
- `backend/app/schemas.py`, razdelek `# Branje`:
  - nova shema `ReadingProgressUpdate` (polja in meje kot zgoraj, `model_validator(mode="after")` za izključnost; uvoz `model_validator` v istem urejanju),
  - `ReadingSessionOut` dobi `edition_id`, `current_page`, `edition: EditionOut | None` (`EditionOut` je že definiran višje v datoteki).
- `backend/app/routers/reading.py`:
  - `set_progress(work_id, data: ReadingProgressUpdate, user, db)` (`PUT /{work_id}/progress`, `response_model=ReadingEntryOut`): `_entry(...)` → 404; `entry.status != ReadingStatus.reading` ali `entry.open_session is None` → 409 `not_reading`; izdaja prek `_progress_edition(db, user, work_id, edition_id)` → 422; pretvorba odstotka s `percent_to_page`; preverjanje zgornje meje; nastavi `session.edition_id` in `session.current_page` (`None`, če ni ne strani ne odstotka); `commit` z ujetim `IntegrityError` → 422; `refresh`; vrne `entry`,
  - pomožna `_progress_edition(...)`: `db.get(Edition, id)`, preveri `work_id` in vidnost (`EditionStatus.approved` ali `added_by_user_id == user.id`),
  - pomožna `_owned_edition_id(db, user, work_id) -> int | None`: `LibraryBook` uporabnika z `Edition.work_id == work_id`, `order_by(LibraryBook.added_at.desc(), LibraryBook.id.desc())`, prvi,
  - `set_reading_status` izračuna `_owned_edition_id(...)` samo, ko status je `reading` in tekočega branja ni, ter ga poda `_update_sessions(entry, status, day, edition_id=None)`, ki ga nastavi na novo `ReadingSession`; ostale veje `_update_sessions` se ne spremenijo,
  - `list_reading`: `selectinload(ReadingEntry.sessions).joinedload(ReadingSession.edition)`, da prikaz izdaje ne povzroči poizvedbe na vsako branje,
  - `update_session` in `delete_session` se ne spremenita; `main.py` se ne spreminja (router je že registriran).
- `backend/tests/conftest.py`: fixture `paged_edition` (druga izdaja dela iz `edition` s `page_count=349`), ker jo uporablja večina testov napredka. Obstoječe fixture ostanejo nespremenjene.

## Frontend

- `frontend/src/progress.js` (nova, čiste funkcije):
  - `canTrackProgress(status, session)`: `true` samo za `"reading"` in tekoče branje (`finished_at === null`),
  - `progressSummary(currentPage, pageCount)` → `{ page, total, percent, remaining }`; `percent = Math.round(page / total * 100)`, `remaining = total - page`; brez `pageCount` sta `total`, `percent` in `remaining` `null`; brez strani `null`,
  - `progressPayload(editionId, mode, value)` → `{ edition_id, page }` ali `{ edition_id, percent }`; prazna vrednost → samo `{ edition_id }` (izbriše stran),
  - `editionChoices(bookEditions, sessionEdition)`: izdaje dela iz `BookDetail` in izdaja branja, brez podvojitev,
  - `editionLabel(edition, workTitle)`: npr. `"Tor, 2006 · 541 pages"` ali `"... · pages unknown"`,
  - `isLastPage(page, pageCount)`: `true`, ko je `pageCount` znan in `page === pageCount`,
  - `progressErrorMessage(error)`: 409 `not_reading` → "You can only track progress while reading.", 422 → `error.message` iz API-ja (sporočila so že berljiva), sicer "Could not save. Please try again.".
- `frontend/src/components/ReadingProgress.jsx` (nova): props `workId`, `session`, `editions`, `workTitle`, `onChange(updatedEntry)`, `onLastPage()`.
  - Prikaz (AC-5): "Page 175 of 349 · 50% · 174 pages left" in tanka vrstica napredka; brez `page_count` samo "Page 175"; brez strani "No page yet".
  - Izbira izdaje (AC-2): `<select>` z `editionChoices`, privzeto `session.edition_id` (backend ga je ob začetku nastavil iz knjižnice), možnost "Edition not selected". Ob zamenjavi pri vpisani strani `window.confirm("Changing the edition clears your current page.")`, nato `PUT` s samo `edition_id`.
  - Vnos (AC-3, AC-4): preklop "Page" / "%"; "%" je onemogočen, ko izdaja nima `page_count`. `<input type="number" min="0" max={page_count ali 100}>`, gumb "Save". Klic `apiFetch(`/reading/${workId}/progress`, { method: "PUT", body: progressPayload(...) })`, napake prek `progressErrorMessage`.
  - Zadnja stran (AC-6): po uspešnem shranjevanju, če `isLastPage(updated current_page, page_count)`, pokliče `onLastPage()`.
  - Slog: Tailwind razredi kot v `ReadingStatusPicker` in `ReviewForm` (`border-line`, `bg-paper`, `bg-accent`, `text-muted`).
- `frontend/src/components/ReadingStatusPicker.jsx`: nov prop `editions` in `workTitle`; pod seznamom branj `{canTrackProgress(current, openSession) && <ReadingProgress ... onChange={(v) => setEntry({ key, value: v })} onLastPage={...} />}`. `onLastPage` odpre obstoječi `DatesForm` v `Modal` z naslovom "You reached the last page", namigom "Mark this book as read?" in datumom zaključka (privzeto danes); "Save" pokliče obstoječi `save("read", day)`, zapiranje okna pusti status "trenutno berem" (obstoječi postopek, AC-6).
- `frontend/src/pages/BookPage.jsx`: `<ReadingStatusPicker workId={book.id} editions={book.editions} workTitle={book.title} />` (edina sprememba).

## Testi

Backend v `backend/tests/test_api.py` (fixture `client`, `user`, `edition`, nova `paged_edition`) in `backend/tests/test_services.py`, frontend v `frontend/src/progress.test.js`. Status se v pripravi nastavi prek API-ja (`PUT /reading/{work_id}` z `{"status": "reading"}`); izdaja drugega dela, izvod v knjižnici in tuj vnos se pripravijo prek `db` ali `POST /library`, kjer gre.

| AC | Backend (pytest) | Frontend (Vitest) |
|---|---|---|
| AC-1 samo tekoče branje "trenutno berem" | `test_progress_while_reading_is_saved` (200, `current_page` v tekočem branju), `test_progress_for_want_to_read_returns_409` (`detail == "not_reading"`), `test_progress_for_read_book_returns_409` (zaključeno branje), `test_progress_without_reading_status_returns_404` | `it('canTrackProgress dovoli napredek samo pri tekocem branju')` |
| AC-2 izdaja tega dela, vnaprejšnja izbira, zamenjava izbriše stran | `test_progress_accepts_edition_of_same_work`, `test_progress_rejects_edition_of_other_work` (422), `test_start_reading_preselects_owned_edition` (`POST /library` → `PUT status reading` → `edition_id` izvoda), `test_progress_edition_change_clears_page` | `it('editionChoices zdruzi izdaje dela in izdajo branja brez podvojitev')`, `it('progressPayload brez vrednosti poslje samo izdajo')` |
| AC-3 odstotek → stran, zaokroženo | `test_progress_percent_is_converted_to_page` (50 pri 349 → 175), `test_progress_rejects_percent_above_100` (422), `test_progress_rejects_page_and_percent_together` (422); v `test_services.py`: `test_percent_to_page_rounds_half_up` (50 % od 349 → 175) | `it('progressPayload poslje stran ali odstotek')` |
| AC-4 meje strani, brez izdaje ali `page_count` samo stran | `test_progress_rejects_negative_page` (422), `test_progress_rejects_page_above_page_count` (350 pri 349 → 422), `test_progress_without_edition_accepts_any_page` (`edition_id: null`, stran 5000 → 200), `test_progress_without_page_count_rejects_percent` (fixture `edition`, ki nima `page_count` → 422) | – |
| AC-5 prikaz strani, vseh strani, odstotka, preostanka | `test_reading_status_returns_progress` (`GET /reading/{work_id}`: `current_page`, `edition.page_count`) | `it('progressSummary izracuna odstotek in preostale strani')`, `it('progressSummary brez stevila strani vrne samo stran')` |
| AC-6 zadnja stran, potrditev ali ne | `test_progress_last_page_keeps_reading_status` (stran 349 → status ostane `reading`), `test_finishing_keeps_last_page` (nato `PUT status read` → branje zaključeno, `current_page == 349`; nadaljnji `PUT .../progress` → 409) | `it('isLastPage prepozna zadnjo stran samo pri znanem stevilu strani')` |
| AC-7 tuji podatki | `test_progress_of_other_user_returns_404` (drug uporabnik ima tekoče branje istega dela, prijavljeni nima vnosa → 404, `current_page` drugega v bazi nespremenjen), `test_progress_of_other_user_is_not_returned` (`GET /reading/{work_id}` vrne `null`) | `it('progressErrorMessage prevede napake API v sporocila')` |

Prikaz vnosa (AC-1 v UI), prikaz napredka (AC-5) in vprašanje ob zadnji strani (AC-6) se po konvenciji ne testirajo na ravni komponente; pokrivajo jih `canTrackProgress`, `progressSummary` in `isLastPage`.

## Kaj se ne spreminja

- `backend/app/models.py` in `backend/alembic/versions/`: brez sprememb in brez nove migracije; `edition_id`, `current_page`, `current_page_check` in `page_count` že obstajajo.
- `backend/app/main.py`, `update_session`, `delete_session`, `ReadingSessionUpdate`, uvoz iz Goodreadsa (`goodreads_import.py` ustvari branja brez izdaje, kar ostane veljavno).
- Odvisnosti (`requirements*.txt`, `package.json`), nastavitve linterjev, Docker, CI in `.env*`.
- `docs/01`–`docs/07` in ADR-ji (posodobitev `docs/03` z novim endpointom in `docs/07` predlagam ločeno, po potrditvi).
- Izven obsega po spec: napredek na `ReadingPage` in javnem profilu, zgodovina napredka, urejanje `page_count`, napredek pri zaključenih branjih.

## Preverjanje

1. `docker start bookshelf-test-db`, nato lint in testi backenda in frontenda z ukazi iz AGENTS.md; vse zeleno, obstoječi testi nespremenjeni.
2. `docker compose up --build`: v `http://localhost:8000/docs` je viden `PUT /reading/{work_id}/progress`; na strani knjige v knjižnici "Currently reading" vnaprej izbere izdajo iz knjižnice; vpis 50 % pri 349 straneh pokaže "Page 175 of 349 · 50% · 174 pages left"; zamenjava izdaje izbriše stran; vpis zadnje strani odpre okno za "prebrano", zapiranje ga pusti pri "trenutno berem"; pri statusu "Read" vnosa ni.

## Odločitve

1. Če ima uporabnik v knjižnici več izdaj istega dela, se vnaprej izbere izdaja nazadnje dodanega izvoda.
2. Vprašanje ob zadnji strani uporabi obstoječe okno za zaključek z datumom (en korak: datum + "Save"), ne ločenega `window.confirm` pred njim, ker spec zahteva "po obstoječem postopku".
3. Odstotek sprejme največ dve decimalki (`decimal_places=2`), vmesnik pa ponuja cela števila.
4. Izdaje, ki jih je uporabnik dodal sam in še čakajo na potrditev, so v izbiri samo, če so že izbrane na branju (npr. iz knjižnice), ker `BookDetail` vrača samo potrjene izdaje. Backend jih sprejme.

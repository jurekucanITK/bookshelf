# 002 Napredek branja: naloge

Naloge izhajajo iz `plan.md` in so v vrstnem redu izvedbe. Vsaka naloga je en commit na veji funkcionalnosti; testi so v isti nalogi kot koda, ki jo testirajo.

Backend testi posamezne naloge se poženejo z:

```bash
docker start bookshelf-test-db
docker compose run --rm -e DATABASE_URL=postgresql://postgres:postgres@host.docker.internal:5433/bookshelf_test backend sh -c "pip install -q -r requirements-dev.txt && ruff check . && pytest -k 'progress or percent or preselect or finishing'"
```

Frontend testi z:

```bash
docker compose run --rm frontend sh -c "npm run lint && npm run test:coverage"
```

## Backend

### T1 Vpis strani in izbira izdaje tekočega branja

- [x] Endpoint `PUT /reading/{work_id}/progress` za izdajo in stran (brez odstotka), odgovor z napredkom v `ReadingSessionOut`.
- **Datoteke:**
  - `backend/app/schemas.py`: nova shema `ReadingProgressUpdate` (`edition_id: int | None`, `page: int | None` z `ge=0`); `ReadingSessionOut` dobi `edition_id`, `current_page` in `edition: EditionOut | None`.
  - `backend/app/routers/reading.py`: `set_progress` (popolna zamenjava: brez strani se `current_page` nastavi na `None`); 404 `"No reading status for this book"` brez vnosa, 409 `"not_reading"` pri statusu, ki ni `reading`, ali brez tekočega branja; pomožna `_progress_edition` (izdaja istega dela in vidna uporabniku, sicer 422 `"Edition does not belong to this book"`); 422 `"Page cannot be greater than the number of pages"`; `IntegrityError` → `rollback` in 422; v `list_reading` `selectinload(ReadingEntry.sessions).joinedload(ReadingSession.edition)`.
  - `backend/tests/conftest.py`: fixture `paged_edition` (druga izdaja dela iz `edition` s `page_count=349`).
  - `backend/tests/test_api.py`: testi spodaj.
- **AC:** AC-1, AC-2 (izbira in zamenjava izdaje), AC-4 (meje strani), AC-5 (podatki v odgovoru).
- **Končano, ko** gredo skozi:
  - AC-1: `test_progress_while_reading_is_saved`, `test_progress_for_want_to_read_returns_409`, `test_progress_for_read_book_returns_409`, `test_progress_without_reading_status_returns_404`,
  - AC-2: `test_progress_accepts_edition_of_same_work`, `test_progress_rejects_edition_of_other_work`, `test_progress_edition_change_clears_page`,
  - AC-4: `test_progress_rejects_negative_page`, `test_progress_rejects_page_above_page_count`, `test_progress_without_edition_accepts_any_page`,
  - AC-5: `test_reading_status_returns_progress`,
  - in obstoječi testi ostanejo zeleni.
- **Commit:** `feat: endpoint za vpis strani tekočega branja`

### T2 Vpis napredka v odstotkih

- [x] Čista funkcija za pretvorbo odstotka v stran (`ROUND_HALF_UP`) in polje `percent` v endpointu iz T1.
- **Datoteke:**
  - `backend/app/services/progress.py` (nova): `percent_to_page(percent: Decimal, page_count: int) -> int`.
  - `backend/app/schemas.py`: `ReadingProgressUpdate` dobi `percent: Decimal | None` (`ge=0`, `le=100`, `decimal_places=2`) in `model_validator`, ki zavrne `page` in `percent` hkrati.
  - `backend/app/routers/reading.py`: `set_progress` pretvori odstotek s `percent_to_page`; brez izdaje ali pri `page_count = None` 422 `"Percent needs an edition with a known number of pages"`.
  - `backend/tests/test_services.py` in `backend/tests/test_api.py`: testi spodaj.
- **AC:** AC-3, AC-4 (odstotek brez znanega števila strani).
- **Končano, ko** gredo skozi:
  - AC-3: `test_percent_to_page_rounds_half_up` (50 % od 349 → 175), `test_progress_percent_is_converted_to_page`, `test_progress_rejects_percent_above_100`, `test_progress_rejects_page_and_percent_together`,
  - AC-4: `test_progress_without_page_count_rejects_percent`,
  - in testi iz T1 ostanejo zeleni.
- **Commit:** `feat: vpis napredka branja v odstotkih`

### T3 Vnaprejšnja izbira izdaje iz knjižnice

- [x] `set_reading_status` ob začetku novega branja nastavi `edition_id` na izdajo nazadnje dodanega izvoda tega dela iz uporabnikove knjižnice (odločitev 1 v `plan.md`).
- **Datoteke:**
  - `backend/app/routers/reading.py`: pomožna `_owned_edition_id(db, user, work_id)`; `_update_sessions` dobi parameter `edition_id=None` in ga nastavi samo na novo `ReadingSession`; ostale veje ostanejo enake.
  - `backend/tests/test_api.py`: test spodaj.
- **AC:** AC-2 (izdaja iz knjižnice je izbrana vnaprej).
- **Končano, ko** gre skozi `test_start_reading_preselects_owned_edition` (`POST /library` → `PUT /reading/{work_id}` s `{"status": "reading"}` → tekoče branje ima `edition_id` izvoda) in obstoječi testi statusa branja ostanejo zeleni.
- **Commit:** `feat: vnaprejšnja izbira izdaje iz knjižnice ob začetku branja`

### T4 Zadnja stran, zaključeno branje in tuji podatki

- [x] Testi, da zadnja stran ne spremeni statusa, da zaključeno branje ohrani stran in ga ni mogoče več spreminjati ter da tuji vnosi niso dostopni. Koda se ne spreminja (vedenje izhaja iz T1 in obstoječega `set_reading_status`); če kateri test pade, se popravi koda v `reading.py`.
- **Datoteke:**
  - `backend/tests/conftest.py`: fixture `other_reading` (uporabnik `other-uid` s tekočim branjem dela iz `paged_edition` na strani 50), ker jo uporabljata oba testa AC-7.
  - `backend/tests/test_api.py`: testi spodaj.
- **AC:** AC-6, AC-7.
- **Končano, ko** gredo skozi:
  - AC-6: `test_progress_last_page_keeps_reading_status` (stran 349 → status ostane `reading`), `test_finishing_keeps_last_page` (`PUT` statusa `read` → `current_page == 349`, nadaljnji `PUT .../progress` → 409),
  - AC-7: `test_progress_of_other_user_returns_404` (`current_page` drugega uporabnika v bazi ostane nespremenjen), `test_progress_of_other_user_is_not_returned` (`GET /reading/{work_id}` vrne `null`).
- **Commit:** `test: napredek ob zaključku branja in dostop do tujega napredka`

## Frontend

### T5 Čiste funkcije za napredek branja

- [x] Nova datoteka s funkcijami `canTrackProgress`, `progressSummary`, `progressPayload`, `editionChoices`, `editionLabel`, `isLastPage` in `progressErrorMessage` ter testi zanje.
- **Datoteke:** `frontend/src/progress.js`, `frontend/src/progress.test.js`.
- **AC:** AC-1, AC-2, AC-3, AC-5, AC-6, AC-7.
- **Končano, ko** gredo skozi:
  - AC-1: `it('canTrackProgress dovoli napredek samo pri tekocem branju')`,
  - AC-2: `it('editionChoices zdruzi izdaje dela in izdajo branja brez podvojitev')`, `it('editionLabel opise izdajo z zalozbo, letom in stevilom strani')`, `it('progressPayload brez vrednosti poslje samo izdajo')`,
  - AC-3: `it('progressPayload poslje stran ali odstotek')`,
  - AC-5: `it('progressSummary izracuna odstotek in preostale strani')`, `it('progressSummary brez stevila strani vrne samo stran')`,
  - AC-6: `it('isLastPage prepozna zadnjo stran samo pri znanem stevilu strani')`,
  - AC-7: `it('progressErrorMessage prevede napake API v sporocila')`,
  - in `npm run lint` ne javi napak.
- **Commit:** `feat: pomožne funkcije za napredek branja`

### T6 Napredek branja na strani knjige

- [ ] Komponenta `ReadingProgress` (prikaz "Page 175 of 349 · 50% · 174 pages left" z vrstico napredka, izbira izdaje z `editionChoices` in opozorilom ob zamenjavi pri vpisani strani, vnos strani ali odstotka, kjer je "%" onemogočen brez `page_count`) in njena vključitev v `ReadingStatusPicker` samo pri `canTrackProgress(current, openSession)`.
- **Datoteke:**
  - `frontend/src/components/ReadingProgress.jsx` (nova),
  - `frontend/src/components/ReadingStatusPicker.jsx`: nova props `editions` in `workTitle`, prikaz `ReadingProgress` pod seznamom branj, `onChange` posodobi `entry`,
  - `frontend/src/pages/BookPage.jsx`: `ReadingStatusPicker` dobi `editions={book.editions}` in `workTitle={book.title}`.
- **AC:** AC-1 (vnosa ni pri drugem statusu), AC-2, AC-3, AC-4, AC-5.
- **Končano, ko** lint, Vitest in build ostanejo zeleni in ročni preizkus v aplikaciji (`docker compose up --build`) pokaže: vnos samo pri "Currently reading"; pri knjigi v knjižnici je ob začetku branja izbrana njena izdaja; vpis 50 % pri 349 straneh pokaže "Page 175 of 349 · 50% · 174 pages left" tudi po osvežitvi strani; zamenjava izdaje po potrditvi izbriše stran; pri izdaji brez števila strani je "%" onemogočen in prikazana je samo stran; stran nad številom strani prikaže sporočilo napake.
- **Commit:** `feat: vnos in prikaz napredka branja na strani knjige`

### T7 Vprašanje ob zadnji strani

- [ ] Ko shranjena stran doseže število strani izdaje (`isLastPage`), `ReadingStatusPicker` odpre obstoječe okno za zaključek z naslovom "You reached the last page", namigom "Mark this book as read?" in datumom zaključka; "Save" pokliče `save("read", day)`, zapiranje okna pusti status "trenutno berem" (odločitev 2 v `plan.md`).
- **Datoteke:**
  - `frontend/src/components/ReadingProgress.jsx`: po uspešnem shranjevanju pokliče `onLastPage()`,
  - `frontend/src/components/ReadingStatusPicker.jsx`: `onLastPage` nastavi `prompt` z `DatesForm`.
- **AC:** AC-6.
- **Končano, ko** lint ostane zelen in ročni preizkus pokaže: vpis zadnje strani odpre okno; "Save" spremeni status v "Read" in zaključi branje s shranjeno zadnjo stranjo; zapiranje okna pusti "Currently reading" z vpisano zadnjo stranjo; pri izdaji brez števila strani se okno ne odpre.
- **Commit:** `feat: vprašanje o zaključku branja ob zadnji strani`

## Preverjanje

### T8 Končno preverjanje

- [ ] Lint, testi in build iz AGENTS.md ter ročni preizkus iz razdelka Preverjanje v `plan.md`; potrditvena polja nalog T1–T8 se označijo kot opravljena.
- **Datoteke:** `docs/specs/002-napredek-branja/tasks.md` (samo potrditvena polja; popravki napak gredo v commit naloge, ki jo zadevajo, ali v ločen `fix:` commit).
- **AC:** AC-1 do AC-7.
- **Končano, ko:**
  1. backend: `ruff check .` in celoten `pytest` (brez `-k`) sta zelena, obstoječi testi niso spremenjeni ali izbrisani,
  2. frontend: `npm run lint`, `npm run test:coverage` in `npm run build` so zeleni,
  3. `docker compose up --build`: v `http://localhost:8000/docs` je viden `PUT /reading/{work_id}/progress`; na strani knjige v knjižnici "Currently reading" vnaprej izbere izdajo iz knjižnice; vpis 50 % pri 349 straneh pokaže "Page 175 of 349 · 50% · 174 pages left"; zamenjava izdaje izbriše stran; vpis zadnje strani odpre okno za "prebrano", zapiranje ga pusti pri "trenutno berem"; pri statusu "Read" vnosa ni,
  4. vsak AC ima vsaj en zelen test (preslikava v razdelku Testi v `plan.md`),
  5. `git diff main --stat` ne vsebuje `backend/app/models.py`, `backend/alembic/versions/` ali drugih zaščitenih datotek iz AGENTS.md.
- **Commit:** `docs: končno preverjanje napredka branja`

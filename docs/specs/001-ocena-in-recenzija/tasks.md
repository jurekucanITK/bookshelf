# 001 Ocena in recenzija: naloge

Naloge izhajajo iz `plan.md` in so v vrstnem redu izvedbe. Vsaka naloga je en commit na veji funkcionalnosti; testi so v isti nalogi kot koda, ki jo testirajo.

Backend testi posamezne naloge se poženejo z:

```bash
docker start bookshelf-test-db
docker compose run --rm -e DATABASE_URL=postgresql://postgres:postgres@host.docker.internal:5433/bookshelf_test backend sh -c "pip install -q -r requirements-dev.txt && ruff check . && pytest -k review"
```

Frontend testi z:

```bash
docker compose run --rm frontend sh -c "npm run lint && npm run test:coverage"
```

## Backend

### T1 Shranjevanje ocene in recenzije

- [x] Sheme in endpoint `PUT /reading/{work_id}/review` z validacijo ocene, recenzije in statusa.
- **Datoteke:**
  - `backend/app/schemas.py`: uvoz `Decimal` in `Annotated`; nova shema `ReviewUpdate` (`rating` 0–5, `multiple_of=Decimal("0.25")`; `review` `max_length=5000`); `ReadingEntryOut` dobi `rating` in `review`.
  - `backend/app/routers/reading.py`: `set_review`; 404 `"No reading status for this book"` brez vnosa, 409 `"not_read"` pri statusu, ki ni `read`, prazna recenzija se shrani kot `None`, `IntegrityError` → `rollback` in 422.
  - `backend/tests/test_api.py`: testi spodaj.
- **AC:** AC-1, AC-2, AC-3, AC-4.
- **Končano, ko** gredo skozi:
  - AC-1: `test_review_for_read_book_is_saved`, `test_review_for_unread_book_returns_409`, `test_review_without_reading_status_returns_404`,
  - AC-2: `test_review_accepts_quarter_step_rating`, `test_review_rejects_rating_between_steps`, `test_review_rejects_rating_above_five`,
  - AC-3: `test_rating_without_review_is_saved`, `test_review_without_rating_is_saved`, `test_review_accepts_5000_characters`, `test_review_rejects_5001_characters`,
  - AC-4: `test_review_save_again_overwrites_previous`,
  - in obstoječi testi ostanejo zeleni.
- **Commit:** `feat: endpoint za oceno in recenzijo dela`

### T2 Ohranitev ob menjavi statusa in tuji podatki

- [x] Testi, da se ocena in recenzija ohranita ob menjavi statusa in da tuji vnosi niso dostopni. Koda endpointov se ne spreminja (vedenje izhaja iz T1 in obstoječega `set_reading_status`); če kateri test pade, se popravi koda v `reading.py`.
- **Datoteke:**
  - `backend/tests/conftest.py`: fixture `other_entry` (uporabnik `other-uid`, vnos `read` za delo iz `edition`, `rating=Decimal("4.00")`, `review="Not yours"`).
  - `backend/tests/test_api.py`: testi spodaj.
- **AC:** AC-6, AC-7.
- **Končano, ko** gredo skozi:
  - AC-6: `test_review_kept_after_status_change` (read → ocena → reading → GET ima oceno → read → GET ima oceno),
  - AC-7: `test_review_of_other_user_is_not_returned` (GET vrne `null`), `test_review_update_of_other_user_returns_404` (vrednost drugega uporabnika v bazi ostane `4.00` in `"Not yours"`).
- **Commit:** `test: ohranitev ocene ob menjavi statusa in dostop do tujih ocen`

### T3 Brisanje ocene in recenzije

- [x] Endpoint `DELETE /reading/{work_id}/review`, ki nastavi `rating` in `review` na `None`, status in branja ostanejo; vrne 204, brez vnosa 404.
- **Datoteke:**
  - `backend/app/routers/reading.py`: `clear_review`.
  - `backend/tests/test_api.py`: testi spodaj.
- **AC:** AC-5, AC-7.
- **Končano, ko** gredo skozi:
  - AC-5: `test_review_delete_keeps_book_read` (204; GET: `status == "read"`, `rating` in `review` sta `None`, branja ostanejo),
  - AC-7: `test_review_delete_of_other_user_returns_404` (ocena drugega uporabnika v bazi ostane).
- **Commit:** `feat: brisanje ocene in recenzije`

## Frontend

### T4 Čiste funkcije za oceno in recenzijo

- [x] Nova datoteka s funkcijami `RATING_OPTIONS`, `formatRating`, `canReview`, `REVIEW_MAX_LENGTH`, `reviewCounter` (šteje kodne točke), `reviewPayload` in `reviewErrorMessage` ter testi zanje.
- **Datoteke:** `frontend/src/review.js`, `frontend/src/review.test.js`.
- **AC:** AC-1, AC-2, AC-3, AC-5.
- **Končano, ko** gredo skozi:
  - AC-1: `it('canReview dovoli oceno samo pri statusu prebrano')`,
  - AC-2: `it('RATING_OPTIONS vsebuje ocene od 0 do 5 v korakih po 0.25')`, `it('formatRating odstrani odvecne nicle')`,
  - AC-3: `it('reviewCounter steje znake in oznaci predolgo recenzijo')`, `it('reviewCounter steje emoji kot en znak')`, `it('reviewPayload prazno recenzijo in oceno poslje kot null')`,
  - AC-5: `it('reviewErrorMessage prevede napake API v sporocila')`,
  - in `npm run lint` ne javi napak.
- **Commit:** `feat: pomožne funkcije za oceno in recenzijo`

### T5 Obrazec za oceno in recenzijo na strani knjige

- [x] Komponenta `ReviewForm` (prikaz ocene in recenzije, urejanje z drsnikom 0–5 s korakom 0,25, izpisom izbrane vrednosti `★ 3.75 / 5` in potrditvenim poljem "No rating", ki drsnik onemogoči, ter `<textarea>` s števcem `used / 5000`, brisanje s potrditvijo) in njena vključitev v `ReadingStatusPicker` samo pri `canReview(current)`. `RATING_OPTIONS` iz T4 nadomesti čista funkcija `toApiRating` (odločitev 2 v `plan.md`).
- **Datoteke:**
  - `frontend/src/components/ReviewForm.jsx` (nova),
  - `frontend/src/review.js` in `frontend/src/review.test.js`: `toApiRating` namesto `RATING_OPTIONS`, testa `it('toApiRating pretvori vrednost drsnika v oceno za API')` in `it('toApiRating zaokrozi na korak 0.25 in omeji na 0 do 5')` (AC-2),
  - `frontend/src/components/ReadingStatusPicker.jsx`: prikaz `ReviewForm` pod seznamom branj, `onChange` posodobi `entry`.
- **AC:** AC-1 (obrazca ni pri drugem statusu), AC-2 (drsnik in `toApiRating`), AC-3 (števec znakov), AC-4, AC-5, AC-6 (ponoven prikaz po vrnitvi na "Read").
- **Končano, ko** lint, Vitest in build ostanejo zeleni in ročni preizkus v aplikaciji (`docker compose up --build`) pokaže: obrazec samo pri statusu "Read"; drsnik se premika v korakih po 0,25 in ob njem se izpiše izbrana vrednost; "No rating" drsnik onemogoči in shrani recenzijo brez ocene; shranjena ocena in recenzija se prikažeta po osvežitvi strani; števec se ob več kot 5000 znakih obarva rdeče in "Save" je onemogočen; "Delete" po potrditvi odstrani oceno in recenzijo, status ostane "Read"; po menjavi na "Currently reading" in nazaj na "Read" se ocena prikaže znova.
- **Commit:** `feat: obrazec za oceno in recenzijo na strani knjige`

### T6 Opozorilo ob odstranitvi statusa

- [ ] Ko ima vnos oceno ali recenzijo, potrditveno okno ob "Clear" opozori, da se izbrišeta tudi ocena in recenzija; brez potrditve se nič ne zgodi.
- **Datoteke:** `frontend/src/components/ReadingStatusPicker.jsx`.
- **AC:** AC-5 (uporabnik oceno izbriše samo namenoma); odločitev 1 v `plan.md`.
- **Končano, ko** lint ostane zelen in ročni preizkus pokaže: pri knjigi z oceno "Clear" odpre okno z opozorilom, "Cancel" pusti status in oceno, "OK" odstrani status; pri knjigi brez ocene se "Clear" obnaša kot prej.
- **Commit:** `feat: opozorilo ob odstranitvi statusa z oceno`

## Preverjanje

### T7 Končno preverjanje

- [ ] Lint in testi iz AGENTS.md ter ročni preizkus iz razdelka Preverjanje v `plan.md`.
- **Datoteke:** brez sprememb (popravki napak gredo v commit naloge, ki jo zadevajo, ali v ločen `fix:` commit).
- **AC:** AC-1 do AC-7.
- **Končano, ko:**
  1. backend: `ruff check .` in celoten `pytest` (brez `-k`) sta zelena, obstoječi testi niso spremenjeni ali izbrisani,
  2. frontend: `npm run lint` in `npm run test:coverage` sta zelena,
  3. `docker compose up --build`: v `http://localhost:8000/docs` sta vidna `PUT` in `DELETE /reading/{work_id}/review`; na strani knjige s statusom "Read" je obrazec, pri drugih statusih ga ni; po menjavi na "Currently reading" in nazaj na "Read" se ocena prikaže znova,
  4. vsak AC ima vsaj en zelen test (preslikava v razdelku Testi v `plan.md`),
  5. `git diff main --stat` ne vsebuje `backend/app/models.py`, `backend/alembic/versions/` ali drugih zaščitenih datotek iz AGENTS.md.

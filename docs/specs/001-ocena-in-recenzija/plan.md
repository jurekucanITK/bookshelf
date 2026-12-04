# 001 Ocena in recenzija: tehnični načrt

## Kontekst

US-08 (spec `docs/specs/001-ocena-in-recenzija/spec.md`) ni implementirana. Stolpca `rating` (`Numeric(3,2)`) in `review` (`Text`) v `reading_entries` ter omejitvi `rating_check` in `review_check` že obstajajo (`backend/app/models.py`, `ReadingEntry`), manjkata API in uporabniški vmesnik. Po ADR 0008 sta ocena in recenzija vezani na delo (`Work`), zato ju hranimo v obstoječem `ReadingEntry` (en vnos na `user_id` + `work_id`).

## Pristop

- Ocena in recenzija sta del statusa branja, zato ju dodamo v obstoječi router `reading` kot podvir `/reading/{work_id}/review` (nastavi, izbriše) in ju vračamo v obstoječi shemi `ReadingEntryOut`. Branje gre prek obstoječega `GET /reading/{work_id}`, nov GET ni potreben.
- Pravila preveri backend: obseg in korak ocene ter dolžino recenzije Pydantic shema (422), status "prebrano" endpoint (409), lastništvo poizvedba po `user.id` (404). `CheckConstraint` v bazi ostane zadnja varovalka.
- `set_reading_status` ne spreminja `rating` in `review`, zato ostaneta shranjena ob menjavi statusa (AC-6) brez dodatne kode, samo s testom.
- Na frontendu nova komponenta `ReviewForm` znotraj `ReadingStatusPicker`, ki že hrani vnos branja; prikaže se samo pri statusu `read`. Logika (možne ocene, prikaz ocene, števec znakov, sestava zahteve) gre v čisto funkcijo `frontend/src/review.js`.

## API

Vsi endpointi zahtevajo prijavo (`get_current_user`) in delajo samo z vnosom prijavljenega uporabnika.

### `PUT /reading/{work_id}/review`

Nastavi oceno in recenzijo (popolna zamenjava: obe polji se prepišeta s poslanima vrednostma).

- Vhod `ReviewUpdate`:
  - `rating`: `Decimal | None`, `ge=0`, `le=5`, `multiple_of=Decimal("0.25")`; sprejme število ali niz (`3.75`, `"3.75"`),
  - `review`: `str | None`, `max_length=5000`; prazen niz ali samo presledki se shrani kot `null`.
- Izhod `200`: `ReadingEntryOut` (z novima poljema `rating` in `review`; `rating` se vrne kot niz, npr. `"3.75"`, `"5.00"`).
- Napake:
  - `404 "No reading status for this book"`: uporabnik za delo nima vnosa branja (delo brez statusa, neobstoječe delo ali vnos drugega uporabnika; isto sporočilo kot `DELETE /reading/{work_id}`),
  - `409 "not_read"`: vnos obstaja, status ni `read` (ključ v snake_case, ker se frontend odloča po njem),
  - `422`: ocena izven 0–5, ni večkratnik 0,25, ni število; recenzija daljša od 5000 znakov; `IntegrityError` iz `rating_check` / `review_check` ob `commit` se ujame z `db.rollback()` in vrne 422.

### `DELETE /reading/{work_id}/review`

Izbriše oceno in recenzijo (`rating = None`, `review = None`), status in branja ostanejo.

- Izhod `204`, brez telesa. Idempotentno: če ocene in recenzije ni, je odgovor še vedno 204.
- Napake: `404 "No reading status for this book"` kot zgoraj. Status se ne preverja (brisanje ni shranjevanje; uporabnik lahko počisti tudi po menjavi statusa).

### Spremenjeni obstoječi odgovori

`ReadingEntryOut` dobi `rating: Decimal | None` in `review: str | None`. S tem jih vračajo `GET /reading/{work_id}`, `PUT /reading/{work_id}` in (prek `ReadingItemOut`) `GET /reading`. Vsi vračajo samo vnose prijavljenega uporabnika.

## Backend

- `backend/app/schemas.py`, razdelek `# Branje`:
  - uvoz `Decimal` in `Annotated`,
  - nova shema `ReviewUpdate` (meje kot zgoraj; omejitve na `Decimal` z `Annotated[Decimal, Field(...)] | None = None`, da veljajo za ne-`None` vrednost),
  - `ReadingEntryOut` dobi `rating: Decimal | None` in `review: str | None`.
- `backend/app/routers/reading.py`:
  - `set_review(work_id, data: ReviewUpdate, user, db)` (`PUT /{work_id}/review`, `response_model=ReadingEntryOut`): `_entry(...)` → 404, `entry.status != ReadingStatus.read` → 409 `not_read`, nastavi `rating` in `review` (`data.review.strip() or None`), `commit` z ujetim `IntegrityError` → 422, `refresh`, vrne `entry`,
  - `clear_review(work_id, user, db)` (`DELETE /{work_id}/review`, `status_code=204`): `_entry(...)` → 404, oba stolpca na `None`, `commit`,
  - ponovno uporabi obstoječi `_entry`; docstringi slovenski brez šumnikov; `main.py` se ne spreminja (router je že registriran).
- `backend/tests/conftest.py`: fixture `other_entry` (drug uporabnik `other-uid` z vnosom `read`, `rating=Decimal("4.00")`, `review="Not yours"` za delo iz `edition`), ker jo uporabljajo trije testi AC-7.

## Frontend

- `frontend/src/review.js` (nova, čiste funkcije):
  - `toApiRating(value)`: vrednost drsnika pretvori v obliko za API (`"3.75"` → `"3.75"`, `"5"` → `"5.00"`), zaokroži na korak 0,25 in omeji na 0–5; prazna vrednost → `null`,
  - `formatRating(value)`: `"3.50"` → `"3.5"`, `"5.00"` → `"5"`, `null` → `null`,
  - `canReview(status)`: `true` samo za `"read"`,
  - `REVIEW_MAX_LENGTH = 5000` in `reviewCounter(text)` → `{ used, tooLong }`; šteje kodne točke (`[...text].length`), da se ujema s Pythonovim `len` in PostgreSQL `length`,
  - `reviewPayload(rating, review)` → `{ rating: rating || null, review: review.trim() || null }`,
  - `reviewErrorMessage(error)`: 409 `not_read` → "Only books you have read can be rated.", 422 → "Rating must be between 0 and 5 in steps of 0.25, and the review can have at most 5000 characters.", sicer "Could not save. Please try again.".
- `frontend/src/components/ReviewForm.jsx` (nova): props `workId`, `entry`, `onChange(updatedEntry)`.
  - Prikaz: ocena (`★ 3.5 / 5`) in recenzija (`whitespace-pre-line`) ter gumba "Edit" in "Delete"; brez ocene in recenzije gumb "Rate and review".
  - Urejanje: drsnik `<input type="range" min="0" max="5" step="0.25">` z izpisom izbrane vrednosti ob njem (`★ 3.75 / 5`) in potrditveno polje "No rating", ki drsnik onemogoči. Ob prvem vnosu je drsnik na 2,5 in "No rating" ni izbran; pri obstoječi recenziji brez ocene je "No rating" izbran. Ocena se pošlje kot `toApiRating(...)` ali `null`, ko je izbran "No rating". Sledi `<textarea>` s števcem `used / 5000` (rdeč in onemogočen "Save", ko je `tooLong`), "Save" in "Cancel".
  - Klici `apiFetch(`/reading/${workId}/review`, { method: "PUT", body: reviewPayload(...) })` in `DELETE` (z `window.confirm("Delete your rating and review?")`); napake prek `reviewErrorMessage`.
  - Slog: Tailwind razredi kot v `ReadingStatusPicker` (`border-line`, `bg-paper`, `bg-accent`, `text-muted`).
- `frontend/src/components/ReadingStatusPicker.jsx`: pod seznamom branj `{canReview(current) && <ReviewForm workId={workId} entry={value} onChange={(v) => setEntry({ key, value: v })} />}`. Ker `PUT /reading/{work_id}` zdaj vrača `rating` in `review`, se ob vrnitvi na "Read" prikažeta znova (AC-6). Ob "Clear" pri vnosu z oceno ali recenzijo se v `window.confirm` doda opozorilo, da se izbrišeta (glej Odločitve).
- `BookPage.jsx` se ne spreminja (`ReadingStatusPicker` je že na strani).

## Testi

Backend v `backend/tests/test_api.py` (fixture `client`, `user`, `edition`, nova `other_entry`), frontend v `frontend/src/review.test.js`. Status "prebrano" se v pripravi nastavi prek API-ja (`PUT /reading/{work_id}` z `{"status": "read"}`), oceno se pošilja in primerja kot niz.

| AC | Backend (pytest) | Frontend (Vitest) |
|---|---|---|
| AC-1 samo pri "prebrano" | `test_review_for_read_book_is_saved` (200, vrnjena `rating` in `review`), `test_review_for_unread_book_returns_409` (status `reading`, `detail == "not_read"`), `test_review_without_reading_status_returns_404` | `it('canReview dovoli oceno samo pri statusu prebrano')` |
| AC-2 0–5 po 0,25 | `test_review_accepts_quarter_step_rating` (`"3.75"`), `test_review_rejects_rating_between_steps` (`3.3` → 422), `test_review_rejects_rating_above_five` (`5.25` → 422) | `it('toApiRating pretvori vrednost drsnika v oceno za API')`, `it('toApiRating zaokrozi na korak 0.25 in omeji na 0 do 5')`, `it('formatRating odstrani odvecne nicle')` |
| AC-3 recenzija neobvezna, ≤ 5000, števec | `test_rating_without_review_is_saved`, `test_review_without_rating_is_saved`, `test_review_accepts_5000_characters`, `test_review_rejects_5001_characters` (422) | `it('reviewCounter steje znake in oznaci predolgo recenzijo')`, `it('reviewCounter steje emoji kot en znak')`, `it('reviewPayload prazno recenzijo in oceno poslje kot null')` |
| AC-4 ena ocena na delo, prepis | `test_review_save_again_overwrites_previous` (dva PUT-a, GET vrne drugo vrednost, v bazi en `ReadingEntry`) | – |
| AC-5 sprememba in izbris, knjiga ostane prebrana | `test_review_delete_keeps_book_read` (204, GET: `status == "read"`, `rating` in `review` `None`, branja ostanejo) | `it('reviewErrorMessage prevede napake API v sporocila')` |
| AC-6 ohranitev ob menjavi statusa | `test_review_kept_after_status_change` (read → review → reading → GET ima oceno → read → GET ima oceno) | – |
| AC-7 tuji podatki | `test_review_of_other_user_is_not_returned` (GET vrne `null`), `test_review_update_of_other_user_returns_404` (in vrednost drugega uporabnika v bazi ostane), `test_review_delete_of_other_user_returns_404` | – |

Prikaz obrazca (AC-1 v UI) in števec (AC-3 v UI) se po konvenciji ne testirata na ravni komponente; pokrita sta s čistima funkcijama `canReview` in `reviewCounter`.

## Kaj se ne spreminja

- `backend/app/models.py` in `backend/alembic/versions/`: brez sprememb, brez nove migracije (stolpca in omejitvi že obstajajo).
- `backend/app/main.py`, odvisnosti (`requirements*.txt`, `package.json`), nastavitve linterjev, Docker, CI in `.env*`.
- `docs/01`–`docs/07` in ADR-ji (posodobitev `docs/07-pregled-projekta.md` predlagam ločeno, po potrditvi).
- Izven obsega po spec: javni profil, `review_hidden`, uvoz iz Goodreadsa, povprečna ocena, prikaz ocene na `ReadingPage`.

## Preverjanje

1. `docker start bookshelf-test-db`, nato lint in testi backenda in frontenda z ukazi iz AGENTS.md; vse zeleno, obstoječi testi nespremenjeni.
2. `docker compose up --build`: v `http://localhost:8000/docs` sta vidna `PUT` in `DELETE /reading/{work_id}/review`; na strani knjige s statusom "Read" se prikaže obrazec, pri drugih statusih ne; po menjavi na "Currently reading" in nazaj na "Read" se ocena prikaže znova.

## Odločitve

1. "Clear" (`DELETE /reading/{work_id}`) izbriše cel vnos branja, s tem tudi oceno in recenzijo. Vedenje ostane, v potrditvenem oknu "Clear" se doda opozorilo, ko ima vnos oceno ali recenzijo.
2. Ocena se izbira z drsnikom (`<input type="range">`, korak 0,25) z izpisom izbrane vrednosti in potrditvenim poljem "No rating", ne z zvezdicami. Drsnik ne dovoli neveljavne vrednosti in deluje s tipkovnico. Nadomestil je prvotni `<select>` z 21 vrednostmi, ker je bil seznam predolg.
3. `PUT` z `rating: null` in `review: null` je dovoljen in deluje kot izbris.

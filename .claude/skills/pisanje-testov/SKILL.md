---
name: pisanje-testov
description: Pisanje testov za BookShelf po konvencijah projekta (pytest za API in storitve backenda, Vitest za čiste funkcije frontenda, Playwright za E2E) in povezovanje testov s kriteriji sprejemljivosti. Uporabi, ko dodajaš ali spreminjaš teste ali ko naloga zahteva teste za uporabniško zgodbo.
---

# Pisanje testov

## 1. Iz kriterijev v teste

- Za zgodbo vzemi kriterije sprejemljivosti iz `docs/specs/NNN-ime/spec.md` ali `docs/05-uporabniske-zgodbe.md`.
- Vsak kriterij dobi vsaj en test, ki preveri opazen rezultat (status odgovora, vrnjene podatke, stanje v bazi), ne notranjih podrobnosti.
- Pred pisanjem si zapiši preslikavo kriterij -> ime testa. Na koncu jo vrni uporabniku.

## 2. Backend (pytest)

Testi tečejo na pravi PostgreSQL bazi, katere ime konča na `_test`. Fixture so v `backend/tests/conftest.py`:
- `client`: `TestClient`, prijavljen kot testni uporabnik (nadomesti `get_token_claims`),
- `user`: testni uporabnik v bazi (potreben za endpointe z `get_current_user`),
- `edition`: delo "The Final Empire" z eno izdajo (`edition.work_id` je id dela),
- `db`: seja; po vsakem testu se vse tabele izpraznijo.
- Za isto validacijsko pravilo napiši en test z veljavno vrednostjo in po en test za vsako vrsto neveljavne, ne testa za vsako mejo posebej.

Kam:
- `backend/tests/test_api.py`: testi prek HTTP s `client`,
- `backend/tests/test_services.py`: čiste funkcije iz `backend/app/services/` brez baze.

Oblika:

```python
def test_goal_rejects_zero_books(client, user):
    response = client.put("/goals/2026", json={"target_books": 0})

    assert response.status_code == 422
```

- Ime `test_<kaj>_<pricakovan_rezultat>` v angleščini. Docstring modula je slovenski brez šumnikov.
- Priprava, klic in preverjanje so ločeni s prazno vrstico. En scenarij na test, brez `parametrize` in brez zank čez primere.
- Podatke pripravi prek API-ja (`client`), kadar to gre; neposredno v `db` samo, ko API tega ne omogoča.
- Decimalne vrednosti pošiljaj in primerjaj kot niz (`"4.25"`), ker jih API vrača kot niz.
- Zunanjih storitev ne kliči: Open Library zamenjaj z `monkeypatch.setattr(openlibrary, "search", fake)`.
- Nova fixture gre v `conftest.py` samo, če jo potrebujeta vsaj dva testa.

## 3. Frontend (Vitest)

- Testirajo se samo čiste funkcije iz `frontend/src/*.js` in `frontend/src/auth/*.js`, test je v `*.test.js` ob datoteki.
- Komponent in klicev backenda se ne testira; logiko iz komponente najprej premakni v čisto funkcijo.
- Oblika: `import { expect, it } from 'vitest'`, `it('opis v slovenscini brez sumnikov', () => { ... })`, več `expect` v enem testu je v redu, če preverjajo isto pravilo.
- Če testirana funkcija uvozi `api.js` (npr. `ApiError`), v testu zamenjaj Firebase z `vi.mock('./firebase.js', () => ({ auth: {} }))`, kot v `auth/errors.test.js`.

## 4. E2E (Playwright)

- Testi so v `e2e/tests/*.spec.js`, skupni koraki (`registerUser`, `openBookByIsbn`, `addToLibrary`, `openFromHeader`) in `BOOKS` pa v `e2e/tests/helpers.js`.
- Vsak test prek vmesnika registrira svojega uporabnika (`registerUser`), zato so testi neodvisni in tečejo vzporedno.
- Uporabljaj knjige iz `e2e/seed.sql` in jih poišči po ISBN (`openBookByIsbn`), da backend ne kliče Open Library. Novo knjigo dodaj v `seed.sql` in `BOOKS`.
- Elemente išči po vlogi in labeli (`getByRole`, `getByLabel`), po potrebi znotraj `banner`, `main` ali `dialog`. `getByText` je samo za preverjanje vsebine.
- Brez fiksnih čakanj (`waitForTimeout`); na rezultat počakaj z `await expect(...)`.
- Na koncu osveži stran (`page.reload()`) in preveri, da je rezultat shranjen.
- Ime testa je v slovenščini brez šumnikov in opiše pričakovan rezultat.

## 5. Zagon

1. `docker start bookshelf-test-db`
2. Backend in frontend z ukazi iz AGENTS.md (razdelek Ukazi). Za E2E uporabi tamkajšnji ukaz pod "E2E testi"; prej ustavi razvojno okolje.
3. Če test pade, najprej ugotovi, ali je napaka v kodi ali v testu, in to povej. Testa ne spreminjaj samo zato, da gre skozi, in obstoječih testov ne briši.
4. V odgovoru navedi število testov pred in po spremembi ter preslikavo kriterij -> test.
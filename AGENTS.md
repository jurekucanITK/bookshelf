# AGENTS.md

BookShelf je spletna aplikacija za spremljanje branja in vodenje domače knjižnice. Frontend je React (Vite, Tailwind), backend FastAPI (Python 3.13, SQLAlchemy, Alembic), baza PostgreSQL (Supabase), prijava Firebase Authentication, podatki o knjigah iz Open Library.

## Ukazi

Aplikacija in testi tečejo v Dockerju. Ukaze poganjaj iz korena repozitorija.

```bash
# namestitev (enkrat)
cp backend/.env.example backend/.env
docker run -d --name bookshelf-test-db -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=bookshelf_test -p 5433:5432 postgres:16

# zagon (frontend http://localhost:5173, API http://localhost:8000/docs)
docker compose up --build

# lint in testi backenda (Ruff, pytest s pokritostjo)
docker start bookshelf-test-db
docker compose run --rm -e DATABASE_URL=postgresql://postgres:postgres@host.docker.internal:5433/bookshelf_test backend sh -c "pip install -q -r requirements-dev.txt && ruff check . && pytest"

# lint, testi in build frontenda (oxlint, Vitest s pokritostjo, vite build)
docker compose run --rm frontend sh -c "npm run lint && npm run test:coverage && npm run build"

# E2E testi (Playwright, Chromium); uporabljajo porta 5173 in 8000, zato prej ustavi razvojno okolje
docker compose -f e2e/docker-compose.yml up -d --build --wait
cd e2e && npm ci && npx playwright install chromium && npx playwright test
docker compose -f e2e/docker-compose.yml down   # iz korena repozitorija

# hiter lint brez Dockerja (lokalna orodja, ki jih uporablja tudi hook)
backend/.venv/Scripts/ruff check backend
cd frontend && npx oxlint --deny-warnings
```

Testi backenda se ustavijo, če ime baze ne konča na `_test`. Testov nikoli ne poganjaj na bazi iz `backend/.env`.

## Struktura

- `backend/app/main.py`: aplikacija FastAPI, registracija routerjev, `/health`.
- `backend/app/routers/`: en router na domeno (`books`, `library`, `loans`, `reading`, `goals`, `imports`, `users`).
- `backend/app/schemas.py`: Pydantic sheme (`XxxOut`, `XxxCreate`, `XxxUpdate`).
- `backend/app/models.py`: SQLAlchemy modeli z `Mapped`. Omejitve so tudi v bazi (`CheckConstraint`).
- `backend/app/services/`: logika brez HTTP (Open Library, Goodreads, ISBN, katalog).
- `backend/app/auth.py`: `get_current_user` (Firebase žeton), `backend/app/db.py`: `get_db`.
- `backend/alembic/versions/`: migracije. `backend/tests/`: pytest (`test_api.py`, `test_services.py`, `conftest.py`).
- `frontend/src/pages/`: strani (`XxxPage.jsx`), poti so v `App.jsx`.
- `frontend/src/components/`: komponente. `frontend/src/auth/`: prijava in `RequireAuth`.
- `frontend/src/api.js`: `apiFetch`, edini način klicanja backenda.
- `frontend/src/*.js`: čiste funkcije s testi v `*.test.js` ob njih.
- `e2e/`: E2E testi s Playwrightom (`tests/*.spec.js`) in njihovo okolje (`docker-compose.yml` s Firebase Auth Emulatorjem, `seed.sql`).
- `.github/workflows/ci-cd.yml`: cevovod `lint`, `build`, `test`, `e2e` in `megalinter` (samo ob pull requestu), `deploy`.
- `.github/workflows/agent-scan.yml`: varnostni pregled skillov (Cisco skill-scanner) ter `.mcp.json` in `.claude/` (AgentShield). Zažene se samo ob pull requestu, ki spremeni `SKILL.md`, `.claude/` ali `.mcp.json`, in ni obvezna preverba.
- `.github/workflows/spec-check.md`: agentni workflow (GitHub Agentic Workflows, Copilot), ki po združitvi pull requesta v `main` preveri skladnost s specifikacijami in ADR-ji; `spec-check.lock.yml` je iz njega prevedena datoteka.

## Dokumentacija

- `docs/01` do `docs/04`: zasnova, funkcionalnosti, podatkovni model, arhitektura. Preberi `03` pred spremembo modela ali API-ja.
- `docs/05-uporabniske-zgodbe.md`: zgodbe US-01 do US-16 s kriteriji sprejemljivosti. Preberi zgodbo, preden začneš z njo.
- `docs/07-pregled-projekta.md`: kaj je izpolnjeno in kaj manjka.
- `adr/`: arhitekturne odločitve (MADR). Preberi pred odločitvijo, ki spremeni tehnologijo ali model. `0008` pojasni ločitev dela (`Work`) in izdaje (`Edition`): branje, ocena in recenzija so vezani na delo, lastništvo na izdajo.
- `docs/specs/NNN-ime/`: specifikacije novih funkcionalnosti (`spec.md`, `plan.md`, `tasks.md`). Pri delu na funkcionalnosti najprej preberi njen `spec.md` in sledi `tasks.md`.

## Konvencije

Splošno:
- Imena v kodi so angleška. Docstringi in komentarji so slovenski brez šumnikov, kratki in samo tam, kjer razlog ni očiten.
- Sporočila napak API (`detail`) in besedila v uporabniškem vmesniku so angleška.
- Drži se sloga datoteke, ki jo urejaš (zamik, narekovaji, podpičja). Ne preoblikuj kode, ki je ne spreminjaš, in ne poganjaj `ruff format`.
- Uvoz dodaj v istem urejanju kot kodo, ki ga uporablja; hook po vsakem urejanju odstrani neuporabljene uvoze. Če to ni mogoče, najprej dodaj uporabo in nato uvoz. Napaka hooka o nedefiniranem imenu je v tem vmesnem koraku pričakovana.
- Brez bližnjic: brez praznih `catch` in `except: pass`, brez `NotImplementedError` in brez preskočenih testov (`skip`, `only`, `xfail`). To preverja `megalinter`.
- Datotek `.github/workflows/*.lock.yml` ne urejaj ročno; po spremembi pripadajoče `.md` poženi `gh aw compile`.

Backend:
- Nov endpoint gre v obstoječi router domene. Router ima `prefix` in `tags`, nov router registriraj v `main.py`.
- Odvisnosti dobiš z `Depends(get_current_user)` in `Depends(get_db)`. Uporabnik vidi in spreminja samo svoje podatke; tuj zapis vrne 404.
- Vhod in izhod sta vedno Pydantic shemi iz `schemas.py`, validacija je v shemi in v `CheckConstraint`.
- Zneski in ocene so `Decimal` in `Numeric`, nikoli `float`. Dolžina vrstice je 100 znakov.

Frontend:
- Funkcijske komponente React 19, stil s Tailwind razredi. Logiko, ki jo je mogoče testirati, daj v čisto funkcijo v `src/*.js`.
- Backend kliči samo prek `apiFetch` iz `api.js`, ki ob napaki vrže `ApiError` s statusom in sporočilom.

Testi:
- Backend: API testi v `test_api.py` s fixturi `client`, `user`, `edition`; logika brez HTTP v `test_services.py`. Ime `test_<kaj>_<pricakovan_rezultat>`, en scenarij na test, brez `parametrize`, prazna vrstica med pripravo, klicem in preverjanjem.
- Frontend: Vitest za čiste funkcije, `it('opis v slovenscini brez sumnikov', ...)`.
- Vsak kriterij sprejemljivosti nove zgodbe ima vsaj en test.

Git:
- Delo poteka na ločeni veji, v `main` gre samo prek pull requesta. Na `main` ne commitaj.
- Commit sporočila po Conventional Commits v slovenščini, npr. `feat: endpoint za oceno dela`. Opis PR v slovenščini.
- Commit sporočila in opisi PR so s šumniki; pravilo brez šumnikov velja samo za docstringe in komentarje v kodi.

## Preden oddaš spremembo

1. Poženi lint in teste backenda in frontenda z ukazi iz razdelka Ukazi.
2. Če kaj pade, popravi in ponovi. Ne oddaj spremembe, dokler vse ni zeleno.
3. Ne slabšaj obstoječih testov in jih ne briši, da bi šli skozi.
4. V odgovoru navedi, katere ukaze si pognal in kakšen je bil rezultat.

## Brez izrecne potrditve uporabnika ne spreminjaj

- `backend/alembic/versions/` in modelov v `backend/app/models.py` (migracije in shema baze),
- `.github/workflows/`,
- `docker-compose.yml`, `backend/Dockerfile`, `frontend/Dockerfile`,
- `.env`, `.env.example`, `backend/app/config.py` in nastavitev Firebase,
- odvisnosti (`package.json`, `package-lock.json`, `requirements*.txt`) in nastavitev linterjev (`pyproject.toml`, `.oxlintrc.json`),
- `.claude/settings.json`, obstoječih dokumentov `docs/01` do `docs/07` in ADR-jev v `adr/`.

Če se zdi sprememba katere od teh datotek potrebna, se ustavi, pojasni zakaj in počakaj na potrditev.

## Varnostne omejitve

Omejitve so nastavljene v `.claude/settings.json` in veljajo za vse seje v tem repozitoriju:
- branje in urejanje `.env`, `.env.*` (razen `.env.example`) in `firebase-service-account.json` je prepovedano,
- prepovedani so `rm -rf`, `git push --force`, `git reset --hard` in `docker system prune`,
- hook po vsakem urejanju datoteke `.py` v `backend/` zažene `ruff check --fix`, po urejanju `.js` ali `.jsx` v `frontend/` pa `oxlint --fix`. Napake, ki jih ni mogoče popraviti samodejno, popravi sam.

## Skills in MCP

- Skills so v `.claude/skills/`: `nov-endpoint` (nov endpoint FastAPI s shemo in testi) in `pisanje-testov` (testi po konvencijah tega projekta).
- MCP strežnik GitHub je nastavljen v `.mcp.json` z naboroma orodij `default` in `actions`, samo za branje. Žeton je v okoljski spremenljivki `GITHUB_PAT`. Za Issues, PR in stanje cevovoda uporabi orodja `mcp__github__*`, ne `gh` ali `curl`. Če orodje manjka, povej, kateri nabor bi ga dodal, in `.mcp.json` ne spreminjaj sam.
- `.mcp.json` vsebuje tudi strežnik `bookshelf` (glej spodaj).

## MCP strežnik bookshelf

`mcp-server/` je MCP strežnik (stdio, `MCPServer` iz `mcp` 2.x, `httpx`), ki kliče obstoječi API backenda kot ločen uporabnik agenta. Podrobnosti so v `mcp-server/README.md`.

- Struktura: `bookshelf_mcp/` (`server.py` orodja in vira, `client.py` odjemalec API, `auth.py` prijava Firebase REST, `errors.py` prevod napak, `config.py`, `data_model.md`), `run.py` (vstop za `.mcp.json`). Lastno okolje `mcp-server/.venv` (`py -3.14`), odvisnosti v `requirements.txt`.
- Orodja: `search_books`, `get_book`, `list_reading` (branje), `import_book`, `add_to_library`, `set_reading_status`, `update_progress` (pisanje). Vira: `bookshelf://data-model`, `bookshelf://me`.
- Kdaj ga uporabiti: za preverjanje delovanja API-ja na živi aplikaciji (`docker compose up`) in pripravo podatkov v knjižnici agenta. Ne uporabljaj ga za podatke resničnih uporabnikov in ne namesto testov pytest.
- Strežnik kliče samo API, zato backend zanj ne dobi posebnih poti. Nova orodja dodaj v `server.py`.
- Poverilnice so samo v okoljskih spremenljivkah `BOOKSHELF_*`; ne zapisuj jih v datoteke.
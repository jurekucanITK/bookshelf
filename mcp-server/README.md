# MCP strežnik bookshelf

Strežnik, prek katerega agent uporablja aplikacijo BookShelf. Kliče obstoječi API backenda in je v aplikacijo prijavljen kot ločen uporabnik agenta. Zgrajen je z uradnim Python SDK `mcp` in `httpx`.

## Zagon

Uporabnika agenta ustvari v Firebase Authentication in se z njim enkrat prijavi v frontend, da izbereš uporabniško ime. Nato nastavi okoljske spremenljivke:

```powershell
[Environment]::SetEnvironmentVariable("BOOKSHELF_API_URL", "http://localhost:8000", "User")
[Environment]::SetEnvironmentVariable("BOOKSHELF_FIREBASE_API_KEY", "<VITE_FIREBASE_API_KEY>", "User")
[Environment]::SetEnvironmentVariable("BOOKSHELF_AGENT_EMAIL", "<e-pošta agenta>", "User")
[Environment]::SetEnvironmentVariable("BOOKSHELF_AGENT_PASSWORD", "<geslo agenta>", "User")
```

Namesti odvisnosti in zaženi backend:

```bash
py -3.14 -m venv mcp-server/.venv
mcp-server/.venv/Scripts/pip install -r mcp-server/requirements.txt
docker compose up --build
```

Claude Code strežnik zažene sam po `.mcp.json`. Ukaz `/mcp` mora pokazati `bookshelf` kot povezan. Pot do Pythona v `.mcp.json` velja za Windows, na macOS in Linuxu je `mcp-server/.venv/bin/python`.

## Orodja

Za branje:
- `search_books`: iskanje po naslovu, avtorju ali ISBN,
- `get_book`: delo z vsemi izdajami,
- `list_reading`: knjige s statusom branja, po želji samo z enim statusom.

Za pisanje:
- `import_book`: uvoz dela iz Open Library, kadar ga ni v katalogu,
- `add_to_library`: dodajanje izdaje v knjižnico,
- `set_reading_status`: nastavitev statusa branja,
- `update_progress`: vpis strani ali odstotka pri tekočem branju.

Argumente strežnik preveri pred klicem backenda. Napake backenda vrne kot razlago, npr. pri `not_reading`, da je treba najprej nastaviti status "trenutno berem".

## Vira

- `bookshelf://data-model`: kratek opis podatkovnega modela in pravil,
- `bookshelf://me`: podatki o prijavljenem uporabniku agenta.
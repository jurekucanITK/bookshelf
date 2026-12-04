---
name: nov-endpoint
description: Dodajanje ali spreminjanje endpointa FastAPI v backendu BookShelf (router, Pydantic shema, avtorizacija, napake, testi in klic s frontenda). Uporabi vedno, ko naloga zahteva novo ali spremenjeno pot API-ja pod backend/app/routers/.
---

# Nov endpoint FastAPI

Postopek za nov ali spremenjen endpoint v `backend/`. Primer dobro napisanega routerja je `backend/app/routers/reading.py`.

## 1. Pred začetkom

- Preberi zgodbo v `docs/05-uporabniske-zgodbe.md` in, če obstaja, `docs/specs/NNN-ime/spec.md`. Iz kriterijev sprejemljivosti izpiši pravila, ki jih mora endpoint preverjati.
- V `backend/app/models.py` poišči model in omejitve (`CheckConstraint`, `UniqueConstraint`). Če stolpec ali omejitev manjka, se ustavi in vprašaj, ker so modeli in migracije zaščiteni (glej AGENTS.md).
- Preveri, ali podoben endpoint že obstaja. Raje razširi obstoječega kot da dodaš skoraj enakega.

## 2. Shema v `backend/app/schemas.py`

- Vhod: `XxxCreate` ali `XxxUpdate`, izhod: `XxxOut` z `model_config = ConfigDict(from_attributes=True)`.
- Validacijo zapiši v shemo z `Field(...)` (`min_length`, `max_length`, `ge`, `le`, `gt`, `pattern`), da FastAPI sam vrne 422. Omejitve naj se ujemajo z omejitvami v bazi.
- Zneski in ocene so `Decimal`, nikoli `float`. Neobvezna polja imajo `| None = None`.
- Shemo postavi v razdelek domene (komentar `# Branje ------`), ne na konec datoteke.

## 3. Endpoint v routerju domene

```python
@router.put("/{work_id}/xxx", response_model=XxxOut)
def set_xxx(
    work_id: int,
    data: XxxUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Kratek opis v slovenscini brez sumnikov."""
    entry = _entry(db, user, work_id)
    if entry is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Book not found")
    ...
    db.commit()
    db.refresh(entry)
    return entry
```

- Pot in ime funkcije sta angleška, glagol HTTP ustreza dejanju: `GET` branje, `POST` nov zapis, `PUT` nastavitev, `DELETE` brisanje (vrne `status_code=204` in nič).
- Uporabnik dostopa samo do svojih zapisov: poizvedba vedno filtrira po `user.id`. Tuj ali neobstoječ zapis vrne 404 z istim sporočilom.
- Poslovna pravila, ki jih shema ne more preveriti (npr. stanje drugega zapisa), preveri v endpointu in vrni `HTTPException` s statusom `status.HTTP_409_CONFLICT` ali `status.HTTP_422_UNPROCESSABLE_CONTENT` in kratkim angleškim sporočilom. Kadar se frontend odloča glede na vrsto napake, je `detail` ključ v snake_case (npr. `already_owned`, `already_loaned`).
- `IntegrityError` ob `commit` ujemi, naredi `db.rollback()` in vrni smiselno napako (glej `set_reading_status`).
- Pomožne funkcije routerja imajo predpono `_`. Logika brez HTTP, ki jo želiš testirati ločeno, gre v `backend/app/services/`.
- Nov router registriraj v `backend/app/main.py` z `app.include_router(...)`, po abecedi.

## 4. Testi

Za vsak kriterij sprejemljivosti napiši test po skillu `pisanje-testov`. Obvezno pokrij vsaj uspešen primer, zavrnjeno vrednost (422) in tuj ali neobstoječ zapis (404).

## 5. Frontend (če ga zgodba zahteva)

- Klic napiši s `apiFetch(path, { method, body })` iz `frontend/src/api.js`. Napako ujameš kot `ApiError` in prikažeš `error.message`.
- Pretvorbe in preverjanja vrednosti (npr. zaokroževanje, oblika prikaza) daj v čisto funkcijo v `frontend/src/*.js` s testom v `*.test.js`.

## 6. Preverjanje

1. Lint in testi backenda in frontenda z ukazi iz AGENTS.md. Vse mora biti zeleno.
2. Endpoint se pojavi v `http://localhost:8000/docs`, če aplikacija teče.
3. V odgovoru naštej nove endpointe (metoda, pot, statusi napak) in kateri test pokriva kateri kriterij.s
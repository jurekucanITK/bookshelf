# 002 Napredek branja

Specifikacija za uporabniško zgodbo US-09 iz `docs/05-uporabniske-zgodbe.md` (funkcionalnost 8 v `docs/02-funkcionalnosti-in-obseg.md`). Zgodba ni implementirana: stolpca `edition_id` in `current_page` v tabeli `reading_sessions` ter število strani izdaje (`page_count` v `editions`) že obstajajo, API in uporabniški vmesnik pa ne.

## Zgodba

Kot registriran uporabnik želim beležiti, do katere strani sem prišel, da vidim, koliko knjige mi še ostane.

## Zahteve

Napredek pripada tekočemu branju knjige, torej branju, ki se je začelo s statusom "trenutno berem" in še ni zaključeno. Ker ima vsaka izdaja svoje število strani, uporabnik za tekoče branje najprej izbere izdajo, ki jo bere, med izdajami tega dela. Če ima izdajo tega dela v svoji knjižnici, je ta izbrana vnaprej.

Uporabnik vpiše stran ali odstotek. Odstotek se pretvori v stran glede na število strani izbrane izdaje in zaokroži na celo stran. Shrani se samo stran. Na strani knjige uporabnik vidi trenutno stran, število vseh strani, odstotek in koliko strani mu še ostane.

Če izbrana izdaja nima znanega števila strani, uporabnik lahko vpiše samo stran, brez odstotka in brez zgornje meje, prikaz preostalih strani pa ni mogoč.

Ko uporabnik vpiše zadnjo stran, ga aplikacija vpraša, ali želi knjigo označiti kot prebrano. Če potrdi, se status spremeni v "prebrano" po obstoječem postopku. Če ne, ostane status "trenutno berem" z vpisano zadnjo stranjo.

Ob zamenjavi izdaje med branjem se vpisana stran izbriše, ker se na drugo izdajo ne nanaša. Ko je branje zaključeno, napredka ni več mogoče spreminjati.

Backend vsa pravila preveri sam, ne glede na to, kaj dovoli uporabniški vmesnik. Uporabnik vidi in spreminja samo napredek svojih branj.

## Kriteriji sprejemljivosti

- AC-1: Napredek je mogoče vpisati samo za tekoče branje knjige s statusom "trenutno berem"; pri drugem statusu, zaključenem branju ali brez statusa sistem zahtevo zavrne in na strani knjige vnosa ni.
- AC-2: Uporabnik za tekoče branje izbere izdajo tega dela; izdaje drugega dela sistem zavrne. Izdaja iz uporabnikove knjižnice je izbrana vnaprej, ob zamenjavi izdaje se vpisana stran izbriše.
- AC-3: Uporabnik vpiše stran ali odstotek med 0 in 100; odstotek se pretvori v stran glede na število strani izdaje in zaokroži na celo stran (npr. 50 % pri 349 straneh je stran 175).
- AC-4: Stran ne sme biti manjša od 0 ali večja od števila strani izdaje; druge vrednosti sistem zavrne. Brez izbrane izdaje ali pri izdaji brez znanega števila strani je dovoljena samo stran 0 ali več, odstotek pa ne.
- AC-5: Na strani knjige so prikazani trenutna stran, število vseh strani, odstotek in število preostalih strani.
- AC-6: Ko uporabnik vpiše zadnjo stran, ga aplikacija vpraša, ali želi knjigo označiti kot prebrano; ob potrditvi je status "prebrano", sicer ostane "trenutno berem".
- AC-7: Uporabnik ne more brati ali spreminjati napredka branja drugega uporabnika.

## Izven obsega

- prikaz napredka na seznamu "Reading" in na javnem profilu,
- zgodovina napredka po dnevih in statistika hitrosti branja,
- urejanje števila strani izdaje v skupnem katalogu,
- napredek pri zaključenih branjih.

## Omejitve

Shema baze se ne spreminja: stolpca `edition_id` in `current_page` ter omejitev `current_page_check` že obstajajo, zato nova migracija ni potrebna.
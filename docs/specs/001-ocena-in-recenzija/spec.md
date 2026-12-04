# 001 Ocena in recenzija

Specifikacija za uporabniško zgodbo US-08 iz `docs/05-uporabniske-zgodbe.md` (funkcionalnost 8 v `docs/02-funkcionalnosti-in-obseg.md`). Po pregledu projekta (`docs/07-pregled-projekta.md`) zgodba ni implementirana: stolpca `rating` in `review` v tabeli `reading_entries` in omejitve v bazi že obstajajo, API in uporabniški vmesnik pa ne.

## Zgodba

Kot registriran uporabnik želim prebrano knjigo oceniti in napisati recenzijo, da si zapomnim, kaj mi je bilo všeč.

## Zahteve

Ocena in recenzija pripadata delu, ne izdaji, zato ima uporabnik za vsako delo največ eno oceno in eno recenzijo, ne glede na število izdaj v knjižnici ali število branj. Shranita se k obstoječemu statusu branja.

Na strani knjige prijavljen uporabnik pri knjigi s statusom "prebrano" vidi svojo oceno in recenzijo ter ju lahko doda, spremeni ali izbriše. Ocena se izbira v korakih po 0,25 med 0 in 5. Recenzija je neobvezno besedilo; uporabnik lahko shrani samo oceno, samo recenzijo ali oboje. Pri knjigi z drugim statusom ali brez statusa obrazca za oceno ni.

Če uporabnik prebrani knjigi status pozneje spremeni (na primer ob ponovnem branju), ocena in recenzija ostaneta shranjeni in se znova prikažeta, ko je knjiga spet prebrana.

Backend vsa pravila preveri sam, ne glede na to, kaj dovoli uporabniški vmesnik. Uporabnik vidi in spreminja samo svojo oceno in recenzijo.

## Kriteriji sprejemljivosti

- AC-1: Oceno in recenzijo je mogoče shraniti samo za delo, ki ima pri uporabniku status "prebrano"; pri drugem statusu ali brez statusa sistem zahtevo zavrne in na strani knjige obrazca ni.
- AC-2: Ocena je med 0 in 5 v korakih po 0,25 (npr. 0, 3,75, 5); vrednosti izven obsega ali med koraki (npr. 3,3, 5,25, -1) sistem zavrne.
- AC-3: Recenzija je neobvezna in ima največ 5000 znakov; daljšo sistem zavrne, uporabnik pa v obrazcu vidi, koliko znakov je porabil.
- AC-4: Uporabnik ima za eno delo eno oceno in recenzijo; ponovno shranjevanje prepiše prejšnjo vrednost, ne ustvari nove.
- AC-5: Uporabnik lahko oceno in recenzijo pozneje spremeni ali izbriše; po izbrisu knjiga ostane prebrana.
- AC-6: Ocena in recenzija ostaneta shranjeni, če uporabnik prebrani knjigi spremeni status.
- AC-7: Uporabnik ne more brati ali spreminjati ocene in recenzije drugega uporabnika.

## Izven obsega

- prikaz ocen in recenzij na javnem profilu (US-11, US-12),
- skrivanje recenzij s strani administratorja (US-15, stolpec `review_hidden`),
- uvoz ocen in recenzij iz Goodreadsa (US-02),
- povprečna ocena dela med vsemi uporabniki.

## Omejitve

Shema baze se ne spreminja: stolpci in omejitve `rating_check` ter `review_check` že obstajajo, zato nova migracija ni potrebna.
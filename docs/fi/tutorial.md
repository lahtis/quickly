# Ohjattu tutoriaali

Aja `quickly tutorial` mistä tahansa hakemistosta luodaksesi ja tutkiaksesi
esimerkkisovellusta (GTK 4). Olemassa olevaa Quickly-projektia ei tarvita.

```sh
quickly tutorial
```

Tutoriaali kysyy ylähakemistoa, projektin nimeä ja lisenssiä. Paina Enter
käyttääksesi oletuksia. Oletusprojekti luodaan uuteen hakemistoon järjestelmän
väliaikaishakemiston alle ilman lisenssiä. Tutoriaali ei alusta Gitiä. Voit
antaa valinnat suoraan valitsimilla:

```sh
quickly tutorial --dir ~/Projects --name my-app --license MIT
```

`--dir` on ylähakemisto ja `--name` uuden projektihakemiston nimi.
Käytä `--license none`, jos haluat jättää projektin ilman lisenssiä.
Saatavilla olevat SPDX-tunnisteet näkyvät komennolla `quickly tutorial --help`.

Tutoriaali on vuorovaikutteinen eikä hyväksy `--json`-valitsinta. Se palauttaa
virheen ennen kehotteita tai tiedostojen luontia. Käytä `quickly new` -komentoa
ei-vuorovaikutteiseen luontiin ja katso [JSON-ohje](json.md).

## Navigointi vaiheissa

Paina Enter jatkaaksesi, `b` palataksesi takaisin tai `q` lopettaaksesi.
Tutoriaali kertoo, mistä sovelluskoodi ja käyttöliittymä löytyvät, ja ehdottaa
pientä muutosta. Muokkaa ja tallenna tiedostot omassa editorissasi. Ajo-vaiheessa
paina `r` käynnistääksesi sovelluksen ja sulje sen ikkuna palataksesi tutoriaaliin.
GTK 4 ja Pythonin `gi`-moduuli tarvitaan sovelluksen ajamiseen. Katso
[asennus](installation.md).

Paina `c` missä tahansa vaiheessa kopioidaksesi projektin olemassa olevaan
hakemistoon. Kopio käyttää projektin nimeä eikä ylikirjoita olemassa olevaa
kohdetta. Alkuperäinen projekti säilyy poistuttaessa. Käyttöjärjestelmä voi
siivota väliaikaisia hakemistoja, joten kopioi projekti pysyvään paikkaan, jos
haluat säilyttää sen.

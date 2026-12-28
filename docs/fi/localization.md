# Lokalisointi

Generoidut `ubuntu-application`-projektit sisältävät kevyen gettext-runkoisen
rakenteen. Se on riippuvuuksiltaan kevyt (Pythonin standardikirjaston `gettext`
ja GTK Builder -käännökset) ja toimii myös ilman käännettyjä luetteloita.

## Rakenne

```text
my-app/
├── po/
│   ├── LINGUAS          # kielikoodit, yksi per rivi
│   ├── POTFILES.in      # lähdetiedostot, joissa on käännettäviä merkkijonoja
│   └── locale/          # käännetyt luettelot paikallisia ajoja varten (valinnainen)
└── src/my_app/
    ├── i18n.py          # gettext-asetus
    ├── app.py
    ├── window.py
    ├── about.py
    └── ui/
        ├── main.ui
        └── about.ui
```

`POTFILES.in` luettelee lähdetiedostot, joissa on käännettäviä merkkijonoja.
`LINGUAS` luettelee saatavilla olevat kielikoodit (esimerkiksi `fi`).

## Käännösdomain

Käännösdomain on paketin nimi (`$pkg` mallipohjassa, esimerkiksi `my_app`).
Se on gettextin tekstidomain, ei sovelluksen näyttönimi.

Samaa domain-nimeä käytetään näissä:

- `src/<pkg>/i18n.py` (`DOMAIN`)
- asennettu luettelopolku:
  `/usr/share/locale/<kieli>/LC_MESSAGES/<domain>.mo`
- paikallisen kehityksen luettelopolku:
  `po/locale/<kieli>/LC_MESSAGES/<domain>.mo`
- gettext-kutsut/sidonnat (`bindtextdomain(DOMAIN, ...)`, `textdomain(DOMAIN)`)

### Domainin vaihtaminen

Domainin vaihtaminen myöhemmin on virhealtista. Jos tarvitset eri domainin,
päivitä kaikki nämä yhdessä:

- `DOMAIN` tiedostossa `src/<pkg>/i18n.py`
- `.pot`/`.po`-tiedostonimet, jotka luot `po/`-hakemistoon
- käännetyt `.mo`-tiedostonimet polussa `po/locale/<kieli>/LC_MESSAGES/`
- mahdolliset paketointi-/asennusskriptit, jotka kopioivat kieliluetteloita

Käytä paketin nimeä, ellei sinulla ole erityistä syytä tehdä toisin. Se on vakaa
ja vastaa generoitua projektirakennetta.

## Merkkijonokäytännöt

- Python: merkitse käyttäjälle näkyvät merkkijonot `_()`-funktiolla
  (`gettext.gettext`).
- GTK Builder UI: merkitse käyttäjälle näkyvät ominaisuudet attribuutilla
  `translatable="yes"`.
- Pidä sovelluksen nimi/versio/tekniset tunnisteet kääntämättä, ellei niitä ole
  tarkoitus näyttää luonnollisena kielenä.

Generoitu koodi asettaa GtkBuilderin käännösdomainin kutsulla
`Gtk.Builder.set_translation_domain(DOMAIN)` ennen UI-tiedostojen lataamista.
Tämä välttää riippuvuuden `<interface domain="...">`-attribuuttiin `.ui`-tiedostossa
(Cambalachen vienti saattaa jättää sen pois).

`i18n.py` sitoo domainin sekä `gettext.bindtextdomain`- että
`locale.bindtextdomain`-kutsulla. Python-merkkijonot käyttävät ensimmäistä.
GtkBuilder käyttää C-kirjaston gettextiä, joka tarvitsee jälkimmäisen
löytääkseen luettelot polusta `po/locale`. Vanhemmalla Quicklyllä luotuihin
projekteihin voi lisätä kutsun `locale.bindtextdomain(DOMAIN, str(locale_dir))`
tiedostoon `i18n.py`.

## Käännöstyönkulku

Molemmat komennot tarvitsevat gettext-työkalut, esimerkiksi Ubuntun paketista `gettext`.
Esimerkeissä `fi` on suomen kielikoodi.

### 1. Aloita kieli

```sh
quickly i18n update --lang fi
```

Komento poimii `po/POTFILES.in`-luettelon tiedostojen tekstit tiedostoon `po/<pkg>.pot`, luo
tiedoston `po/fi.po` ja lisää kielen tiedostoon `po/LINGUAS`.

### 2. Käännä tekstit

Kirjoita käännökset tiedostoon `po/fi.po` tekstieditorilla tai esimerkiksi Poeditilla:

```text
msgid "Button clicked!"
msgstr "Painiketta painettiin!"
```

### 3. Koosta ja kokeile

```sh
quickly i18n compile
LANGUAGE=fi quickly run
```

### 4. Päivitä, kun sovellus muuttuu

```sh
quickly i18n update
```

Komento lisää uudet tekstit jokaiseen kieleen ja säilyttää valmiit käännökset. Se kertoo
myös, kuinka suuri osa kustakin kielestä on käännetty. Jos teksti on muuttunut vähän, vanha
käännös säilyy mutta saa merkinnän `fuzzy`. Sovellus ei käytä sitä, ennen kuin tarkistat sen
ja poistat merkinnän. Tiedostoihin, joiden tekstit eivät muuttuneet, ei kosketa. `--dry-run`
näyttää, mitä muuttuisi.

`quickly add` lisää luomansa tiedostot luetteloon `po/POTFILES.in`. Lisää omat
lähdetiedostosi siihen käsin. Komento varoittaa tiedostoista, joissa on käännettäviä tekstejä
mutta jotka puuttuvat luettelosta. Ohjesivut ja `.desktop`-tiedosto eivät ole mukana.

### Käytä gettext-työkaluja suoraan

Tiedostot ovat tavallisia gettext-tiedostoja, joten myös tavalliset työkalut toimivat:

```sh
xgettext --from-code=UTF-8 --keyword=_ --add-location=file --files-from=po/POTFILES.in -o po/<pkg>.pot
msginit --locale=<lang> --input=po/<pkg>.pot --output-file=po/<lang>.po    # uusi kieli
msgmerge --update --add-location=file po/<lang>.po po/<pkg>.pot            # olemassa oleva kieli
mkdir -p po/locale/<lang>/LC_MESSAGES
msgfmt po/<lang>.po -o po/locale/<lang>/LC_MESSAGES/<pkg>.mo
```

`quickly run` osaa käyttää luetteloita `po/locale/...`-polusta ilman sovelluksen
asennusta.

## Ajonaikainen haku

Generoitu sovellus valitsee kielihakemiston tässä järjestyksessä:

1. `po/locale` projektin lähdepuussa (kehitys)
2. `/usr/share/locale` (asennettu järjestelmäsijainti)

Se suosii hakemistoa, jossa on luettelo aktiiviselle kielelle, ja sitten
hakemistoa, jossa on mikä tahansa luettelo domainille. Jos luetteloa ei löydy,
gettext palaa alkuperäisiin englanninkielisiin merkkijonoihin.

## Kielien testaaminen kehityksessä

Aja sovellus tietyllä kielellä:

```sh
LANGUAGE=fi quickly run
LANGUAGE=en quickly run
```

`LANGUAGE` on hyödyllinen ei-englanninkielisellä työpöydällä, kun haluat
varmistaa englanninkieliset lähdemerkkijonot tai tietyn käännöksen. Jos
käännös on vain osittain saatavilla, kääntämättömät merkkijonot palaavat
englantiin (`msgid`-lähdeteksti).

## Paketointi

`quickly package` ja `quickly share` asentavat käännetyt luettelot, jotka löytyvät
polusta `po/locale/**/LC_MESSAGES/*.mo`, kohteeseen:

```text
/usr/share/locale/<lang>/LC_MESSAGES/<domain>.mo
```

Käännä `.mo`-tiedostot ennen paketin rakentamista, jos haluat käännökset mukaan.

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

Quickly ei lisää erillistä i18n-komentoa. Runko käyttää tavallisia gettext-
työkaluja, jotta projektit pysyvät kevyinä.

Korvaa `<pkg>` paketin nimellä ja `<lang>` kielikoodilla.

### 1. Päivitä POT-malli

```sh
xgettext --from-code=UTF-8 -L Python --keyword=_ \
  -o po/<pkg>.pot src/<pkg>/app.py src/<pkg>/window.py src/<pkg>/about.py src/<pkg>/i18n.py
xgettext --from-code=UTF-8 -L Glade -j \
  -o po/<pkg>.pot src/<pkg>/ui/main.ui src/<pkg>/ui/about.ui
```

`-j`-valitsin yhdistää UI-merkkijonot samaan `.pot`-tiedostoon. Jos lisäät
lähdetiedostoja, lisää ne komentoon ja `po/POTFILES.in`-tiedostoon.

### 2. Aloita uusi kieli

```sh
msginit --locale=<lang> --input=po/<pkg>.pot --output-file=po/<lang>.po
```

Lisää kielikoodi tiedostoon `po/LINGUAS`:

```text
fi
```

### 3. Päivitä olemassa oleva kieli

```sh
msgmerge --update po/<lang>.po po/<pkg>.pot
```

### 4. Käännä luettelo paikallisia ajoja varten

Quicklylla:

```sh
quickly i18n compile --lang <lang>
```

Tai suoraan gettext-työkaluilla:

```sh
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

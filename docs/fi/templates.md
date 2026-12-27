# Mallipohjat ja generoidut projektit

## Saatavilla olevat mallipohjat

Käytä `quickly new --help` nähdäksesi luontivalitsimet. Mukana tuleva mallipohja
on `ubuntu-application`.

Voit myös määrittää [omia mallipohjakokoelmia](custom-templates.md).

```sh
quickly new ubuntu-application my-app
```

Projektin nimi muunnetaan Python-paketin nimeksi ja näyttönimeksi. Quickly luo
sovelluspaketin hakemistoon `src/<paketti>/`, GTK Builder -käyttöliittymän,
desktop-tiedoston, `README.md`-, `pyproject.toml`-, `quickly.json`- ja
`.gitignore`-tiedostot sekä `po/`-hakemiston gettext-käännöksiä varten.
Oletussovellus sisältää pääikkunan ja About-dialogin. `LICENSE`-tiedosto lisätään,
kun projektille valitaan lisenssi.
Se alustaa ja tarkistaa Git-repositorion, ellei `--no-git`-valitsinta anneta.
Repositorio alkaa ilman committeja. Katso [Git-ohje](git.md) alustuksesta ja
ensimmäisen commitin ohjeista.

## Lisää ikkuna

```sh
quickly add window settings
```

Tämä luo ikkunamoduulin ja vastaavan UI-tiedoston sovelluspaketin alle. Quickly
tulostaa esimerkin uuden ikkunan avaamisesta. Lisää koodi sovellukseen itse.

## Lokalisointi

Uudet projektit sisältävät gettext-runkoisen rakenteen (`po/` ja
`src/<paketti>/i18n.py`). Katso [Lokalisointi](localization.md) domain-nimestä
ja käännöstyönkulusta.

## Lisää About-dialogi

```sh
quickly add about
```

Tämä luo `about.py`- ja `ui/about.ui`-tiedostot sovelluspakettiin. Dialogi näyttää
sovelluksen nimen ja paketin `__version__`-arvon. Yhdistä se valikkoon tai
painikkeeseen ikkunakoodissasi.

```python
from .about import create_about_dialog

create_about_dialog(self).present()
```

## Lisää asetukset

```sh
quickly add preferences
```

Tämä luo tiedostot `settings.py`, `preferences.py` ja `ui/preferences.ui`. Ikkunassa
on yksi toimiva esimerkki, tumman tilan kytkin. Muutokset tulevat voimaan heti ja
tallentuvat tiedostoon `~/.config/<projekti>/settings.json` (tai `XDG_CONFIG_HOME`-
hakemistoon). Kutsu `apply_preferences()` sovelluksen käynnistyessä, niin ne
palautuvat.

## Lisää testi

```sh
quickly add test
python3 -m unittest discover -s tests
```

Tämä luo tiedoston `tests/test_app.py`. Se tarkistaa, että jokainen UI-tiedosto on
kelvollinen ja että jokaisen moduulin voi tuoda. Tuontitarkistus ohitetaan, jos GTK 4
ei ole asennettuna.

## Avaa linkkejä

```sh
quickly add open-link
```

Tämä luo tiedoston `links.py`. `open_link(uri, parent=window)` avaa `http`-, `https`- ja
`mailto`-linkit käyttäjän oletussovelluksessa ja palauttaa, onnistuiko avaaminen. Muut
linkkityypit nostavat `ValueError`-virheen, joten ulkoa tullut linkki ei voi avata
paikallisia tiedostoja.

## Lisää dialogi tai moduuli

```sh
quickly add dialog rename-item
quickly add module task-list
```

Dialogi kysyy yhden tekstirivin ja lähettää vastauksen `accepted`-signaalilla. Enter
hyväksyy, ja Escape tai Cancel sulkee sen. Moduulissa on pieni toimiva luokka
sovelluslogiikalle ilman GTK:ta. Korvaa esimerkki omalla koodillasi.

## Lisäysten säännöt

Lisäykset käyttävät projektin valittua lisenssiä, jos sellainen on. Olemassa
olevia tiedostoja ei koskaan ylikirjoiteta. Mukana tuleva mallipohja ei sisällä
valinnaisia ominaisuuksia ennen kuin niitä pyydetään.

## Ominaisuussnippetit

Quickly löytää ominaisuudet hakemistosta `quickly/snippets/<malli>/<ominaisuus>/`.
Tiedostot ja hakemistot käyttävät samoja `{{pkg}}`-polkusijoituksia ja
`$name`-tyylisiä tekstisijoituksia kuin projektimallipohjat. Nimetyt ominaisuudet,
kuten `window`, saavat myös `$item`-, `$item_class`- ja `$item_title`-arvot.
Lisää mallipohjan lähdemerkintä projektin omiin snippetteihin, jotta se poistetaan
renderöinnissä. Säilytä kolmannen osapuolen merkinnät ja ehdot. Lisää testit
generoiduille tiedostoille ja törmäyksille, kun lisäät ominaisuuden.

## Projektin metatiedot

`quickly.json` tallentaa valitun mallipohjan, projektin nimen, Python-paketin
nimen, sovelluksen tunnuksen ja valitun lisenssitunnisteen, jos sellainen on. Uudet projektit tallentavat
myös generaattorin, skeeman ja mallipohjan versiot. Katso
[Versiot ja projektien yhteensopivuus](compatibility.md).
Projektin oman Python-paketin versio määritellään sen `pyproject.toml`-tiedostossa;
generoidut projektit eivät peri Quicklyn omia kehittäjämetatietoja.

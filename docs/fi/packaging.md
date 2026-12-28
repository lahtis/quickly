# Debian-paketointi

Aja `quickly package` generoidussa projektissa tai sen alihakemistossa.
Komento rakentaa binäärisen `.deb`-paketin `dist/`-hakemistoon `dpkg-deb`-työkalulla.

```sh
quickly package --maintainer 'Nimi <sähköposti@example.com>'
quickly package --source
```

`--source` luo myös `.tar.gz`-lähdearkiston `dist/`-hakemistoon. Tämä arkisto
sisältää projektitiedostot eikä ole Debianin `.dsc`-lähdepaketti.
Ylläpitäjä otetaan `--maintainer`-valitsimesta, sitten projektin asetuksista,
sitten Gitin `user.name`- ja `user.email`-arvoista. Aseta jokin näistä, jos
Gitillä ei ole identiteettiä.

## Projektin asetukset

Projektin nimi, versio, lyhyt kuvaus, lisenssimetatiedot ja aloituspiste
tulevat `pyproject.toml`-tiedoston `[project]`-taulusta.
Aloituspisteen nimen pitää olla sama kuin projektin nimi. Graafisen sovelluksen
aloituspiste kuuluu tauluun `[project.gui-scripts]` ja komentoriviohjelman tauluun
`[project.scripts]`. Kirjastolla ei ole aloituspistettä: aseta `library = true` tauluun
`[tool.quickly.debian]`, jolloin paketin nimeksi tulee Debianin tavan mukaan
`python3-<paketti>`.
Aseta Debian-pakettikentät `[tool.quickly.debian]`-tauluun.

```toml
[tool.quickly.debian]
long-description = "GTK 4 -sovellus muistiinpanojen järjestämiseen."
depends = ["python3 (>= 3.10)", "python3-gi", "gir1.2-gtk-4.0"]
section = "utils"
priority = "optional"
architecture = "all"
distribution = "unstable"
changelog = "CHANGELOG.md"
desktop-file = "my-app.desktop"
source-exclude = [".env", ".env.*"]
# Valinnainen
maintainer = "Nimi <sähköposti@example.com>"
copyright = "2026 Nimi"
```

`depends` sisältää Debian-pakettisuhteet. Python-riippuvuudet
`[project.dependencies]`-kentässä käyttävät eri nimeämisjärjestelmää eikä niitä
muuteta automaattisesti. Lisää ajonaikaiset Debian-paketit `depends`-kenttään.
`quickly add help-guide` lisää sinne itse paketin `yelp`.
`desktop-file` ja `changelog` ovat valinnaisia polkuja projektin juuresta.
`copyright`-kenttä voi kuvata projektin tekijänoikeuden haltijat. Jos se puuttuu,
Quickly käyttää `project.authors`-nimiä tai ohjaa lukijan lähdetiedostoihin.

Valitse projektin lisenssi komennolla `quickly license SPDX` tai
`quickly new --license`. Paketti sisältää lisenssitiedoston, jos sellainen on,
sekä copyright-dokumentin. Projekti ilman valittua lisenssiä pysyy lisensoimattomana.

[PPA-julkaisua](ppa.md) varten Quickly generoi Debian-lähdepaketin muodossa
`3.0 (quilt)`. Erillisiä `debian/patches/`-tiedostoja ei odoteta, koska
paketointi generoidaan suoraan projektin metadatasta.

## Versiot ja changelog

Päivitä `project.version` ennen julkaisun rakentamista. Määritetyssä Markdown-
changelogissa lisää `## VERSIO`-osio, joka vastaa versiota, tai käytä
`## Unreleased` paikalliseen buildiin. Myös otsikko kuten
`## [1.2.0] - 2026-12-24` hyväksytään. Quickly käyttää vastaavaa osiota,
tai `Unreleased`-osiota jos vastaavaa versiota ei ole, paketoidun changelogin
luomiseen.

Lähdearkistot jättävät pois Git-metadatan, virtuaaliympäristöt, build-tulosteet,
Python-välimuistit ja `source-exclude`-määritelmää vastaavat polut. Tarkista
arkisto ennen jakamista ja lisää tarvittaessa projektikohtaisia poissulkuja.

Projektit, jotka luotiin ennen tätä asetusta, tarvitsevat `pyproject.toml`iin
`[tool.quickly.debian]`-taulun. Kopioi esimerkki ja säädä kentät sovellukseen.

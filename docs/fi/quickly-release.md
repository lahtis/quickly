# Quicklyn julkaisu Debian-pakettina

Tämä ohje koskee itse työkalua. Jos paketoi Quicklylla luodun sovelluksen, katso
[Debian-paketointi](packaging.md).

## Rakenna

Debianissa tai Ubuntussa asenna build-riippuvuudet:

```bash
sudo apt install build-essential debhelper dh-python pybuild-plugin-pyproject \
    python3-all python3-setuptools python3-wheel dpkg-dev git
```

Aseta upstream-versio tiedostoon `quickly/_versio.py`, päivitä
`debian/changelog`, siirrä valmiit merkinnät
`CHANGELOG.md`-tiedostosta päivättyyn versio-osioon ja commitoi muutokset.
Debian-version upstream-osan pitää vastata Python-versiota. Aja sitten

```bash
./scripts/build-debian.sh
```

Skripti rakentaa commitatusta Git-snapshotista. Se kirjoittaa binäärisen
`.deb`-paketin, upstream-tarballin, Debian-lähdepaketin ja build-metadatan
hakemistoon `dist/debian/DEBIAN_VERSION/`. Se kieltäytyy ylikirjoittamasta
olemassa olevaa tulostehakemistoa. Paketit ovat allekirjoittamattomia.

Kirjoita Codebergin julkaisuteksti pakettien viereen tiedostoihin
`dist/debian/DEBIAN_VERSION/release-notes.md` ja `release-notes.fi.md`. Käytä linkeissä
täysiä verkko-osoitteita. Älä säilytä julkaisutekstejä `docs/`-kansiossa.

## Varmista ja julkaise

Asenna binääri puhtaaseen Debian- tai Ubuntu-järjestelmään komennolla
`sudo apt install ./quickly_VERSIO_REVISION_all.deb` oikealla tiedostonimellä.
Aja `quickly --version`, `man quickly` ja luo esimerkkiprojekti komennolla
`quickly new ubuntu-application my-app` ja sen jälkeen `quickly add about`
projektin sisällä. Testaa valinnainen GTK-ajo jakelun PyGObject- ja GTK 4
-pakettien kanssa.

Tarkista artefaktit ja julkaisutiedot ennen Codeberg-julkaisun luomista
vastaavalle commitille. Liitä `_all.deb`-tiedosto ja valinnaisesti
lähdepakettitiedostot. Julkaisu ja allekirjoitus ovat manuaalisia vaiheita.
Build-skripti ei lähetä mitään.

## Launchpad PPA (ylläpitäjä)

`./scripts/publish-ppa.sh` rakentaa allekirjoitetut Debian-lähdepaketit yhdelle
tai useammalle Ubuntu-sarjalle. Se on ylläpitäjän työkalu; Quickly CLI ei käytä
sitä ajonaikaisesti eikä sitä asenneta käyttäjäkomennoksi.

Edellytykset:

- [Rakenna](#rakenna)-kohdan build-riippuvuudet sekä `devscripts` (`dch`) ja
  `dput` lähetyksiä varten.
- Launchpadiin rekisteröity GPG-avain ja määritetty PPA.
- `DEBFULLNAME` ja `DEBEMAIL` asetettuna ympäristöön tai `~/.devscripts`-tiedostoon.

Skripti rakentaa commitatusta Git-refistä (oletus `HEAD`) eikä muuta työpuuta.
Se kirjoittaa artefaktit hakemistoon `dist/ppa/<versio>/`.

```bash
# Esikatselu
./scripts/publish-ppa.sh --ppa ppa:OWNER/NAME --series jammy,noble,resolute,stonking --dry-run

# Rakenna allekirjoitetut lähdepaketit
./scripts/publish-ppa.sh --ppa ppa:OWNER/NAME --series jammy,noble,resolute,stonking

# Rakenna ja lähetä
./scripts/publish-ppa.sh --ppa ppa:OWNER/NAME --series jammy,noble,resolute,stonking --upload
```

Valitsimet:

- `--ppa PPA` - Launchpad PPA -kohde (pakollinen).
- `--series SERIES` - pilkuilla/väleillä erotetut Ubuntu-koodinimet (pakollinen).
- `--version-suffix SFX` - sarjakohtaisen suffiksin eteen lisättävä suffiksi (oletus `ppa1`).
- `--key KEYID` - GPG-avaimen tunniste `dpkg-buildpackage -k` -komennolle.
- `--include-orig` / `--no-orig` - sisällytä tai jätä pois alkuperäinen lähdetarball.
- `--orig-file PATH` - käytä uudelleen olemassa olevaa orig-tarballia (käytä
  täsmälleen sitä tiedostoa, jonka Launchpad on jo hyväksynyt samalle upstream-versiolle).
- `--git-ref REF` - Git-ref, josta rakennetaan (oletus `HEAD`).
- `--upload` - aja `dput` jokaiselle rakennetulle `_source.changes`-tiedostolle.
- `--dry-run` - tulosta toimet rakentamatta tai lähettämättä.

Kun lähetät saman upstream-version useaan sarjaan, lähetä alkuperäinen
lähdetarball vain kerran. Oletus `auto`-tila sisällyttää origin ensimmäiseen
sarjaan ja jättää sen pois myöhemmistä saman ajon sarjoista. Jos aiempi lähetys
on jo hyväksynyt origin, rakenna loput sarjat `--no-orig`-valitsimella ja anna
`--orig-file` osoittamaan hyväksyttyyn orig-tarballiin. Käytä myös `--git-ref`
-viitettä committiin, joka vastaa kyseistä origia.

Lähetyksen jälkeen tarkista Launchpadin hyväksyntäsähköposti sekä PPA:n
paketti-/build-sivut. Julkaisu tapahtuu vasta kun Launchpad on rakentanut ja
julkaissut paketit.

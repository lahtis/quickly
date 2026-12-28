# Quickly 1.1.0

Luo GTK-sovellusten lisäksi komentoriviohjelmia ja kirjastoja, pidä projektit ajan
tasalla mallipohjiensa kanssa ja päivitä käännökset yhdellä komennolla.

## Kohokohdat

- Uudet mallipohjat: `ubuntu-cli` komentoriviohjelmille ja `python-library` kirjastoille.
- `quickly upgrade` tuo mallipohjan myöhemmät korjaukset projektiin ja säilyttää omat
  muutoksesi. Esikatsele niitä valinnoilla `--dry-run` ja `--diff`.
- `quickly add` kytkee uudet osat sovellukseen. Uusia snippettejä ovat muun muassa `dialog`,
  `preferences`, `treeview`, `help-guide`, `desktop-entry`, `autostart`, `indicator`,
  `open-link`, `command`, `module` ja `test`.
- `quickly add --dry-run` esikatselee lisäyksen, ja `quickly add KIND --help` kuvaa sen.
- `quickly i18n update` kerää tekstit, aloittaa uudet kielet ja näyttää käännösten tilanteen.
- `quickly new --app-id` valitsee sovelluksen tunnisteen.
- PPA:han tulevat paketit Ubuntu 22.04:lle, jota Linux Mint 21 käyttää.

## Korjaukset

- Lainausmerkit ja `&` tekijässä, verkkosivussa tai kuvauksessa eivät enää riko uusia projekteja.
- Toimimattomat projektien ja pakettien nimet hylätään ennen tiedostojen luontia.
- `quickly share ppa` jatkaa ajoa, joka epäonnistui osalle Ubuntu-sarjoista.
- `quickly add` -komennon ikkunat ja Tietoja-ikkunat voi kääntää.

Kaikki muutokset ovat [muutoslokissa](../../CHANGELOG.md).

## Asennus

Asenna PPA:sta [asennusohjeen](installation.md) mukaan, tai lataa
`quickly_1.1.0-1_all.deb` julkaisun asseteista ja aja

```bash
sudo apt install ./quickly_1.1.0-1_all.deb
quickly --version
```

# Quickly 1.0.1

Korjaa pakkaustestin, joka riippui globaalista Git-maintainer-asetuksesta ja
pystyi epäonnistumaan puhtaissa build-ympäristöissä, kuten Launchpadin
PPA-buildereissa.

## Korjaukset

- Tee package-JSON-testeistä riippumattomia globaalista Git
  `user.name`/`user.email` -asetuksesta.

## Asennus

Lataa `quickly_1.0.1-1_all.deb` julkaisun asseteista ja aja

```bash
sudo apt install ./quickly_1.0.1-1_all.deb
quickly --version
```

# Quickly 1.0.0

Vakauttaa Quickly 1.0:n CLI/JSON-sopimuksen ja koventaa julkaisu- ja
mallipohjatyönkulkuja. Tämä julkaisu lisää myös monisarja-PPA-jaon,
käännetyt man-sivut, täydellisen suomenkielisen dokumentaation ja vahvemmat
CI-tarkistukset.

## Kohokohdat

- Lukitsee dokumentoidun JSON/CLI-sopimuksen ja parantaa jäsenneltyä virheenkäsittelyä.
- Tukee useaa Ubuntu-sarjaa yhdellä `quickly share ppa` -ajolla sarjakohtaisella
  oletusversioinnilla.
- Lisää man-sivujen käännökset ja täydellisen suomenkielisen `docs/fi/`-dokumentaation.
- Koventaa template-/polkukäsittelyä ja lisää oikeat Debian-integraatiosavupolut.
- Ajaa `ruff`- ja `coverage`-tarkistukset CI:ssä kanonisen `unittest`-ajon rinnalla.

## Asennus

Lataa `quickly_1.0.0-1_all.deb` julkaisun asseteista ja aja

```bash
sudo apt install ./quickly_1.0.0-1_all.deb
quickly --version
```

# Quickly 0.3.0

Uusien `ubuntu-application`-projektien oletusrakenne on nyt `src/`-layout.
Mukana tulevat oletuksena About-dialogi ja gettext-lokalisointirunko, sekä
`quickly i18n compile` kieliluetteloiden kääntämiseen.

## Asennus

Lataa `quickly_0.3.0-1_all.deb` julkaisun asseteista ja aja

```bash
sudo apt install ./quickly_0.3.0-1_all.deb
quickly --version
```

# Quickly 0.1.2

Päivittää Debian-asennusohjeet, CI-dokumentaation ja julkaisumuistiot. Tämä
paketti sisältää edelleen 0.1.1:ssä lisätyt asennuksen jälkeiset ja
päätteen keskeytyksen korjaukset.

## Asennus

Lataa `quickly_0.1.2-1_all.deb` julkaisun asseteista ja aja

```bash
sudo apt install ./quickly_0.1.2-1_all.deb
quickly --version
```

## Quickly 0.1.1

Korjaa Debian-asennuksen jättämällä mallipohjadatan pois Pythonin
tavukäännöksestä. Päätteen keskeytykset pysäyttävät nyt käynnissä olevat
sovellukset.

### Asennus

Lataa `quickly_0.1.1-1_all.deb` julkaisun asseteista ja aja

```bash
sudo apt install ./quickly_0.1.1-1_all.deb
quickly --version
```

## Quickly 0.1.0

Ensimmäinen Debian-paketti modernille Quickly-projektigeneraattorille.

### Kohokohdat

- Luo GTK 4 Python -projekteja mukana tulevasta Ubuntu-sovellusmallipohjasta.
- Lisää ikkunoita ja About-dialogeja, muokkaa lähteitä, aja sovelluksia ja
  tallenna Git-commitit.
- Valitse projektin lisenssi riippumatta Quicklyn GPL-3.0-or-later -lisenssistä.
- Rakenna Debian-paketteja ja valmistele paikallisia julkaisuja tai Launchpad
  PPA -lähetyksiä generoiduille projekteille.
- Käytä omia mallipohjia polusta `~/.config/quickly/templates/` ja pyydä
  jäsennelty tuloste `--json`-valitsimella.
- Lue komentomanuaali komennolla `man quickly`.

### Asennus

Lataa `quickly_0.1.0-1_all.deb` julkaisun asseteista ja aja

```bash
sudo apt install ./quickly_0.1.0-1_all.deb
quickly --version
```

GTK-sovelluksen ajaminen vaatii PyGObjectin ja GTK 4:n. Cambalache on valinnainen
käyttöliittymän muokkaukseen. Paketti on allekirjoittamaton ja arkkitehtuuriltaan
`all`.

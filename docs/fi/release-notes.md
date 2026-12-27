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

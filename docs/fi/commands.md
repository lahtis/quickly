# Komentoviite

Aja `quickly --help` nähdäksesi käytettävissä olevat komennot.

## Yleiset valitsimet

- `quickly --help` tulostaa komento-ohjeen.
- `quickly --version` tulostaa Quickly-version.
- `quickly --about` tulostaa version ja kehittäjän.
- `--json` pyytää jäsennellyn tuloksen. Katso [JSON-ohje](json.md) kentistä,
  poistumiskoodeista ja vuorovaikutteisten komentojen rajoituksista.

## Luo projekti

Käytä `quickly tutorial [--dir POLKU] [--name NIMI] [--license SPDX]`
ohjattuun esittelyyn. Se voi luoda projektin ilman olemassa olevaa projektia.
Katso [tutoriaaliohje](tutorial.md) navigoinnista ja tallennusvaihtoehdoista.

```sh
quickly new ubuntu-application my-app [--dir POLKU] [--no-git] [--license SPDX]
    [--author NIMI] [--website URL] [--description TEKSTI] [--app-id TUNNUS]
```

Projektin nimen täytyy alkaa pienellä kirjaimella ja sisältää pieniä kirjaimia,
numeroita, yhdysmerkkejä tai alaviivoja. Merkkejä tarvitaan vähintään kaksi.
Pythonin varatut sanat, kuten `class`, ja sovelluksen tarvitsemien
Python-moduulien nimet, kuten `signal` tai `gi`, hylätään. `--dir` valitsee ylähakemiston ja
oletuksena on nykyinen hakemisto. Git alustetaan oletuksena; ohita se
valitsimella `--no-git`. Quickly tarkistaa, että Git-alustus onnistui. Jos
alustus epäonnistuu generoinnin jälkeen, projektitiedostot jäävät levylle.
Aja `git init` projektihakemistossa yrittääksesi uudelleen. `--license` valitsee
tuetun SPDX-lisenssitunnisteen. Ilman sitä projektille ei valita lisenssiä.
Käytä `--license none` tehdäksesi valinnan eksplisiittiseksi.
`--author`, `--website` ja `--description` tallennetaan tiedostoon
`quickly.json` ja näytetään Tietoja-ikkunassa. Kuvaus on myös paketin lyhyt
kuvaus `pyproject.toml`-tiedostossa. Jokaisen on oltava yksirivinen;
lainausmerkit ja muut erikoismerkit suojataan generoiduissa tiedostoissa.
`--app-id` asettaa sovelluksen tunnuksen, esimerkiksi `com.example.MyApp`. Käytä
hallitsemaasi verkkotunnusta. Oletus `org.example.<Nimi>` on vain paikkamerkki;
valitse oma tunnus ennen sovelluksen julkaisua.
Katso [Git-ohje](git.md) alustusvirheistä ja ensimmäisestä commitista.

## Työskentele projektissa

Aja nämä komennot Quickly-projektin sisältä tai sen alihakemistosta:

- `quickly run [-- SOVELLUS_ARGIT...]` käynnistää sovelluksen Pythonilla.
  Jos projektissa ei ole ohjelmaa, kuten `python-library`-projektissa, se kertoo asian
  ja neuvoo, miten testit ajetaan.
- `quickly edit` avaa Python- ja GTK UI -lähdetiedostot `EDITOR`-ympäristömuuttujan
  määrittämässä komennossa. Esimerkiksi aja `EDITOR="code --wait" quickly edit`,
  jos Visual Studio Code on asennettu. Lainatut argumentit ovat tuettuja. Komento
  ajaa ilman shelliä ja palauttaa editorin poistumiskoodin. Piilotetut hakemistot,
  build-tulosteet ja Python-välimuistihakemistot ohitetaan.
- `quickly save "VIESTI"` valmistelee projektin muutokset ja luo Git-commitin.
  Se vaatii olemassa olevan repositorion eikä koskaan pushaa. Katso
  [Git-ohje](git.md) valmistelukäyttäytymisestä ja virheistä toipumisesta.
- `quickly design` avaa projektin Cambalachessa. Se etsii projektihakemistosta
  ja sen alihakemistoista `.cmb`-tiedostoja, suosien lähintä ja sitten
  aakkosjärjestyksessä ensimmäistä polkua. Jos tiedostoa ei ole, Quickly tulostaa
  ohjeet uuden luomiseen generoidun UI-tiedoston kanssa. Se etsii `main.ui`-tiedoston
  tavallisesta pakettisijainnista ja sitten alihakemistoista.
  Jos projektissa ei ole käyttöliittymää, kuten `ubuntu-cli`-projektissa, se kertoo asian
  ja lopettaa.
- `quickly add` (tai `quickly add --list`) listaa nykyisen projektin templaten
  saatavilla olevat snippetit. `quickly add TYYPPI --help` näyttää, mitä tiedostoja
  snippet luo ja miten niitä käytetään. Lisää mihin tahansa lisäykseen `--dry-run`, niin näet
  luotavat ja muuttuvat tiedostot sekä ristiriidat ilman, että mitään kirjoitetaan. Jos
  lisäys epäonnistuu, Quickly palauttaa projektin ennalleen.
- `quickly add` kytkee uuden osan sovellukseen lisäämällä rivejä merkkien kohdalle, kuten
  `# quickly:startup`. Jos merkki puuttuu, lähdetiedostoihisi ei kosketa ja saat lisättävät
  rivit näkyviin. `--no-wire` toimii aina näin. `--set NIMI=ARVO` asettaa arvon, jonka
  `quickly add TYYPPI --help` luettelee. Katso
  [Näin snippetit kytkeytyvät](templates.md#näin-snippetit-kytkeytyvät).
- `quickly snippet list` listaa nykyisen projektin templaten saatavilla olevat snippetit.
- `quickly add window NIMI` luo ikkunaluokan ja GtkBuilder UI -tiedoston
  mallipohjan snippetistä ja lisää valikkokohdan, joka avaa ikkunan. Uudet tiedostot
  lisätään myös `po/POTFILES.in`-luetteloon kääntämistä varten.
- `quickly add about` luo About-dialogimoduulin ja UI-tiedoston. Uusissa
  `ubuntu-application`-projekteissa About-dialogi on jo oletuksena; tämä komento
  on pääasiassa vanhemmille projekteille, joissa sitä ei ole. Se tulostaa
  esimerkin dialogin avaamisesta ja kieltäytyy ylikirjoittamasta olemassa olevia
  tiedostoja.
- `quickly add preferences`, `add dialog NIMI`, `add treeview NIMI`, `add help-guide`,
  `add autostart`, `add indicator`, `add desktop-entry`, `add open-link`, `add test` ja
  `add module NIMI` on kuvattu ohjeessa
  [Mallipohjat ja generoidut projektit](templates.md).
- `quickly add command NIMI` ja `add module NIMI` ovat `ubuntu-cli`-projektien snippetit,
  `add module NIMI` ja `add test NIMI` taas `python-library`-projektien.
- `quickly upgrade [--dry-run] [--diff] [--yes] [--merge]` tuo mallipohjan uudet
  korjaukset projektiin ja säilyttää omat muutoksesi. Katso
  [Päivitä projekti](compatibility.md#päivitä-projekti).
- `quickly license SPDX` vaihtaa projektin `LICENSE`-tiedoston ja päivittää
  `quickly.json`-lisenssitunnisteen, hallitun README-merkinnän ja
  paketointimetatiedot. Se päivittää Quicklyn aiemmin lisäämät lähdemerkinnät.
- `quickly package [--maintainer 'Nimi <sähköposti>'] [--source]` rakentaa
  `.deb`-tiedoston `dist/`-hakemistoon. `--source` luo myös lähdearkiston.
  Katso [paketointiohje](packaging.md) projektin asetuksista ja ylläpitäjän
  valinnasta.
- `quickly release [--dry-run] [--yes] [--tag NIMI] [--maintainer 'Nimi <sähköposti>']`
  esikatselee tai luo paikalliset julkaisuartefaktit ja merkatun Git-tagin.
  Katso [julkaisuohje](releases.md) vaatimuksista ja vahvistuksesta.
- `quickly share ppa [--dry-run] [--yes]` valmistelee ja lähettää lähdepaketin
  määritettyyn Launchpad PPA:han. `quickly share --ppa` on sama komento.
  `--distribution` hyväksyy yhden tai useamman pilkuilla erotetun Ubuntu-sarjan.
  `--signing-key` ja `--package-version` korvaavat asetetun avaimen ja version.
  Katso [PPA-ohje](ppa.md) asetuksista, allekirjoituksesta ja palautumisesta.
- `quickly i18n update [--lang KIELI] [--dry-run]` poimii `po/POTFILES.in`-luettelon
  tiedostojen tekstit jokaisen kielen `.po`-tiedostoon ja säilyttää valmiit käännökset.
  `--lang` päivittää yhden kielen tai aloittaa uuden.
- `quickly i18n compile [--lang KIELI] [--dry-run]` kääntää `po/<kieli>.po`
  -tiedostot muotoon `po/locale/<kieli>/LC_MESSAGES/<domain>.mo`. Katso
  [lokalisointiohje](localization.md).

# Sovelluksen keskeyttäminen

Paina `Ctrl+C` päätteessä, jossa `quickly run` ajaa sovellusta, keskeyttääksesi
sovelluksen. Quickly odottaa hetken sen sulkeutumista ja lopettaa sen, jos se
ei vastaa. Keskeytetty komento palauttaa poistumiskoodin 130.
Uudet Ubuntu-sovellusprojektit käsittelevät `SIGINT`-signaalin myös GTK-
tapahtumasilmukassa. Olemassa olevat projektit eivät muutu ja voivat lisätä oman
käsittelijänsä tarvittaessa.

# Yleisiä toipumisohjeita

- Puuttuvat työkalut: asenna raportoitu työkalu (`git`, `msgfmt`/gettext,
  `dpkg-deb`, `dput`) ja aja komento uudelleen.
- Puuttuva Git-identiteetti: aseta `user.name`/`user.email` (globaali tai
  repositoriokohtainen) ja yritä committia uudelleen.
- Likainen työpuu ennen release/share-komentoa: tee commit tai stash ensin.
- Epäonnistunut PPA-lähetys/build: tarkista artefaktit `dist/ppa/`-hakemistosta,
  korjaa raportoitu ongelma ja yritä uudelleen; älä käytä ristiriitaista versiota
  uuteen lähetykseen.
- JSON-tila: virheet palauttavat `status: "error"` -arvon, viestin ja nollasta
  poikkeavan poistumiskoodin; katso [JSON-ohje](json.md).

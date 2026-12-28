# Jatkuva integraatio

GitHub Actions -workflow tiedostossa `.github/workflows/ci.yml` ajaa pushien,
GitHub-pull requestien ja manuaalisen käynnistyksen yhteydessä. Codeberg pysyy
ensisijaisena repositoriona. Workflow ajetaan, kun muutokset saapuvat GitHub-
peiliin.

Python-jobi testaa tuetut Python-versiot. Se ajaa `ruff`-tarkistuksen (Pyflakes
ja syntaksivirheet) ja `unittest`-testit `coverage`n alla. Debian-jobi rakentaa
Quicklyn Debian-paketin commitatusta snapshotista ja asentaa sen konttiin. Se
tarkistaa projektin luonnin ja snippetit asennuksesta, ja ajaa oikean (ei-
simuloidun) `quickly i18n update`/`compile` - ja Git `quickly save` -savupolun.
Jobi rakentaa myös lähdejakelun ja wheelin ja tarkistaa eristetyn wheel-asennuksen
checkoutin ulkopuolella.

Se luo myös `ubuntu-cli`-ohjelman, asentaa sen `.deb`-paketin konttiin ja ajaa ohjelman
siellä ilman GTK:ta. `python-library`-projekti tuodaan Pythoniin sekä `.deb`-paketin että
pip-asennuksen jälkeen. Asennettu Quickly päivittää lisäksi projektin aiemmasta
mallipohjan revisiosta.

Erillinen jobi rakentaa Quicklyn paketin Ubuntu 22.04:ssä, joka on Linux Mint 21:n pohja
ja jossa on vanhempi setuptools, ja luo projektin asennetulla paketilla.

GTK-jobi käynnistää luodun sovelluksen virtuaalinäytöllä suomeksi. Se tarkistaa,
että pääikkuna, lisätty ikkuna ja Tietoja-ikkuna avautuvat ja näyttävät
käännetyn tekstin.

PPA-testit käyttävät simuloituja allekirjoitus- ja lähetystyökaluja. CI ei julkaise
Launchpadiin eikä luo julkaisuja.

## Aja tarkistukset paikallisesti

Repositorion juuresta asenna Quickly virtuaaliympäristöön ja aja:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install . build ruff coverage
python -m ruff check quickly tests
python -m coverage run -m unittest discover -s tests -v
python -m coverage report
python -m build
```

Kanoninen testikomento on:

```bash
python -m unittest discover -s tests -v
```

`pyproject.toml` sisältää myös minimaalisen pytest-asetuksen mukavuussyistä,
mutta CI ja contributor-ohjeet käyttävät `unittest`iä tuettuna ajotapana.

Debian-integraatiotestejä varten asenna `dpkg-dev`, `debhelper`, `make`, Git ja
`gettext` (`msgfmt`-työkalua varten). Testit, jotka tarvitsevat puuttuvia työkaluja,
ohitetaan ja verbose-tuloste kertoo syyn. GTK-testi tarvitsee lisäksi PyGObjectin,
GTK 4:n, Xvfb:n, `dbus-daemon`-ohjelman ja UTF-8-lokaalin. Aseta `QUICKLY_REQUIRE_GTK=1`, niin testi
epäonnistuu ohittamisen sijaan, jos jotain puuttuu.

Wheelin tarkistamiseksi asenna se toiseen virtuaaliympäristöön ja aja
`quickly new` ja `quickly add` checkoutin ulkopuolella.

## Peilin asetukset

Ylläpitäjän pitää luoda ja synkronoida GitHub-peili. Varmista, että Codeberg-
päivitys päätyy GitHubiin ja käynnistää workflow'n. Vain Codebergissa avatut pull
requestit eivät suoraan käynnistä GitHubin pull request -tapahtumia. Tarkista
niiden tulokset sen jälkeen, kun asiaankuuluvat commitit on peilattu tai avattu
GitHubissa.

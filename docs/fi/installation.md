# Asennus

## Asenna Ubuntuun PPA:sta

```bash
sudo add-apt-repository ppa:lahtis/quickly
sudo apt update
sudo apt install quickly
```

## Asenna Debian-paketista

Lataa `_all.deb`-paketti
[Codeberg-julkaisuista](https://codeberg.org/lahtis/quickly/releases), kun se
on saatavilla. Avaa pääte lataushakemistossa ja asenna se APT:lla.
Korvaa `<versio>` lataamallasi versiolla.

```bash
sudo apt install ./quickly_<versio>-1_all.deb
quickly --version
man quickly
```

APT asentaa paketin vaatimat riippuvuudet. Katso lisätiedot
[julkaisutiedoista](release-notes.md).
[Julkaisuohje](quickly-release.md) kertoo paketin rakentamisesta paikallisesti.

## Asenna lähdekoodista

Kloonaa Codeberg-repositorio ja asenna Quickly virtuaaliympäristöön:

```bash
git clone https://codeberg.org/lahtis/quickly.git
cd quickly
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
python -m pip install .
```

[PyPI-projekti nimeltä quickly](https://pypi.org/project/quickly/) on eri
LilyPond-työkalu. Käytä tälle GTK-sovellusgeneraattorille Debian-pakettia tai
Codeberg-lähdekoodia.

Virtuaaliympäristö käyttää järjestelmän paketteja, jotta jakelun Python löytää
`gi`-moduulin generoitujen sovellusten ajamiseen. Debianissa tai Ubuntussa
asenna `python3-venv`, jos virtuaaliympäristön luonti ei ole käytettävissä.
Käytä ympäristöön jakelun Pythonia ja katso GTK-vaatimukset alta.

Varmista, että komento on käytettävissä:

```sh
quickly --version
quickly --help
```

## Kehitysasennus

Muokattavaa asennusta varten aktivoi ympäristö ja aja checkout-juuresta:

```sh
python -m pip install -e .
```

## Git

`quickly new` käyttää Gitiä oletuksena. Asenna Git jakelusi paketinhallinnalla
tai ohita alustus valitsimella `--no-git`. Katso lisätiedot
[Git-ohjeesta](git.md).

## Generoidun sovelluksen vaatimukset

`ubuntu-cli`- ja `python-library`-mallipohjat tarvitsevat vain Pythonin.
`ubuntu-application`-mallipohja luo GTK 4 -sovelluksen. Ubuntussa sen ajonaikaiset
riippuvuudet asennetaan komennolla:

```sh
sudo apt install python3-gi gir1.2-gtk-4.0
```

Komennolla `quickly add help-guide` lisätyt ohjesivut avautuvat Yelpissä, joka on paketissa
`yelp`.

`quickly design` -komento vaatii myös Cambalachen. Asenna se jakelusi
paketinhallinnalla tai Flatpakilla:

```sh
flatpak install flathub ar.xjuan.Cambalache
```

## Paketointivaatimukset

`quickly package` rakentaa Debian-paketin ja vaatii `dpkg-deb`-työkalun, joten
aja se Debianissa tai Ubuntussa.

Launchpad-julkaisua varten asenna [PPA-ohjeessa](ppa.md) luetellut lisätyökalut.

## Man-sivu

Quicklyn asennuksen jälkeen voit lukea komentomanuaalin komennolla
`man quickly`. Se näkyy omalla kielelläsi, jos käännös on olemassa. Sivu kuvaa asennettua
versiota. Lähdekoodin sivun voit lukea repositorion juuressa komennolla
`man ./docs/man/fi/man1/quickly.1`.

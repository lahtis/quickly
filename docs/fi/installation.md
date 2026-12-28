# Asennus

## Ubuntu ja Linux Mint 22 (suositeltu)

Jos käytät Ubuntua tai Ubuntu-pohjaista Linux Mint 22:ta (Cinnamon, MATE tai Xfce),
asenna Quickly Launchpad PPA:sta. Saat päivitykset muiden järjestelmäpäivitysten mukana.

```bash
sudo add-apt-repository ppa:lahtis/quickly
sudo apt update
sudo apt install quickly
```

Linux Mint valitsee pohjana olevan Ubuntu-version paketit automaattisesti. PPA:ssa ei ole
paketteja Linux Mint 21:lle, jonka pohjana on Ubuntu 22.04. Käytä siinä Debian-pakettia.

## Debian, LMDE ja Linux Mint 21

Lataa `_all.deb`-paketti
[Codeberg-julkaisuista](https://codeberg.org/lahtis/quickly/releases). Kaikille näille
järjestelmille on yksi yhteinen paketti, joten tiedostoa ei tarvitse valita version mukaan:

| Järjestelmä | Pohja |
| --- | --- |
| Debian 13, LMDE 7 | Debian 13 (Trixie) |
| Debian 12, LMDE 6 | Debian 12 (Bookworm) |
| Linux Mint 21, 21.1, 21.2 ja 21.3 | Ubuntu 22.04 (Jammy) |

Avaa tiedosto kaksoisnapsauttamalla, tai avaa pääte lataushakemistossa ja asenna paketti
APT:lla. Korvaa `<versio>` lataamallasi versiolla.

```bash
sudo apt install ./quickly_<versio>-1_all.deb
quickly --version
man quickly
```

Näin asennettu paketti ei päivity automaattisesti. Lataa ja asenna uusi paketti, kun uusi
versio julkaistaan.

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

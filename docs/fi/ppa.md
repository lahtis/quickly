# Julkaisu Launchpad PPA:han

`quickly share` rakentaa Debian-lähdepaketin puhtaasta Git-commitista ja
lähettää sen Launchpadin Personal Package Archiveen (PPA). Launchpad rakentaa
binääripaketit asynkronisesti. Onnistunut lähetys ei vahvista julkaisua.

## Vaatimukset

Projektin pitää olla Git-repositorion juuri, työpuun pitää olla puhdas ja
commitin pitää olla olemassa. Määritä projektin metatiedot kuten
[paketointiohjeessa](packaging.md) kuvataan. Projektin pitää käyttää generoitua
Python-sovellusrakennetta. Olemassa olevat `debian/`-hakemistot, Git-submoduulit
ja symboliset linkit viedyssä snapshotissa eivät ole tällä hetkellä tuettuja.

Jos työpuu on likainen, Quickly listaa muuttuneet polut ja ehdottaa commitointia
tai stashia. `git stash -u` sisältää myös seuraamattomat tiedostot.

Asenna Debian-paketointityökalut, debhelper, devscripts ja dput. Komento käyttää
työkaluja `dpkg-buildpackage`, `dpkg-source`, `dh`, `make`, `debsign` ja `dput`.
Jos dput puuttuu, Quickly raportoi
`dput was not found. Install it with: sudo apt install dput`.
Lähettäjällä pitää olla Launchpad-tili, jolla on oikeus lähettää PPA:han, sekä
OpenPGP-allekirjoitusidentiteetti, joka on rekisteröity kyseiselle tilille.
Katso [Launchpadin lähetysohje](https://ubuntu.com/docs/launchpad/user/how-to/packaging/ppa-package-upload/).

## Määritä kohde

Lisää taulu projektin `pyproject.toml`-tiedostoon ja korvaa esimerkkiarvot.

```toml
[tool.quickly.share.ppa]
name = "your-team/your-ppa"
distribution = "noble"
version = "0.1.0-0ppa1"
# Valinnainen allekirjoitusavaimen tunniste
# signing-key = "YOUR_KEY_ID"
```

`distribution` on Ubuntun sarjan koodinimi tai pilkuilla/väleillä erotettu
lista sarjoja. Debian-version upstream-osan pitää vastata `project.version`-arvoa.
Jos version jättää pois, oletus on yhden sarjan tapauksessa projektin versio ja
perässä `-0ppa1`, tai usean sarjan tapauksessa `-0ppa1~<sarja>1` per sarja.
Kasvata Debian-revisiota, kun lähetät saman upstream-version uudelleen. Älä
aseta eksplisiittistä `version`/`--package-version`-arvoa, kun lähetät useaan
sarjaan yhdellä ajolla. Nosta upstream-versiota aina kun commitoitu lähdesisältö
muuttuu, koska Launchpad odottaa samaa alkuperäistä tarballia tietylle
upstream-versiolle. Pidä allekirjoitussalaisuudet projektiasetusten ulkopuolella.

## Esikatsele ja lähetä

```sh
quickly share ppa --dry-run
quickly share ppa
```

`quickly share --ppa` valitsee saman määritetyn kohteen. Ohita asetuksia yhdelle
ajolle valitsimilla `--ppa OMISTAJA/NIMI`, `--distribution KOODINIMI`,
`--package-version VERSIO` tai `--signing-key AVAIN_ID`. Käytä
`--maintainer 'Nimi <sähköposti>'` paketin ylläpitäjän ohittamiseen.

Esikatselu validoi paikallisen asetuksen ja Git-tilan ilman buildia tai lähetystä.
Lähetys pyytää vahvistuksen. Käytä `--yes` eksplisiittisesti valtuutettuun
automaatioon. JSON-lähetys vaatii `--yes`; esikatselu voi käyttää
`--dry-run --json`.

Lähdepaketti rakennetaan väliaikaishakemistoon. Lähdetarball, Debian-paketointiarkisto,
`.dsc` ja lähteen `.changes` säilytetään `dist/ppa/`-hakemistoon käyttäen Debianin
lähdemuotoa `3.0 (quilt)`. Erillisiä patcheja ei odoteta, koska paketointi
generoidaan projektin metadatasta. Quickly allekirjoittaa lähdemuutokset
`debsign`-työkalulla ja lähettää ne `dput`-työkalulla. Olemassa olevia
tulostehakemistoja ei koskaan ylikirjoiteta.

## Toipuminen virheestä

Tarkista säilytetyt tiedostot ja raportoitu työkalun virhe. Korjaa ongelma ja aja
sama komento uudelleen samasta commitista. Quickly kirjaa jokaisen tuloksen
tulostehakemiston `quickly-upload.json`-tiedostoon:

- Jo lähetetyt sarjat ohitetaan.
- Epäonnistunut sarja rakennetaan uudelleen. Sen aiempi tulostehakemisto saa
  päätteen `.failed-1` (sitten `.failed-2` ja niin edelleen).

Jos jokin sarja on jo lähetetty ja korjaus vaatii uuden commitin, nosta versiota.
Quickly ei lähetä samaa versiota kahdesta commitista. Tulostehakemisto, jossa ei
ole vastaavaa kirjausta (esimerkiksi vanhemman Quicklyn tai toisen PPA:n jäljiltä),
on siirrettävä syrjään käsin. Jos allekirjoitus onnistui mutta vain lähetys
epäonnistui, allekirjoitettu `_source.changes` ja sen viittaamat tiedostot voi
lähettää `dput`-komennolla kohteen tarkistamisen jälkeen. Tarkista PPA-sivulta
hyväksyntä- ja build-tila.

[Lähdepakettiohje](https://ubuntu.com/docs/launchpad/user/reference/packaging/ppas/building-a-source-package/)
kuvaa vain lähteen sisältävän lähetyksen muodon.

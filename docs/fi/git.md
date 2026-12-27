# Git ja projektin luonti

`quickly new` alustaa Git-repositorion generoidussa projektissa oletuksena.
Git pitää olla asennettuna. Quickly tarkistaa alustuksen jälkeen, että
projektihakemisto on repositorion juuri. Repositoriossa ei ole vielä committeja.

```sh
quickly new ubuntu-application my-app
cd my-app
git status
```

## Ohita alustus

Käytä `--no-git`, kun haluat hallita versionhallintaa itse.

```sh
quickly new ubuntu-application my-app --no-git
```

Tämä ohittaa `git init` -komennon projektihakemistossa. Projekti, joka luodaan
olemassa olevan repositorion sisään, voi silti näkyä kyseisen ylärepositorion
seurannassa. [Ohjattu tutoriaali](tutorial.md) ohittaa myös Git-alustuksen.

Jos haluat alustaa repositorion myöhemmin, siirry projektihakemistoon ja aja
`git init` ennen repositoriokohtaisen identiteetin asettamista tai commitin
tekemistä.

## Ensimmäinen commit

Aseta Git-identiteettisi, jos sitä ei ole vielä määritetty. Korvaa esimerkkiarvot
omalla nimelläsi ja sähköpostiosoitteellasi. Jos haluat määrittää identiteetin
kaikille repositorioille, käytä seuraavia komentoja.

```sh
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```

Jätä `--global` pois, jos haluat määrittää identiteetin vain nykyiselle
repositoriolle. Sen jälkeen valmistele ja commitoi projekti.

```sh
git add -A
git commit -m "Initial application"
```

Aja nämä komennot projektihakemistossa. `git add -A` valmistelee lisäykset,
muutokset ja poistot. Tarkista `git status` ennen committia.
[Paikallinen julkaisuprosessi](releases.md) vaatii, että projekti on
repositorion juuri, työpuu on puhdas ja commit on olemassa.

## Tallenna muutokset Quicklylla

```sh
quickly save "Kuvaa muutokset"
```

Aja tämä projektihakemistossa tai alihakemistossa. Quickly ajaa
`git add -A` -komennon projektin juuressa ja sitten `git commit -m` viestilläsi.
Tämä sisältää lisäykset, muutokset, poistot ja aiemmin valmistellut muutokset.
Gitin ignore-säännöt pätevät edelleen. Tarkista `git status` ennen tallennusta.
Komento ilmoittaa, jos commitoitavaa ei ole. Käytä `--json` saadaksesi commitin
ID:n `data.commit`-kentästä ja `data.saved`-lipun.

Jos valmistelu epäonnistuu, Quickly raportoi Gitin virheen ja pysähtyy. Jos
commit epäonnistuu, valmistellut muutokset voivat jäädä voimaan. Tarkista
`git status`, korjaa virhe ja yritä uudelleen. Puuttuvan identiteetin kohdalla
käytä yllä olevia asetuskäskyjä. Quickly ei alusta repositoriota eikä pushaa
muutoksia tallennuksen yhteydessä.

## Alustusvirheet

Jos Git puuttuu, asenna se tai luo projekti valitsimella `--no-git`.
Jos alustus tai tarkistus epäonnistuu tiedostojen luomisen jälkeen, Quickly
jättää projektihakemiston levylle ja raportoi virheen. Tarkista hakemisto,
korjaa raportoitu ongelma ja aja `git init` siellä, jos haluat alustaa sen
manuaalisesti.

# Lisensointi

## Quickly ja generoidut projektit

Quickly itsessään on lisensoitu GPL-3.0-or-later -lisenssillä. Quicklyn ajaminen
ei automaattisesti aseta generoitua projektia GPL-lisenssin alle. GPLv3:n kohta 2
kattaa tulosteen vain silloin, kun sen sisältö muodostaa katetun teoksen.

Quickly antaa erillisen [mallipohjan tulosteluvan](../../quickly/TEMPLATE-LICENSE)
projektin omistamalle mallipohja- ja snippet-materiaalille. Se sallii materiaalin
käytön, muokkauksen ja jakelun ehdoilla, jotka valitset projektille, mukaan lukien
suljetut ehdot. Kolmannen osapuolen materiaali säilyttää omat ehtonsa.

## Valitse projektin lisenssi

Uusilla projekteilla ei oletuksena ole valittua lisenssiä. Valitse omalle
projektille ehdot ennen jakelua. Valitaksesi tuetun SPDX-tunnisteen luontivaiheessa:

```sh
quickly new ubuntu-application my-app --license MIT
```

Quickly kirjoittaa `LICENSE`-tiedoston, tallentaa tunnisteen `quickly.json`iin
ja päivittää projektin metatiedot sekä README:n hallitun lisenssiosion. Lähde- ja
UI-tiedostot, jotka generoidaan valitun lisenssin kanssa, saavat SPDX-merkinnän.
Valitaksesi lisenssin myöhemmin aja projektin sisällä:

```sh
quickly license MIT
```

Lisenssin vaihtaminen päivittää Quicklyn aiemmin lisäämät merkinnät. Tarkista
olemassa olevat tiedostot ja kolmannen osapuolen merkinnät, kun valitset ehtoja
olemassa olevalle projektille.

Käytä `quickly new --help` nähdäksesi nykyisessä järjestelmässä saatavilla olevat
tunnisteet. Lisenssitekstit luetaan Debian-pohjaisissa järjestelmissä polusta
`/usr/share/common-licenses`; MIT-, ISC-, BSD-2-Clause- ja
BSD-3-Clause-tekstit sisältyvät Quicklyyn. Näihin neljään Quickly täyttää kuluvan vuoden ja `quickly.json`-tiedoston
`author`-arvon:

```sh
quickly new ubuntu-application my-app --license MIT --author "Oma Nimi"
```

Ilman tekijää paikkamerkki `[fullname]` jää `LICENSE`-tiedostoon ja Quickly
muistuttaa siitä. Aseta `author` tiedostoon `quickly.json` ja aja
`quickly license` uudelleen, tai muokkaa `LICENSE`-tiedostoa. Lisenssin valinta
kirjoittaa koko `LICENSE`-tiedoston uudelleen.

Lisenssi kirjoitetaan `pyproject.toml`-tiedostoon SPDX-merkkijonona, esimerkiksi
`license = "MIT"`. Python-paketin rakentaminen vaatii tällöin setuptoolsin version
77.0.3 tai uudemman; Quickly nostaa generoidun build-vaatimuksen vastaavaksi.
`quickly package` ei käytä setuptoolsia.

Tarkista tekijänoikeusrivi ennen projektin jakelua.

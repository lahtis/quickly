# Versiot ja projektien yhteensopivuus

Quickly seuraa kolmea erillistä versiota uusien projektien `quickly.json`-tiedostossa.

- `generator_version` kertoo Quickly-julkaisun, joka loi projektin.
- `schema_version` kertoo projektin metatietomuodon.
- `template_version` kertoo mallipohjan revision, jota käytettiin luontihetkellä tai
  viimeisimmässä päivityksessä.

Sovelluksen omaa versiota ylläpidetään erikseen sen `pyproject.toml`-tiedostossa.
Quicklyn päivittäminen ei päivitä sovelluksen versiota, lisenssiä tai lähdetiedostoja.
Tiedostot päivitetään komennolla [`quickly upgrade`](#päivitä-projekti).

## Vanhemmat projektit

Projektit, joista nämä versiokentät puuttuvat, pysyvät luettavina olemassa olevien
metatietokenttien avulla. Quickly ei lisää versiokenttiä eikä migratoi tiedostoja
niitä lukiessaan. Komennot voivat silti vaatia tiedostoja tai asetuksia, jotka
sopivat käytettävään ominaisuuteen.

Quickly-komennot, jotka vain lukevat projektin metatietoja, eivät kirjoita
`quickly.json`-tiedostoa uudelleen. Komennot, jotka tarkoituksella päivittävät
projektin metatietoja (kuten `quickly license`), muuttavat vain omat kenttänsä
eivätkä lisää schema/template/generator-versiokenttiä vanhoihin projekteihin.

## Paketin nimi

`quickly.json`-tiedoston `pkg`-arvon on oltava Python-paketin nimi. Quickly hylkää
polut, kuten `../other`, eikä `quickly add` kirjoita projektin ulkopuolelle edes
symbolisen linkin kautta. Tämä suojaa sinua, kun työskentelet kloonatussa
projektissa.

## Projektirakenne

Uudet projektit sijoittavat Python-paketin hakemistoon `src/<paketti>/`.
Vanhemmat flat-layout-projektit, joissa paketti on suoraan projektin juuressa,
ovat edelleen tuettuja. Quickly tunnistaa paketin sijainnin automaattisesti.

Jos projekti ilmoittaa uudemman metatietoskeeman tai uudemman mukana tulevan
mallipohjan revision kuin asennettu Quickly tukee, projektin metatietoja lukevat
komennot raportoivat virheen. Päivitä Quickly yhteensopivaan julkaisuun ennen
uudelleenyritystä. Tuntemattomia mallipohjia ei voida tarkistaa mukana tullutta
revisiota vasten. Generaattorin versio on vain tiedoksi eikä itsessään estä käyttöä.

## Päivitä projekti

`quickly upgrade` tuo mallipohjan uudet korjaukset projektiin ja säilyttää omat
muutoksesi:

```sh
quickly upgrade --dry-run          # näytä, mitä muuttuisi
quickly upgrade --dry-run --diff   # näytä myös muuttuvat rivit
quickly upgrade                    # näytä suunnitelma ja kysy ennen kirjoittamista
```

Quickly vertaa jokaista tiedostoa alkuperäiseen ja nykyiseen mallipohjaan:

| Tilanne | Tulos |
| --- | --- |
| Et ole muuttanut tiedostoa | Se päivitetään |
| Sinä ja mallipohja muutitte eri kohtia | Muutokset yhdistetään |
| Sinä ja mallipohja muutitte samoja rivejä | Ristiriita: mitään ei kirjoiteta |
| Olet poistanut tiedoston | Se pysyy poistettuna |
| Mallipohjassa on uusi tiedosto | Se lisätään, ellei sinulla ole samannimistä |

`--merge`-valitsimella Quickly kirjoittaa myös ristiriitaiset tiedostot. Niissä on
molemmat versiot Gitin `<<<<<<<`- ja `>>>>>>>`-merkkien välissä, ja sinä valitset
oikean. Komento palauttaa silloin poistumiskoodin 1. Ristiriidaksi lasketaan myös
yhdistäminen, joka rikkoisi Python-, UI-, JSON- tai TOML-tiedoston.

Projektin pitää olla Gitissä ilman tallentamattomia muutoksia. Aja ensin
`quickly save "Before upgrade"`. Quickly ei tee committia tuloksesta, joten voit katsoa
sen komennolla `git diff`, kokeilla sovellusta ja ajaa sitten `quickly save`. Ennen
tallentamista päivityksen voi perua komennolla `git stash -u`. Jos kirjoittaminen
epäonnistuu, Quickly palauttaa kaikki tiedostot.

`--yes` ohittaa kysymyksen. Anna `--json`-valitsimen kanssa `--yes` tai `--dry-run`.

Päivitys ei koskaan muuta tiedostoja `LICENSE`, `CHANGELOG.md` ja `.gitignore`,
`po/`-hakemiston käännöksiä eikä itse lisäämiäsi tiedostoja, ja se säilyttää sovelluksen
version, tunnuksen ja lisenssin. `quickly.json`-tiedostossa muuttuu vain
`template_version`. Vanhassa projektissa kannattaa ehkä myös:

- ajaa `quickly license TUNNISTE` uudelleen, jotta lisenssi kirjoitetaan nykyisessä muodossa
- lisätä `.env` ja `.env.*` tiedostoon `.gitignore`, kuten uusissa projekteissa on.

Rajoitukset:

- `ubuntu-application`-projekteja, joiden mallipohjan revisio on 1 tai 2 tai puuttuu, ei
  voi päivittää. Niiden lähdekoodi on `src/`-hakemiston ulkopuolella.
- Omista mallipohjista luotuja projekteja ei voi päivittää, koska Quicklylla ei ole
  niiden aiempia versioita.
- Revisiolla 4 on ollut useita sisältöjä. Quickly valitsee projektiasi lähimmän. Jos
  valinta osuu hieman väärin, jokin korjaus voi puuttua tai ristiriita olla turha, mutta
  omia muutoksiasi ei ylikirjoiteta.

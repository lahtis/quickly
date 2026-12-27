# Versiot ja projektien yhteensopivuus

Quickly seuraa kolmea erillistä versiota uusien projektien `quickly.json`-tiedostossa.

- `generator_version` kertoo Quickly-julkaisun, joka loi projektin.
- `schema_version` kertoo projektin metatietomuodon.
- `template_version` kertoo luontihetkellä käytetyn mallipohjan revision.

Sovelluksen omaa versiota ylläpidetään erikseen sen `pyproject.toml`-tiedostossa.
Quicklyn päivittäminen ei päivitä sovelluksen versiota, lisenssiä tai lähdetiedostoja.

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

Automaattista projektin päivityskomentoa ei ole. Tarkista muutokset manuaalisesti
ja tee commit tai varmuuskopio ennen niiden soveltamista. Tulevan migraatiotyökalun
pitäisi esikatsella muutokset ja säilyttää käyttäjän muokkaukset ja lisenssivalinnat.

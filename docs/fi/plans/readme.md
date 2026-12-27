# Quicklyn kehityssuunnitelma

Tämä suunnitelma priorisoi Quicklyn, GTK 4- ja Python-projektigeneraattorin,
parannukset. Aloita vaiheesta, joka on merkitty **Seuraava** (**Next**), ja
päivitä sen tila, kun työ on valmis tai prioriteetit muuttuvat. Vaihe 22 on
valmis, eikä mikään vaihe ole nyt **Seuraava**. Vain vaihe 17 on enää suunniteltuna.
Valmiista vaiheista lykätyt pienemmät asiat ovat kohdassa [Lykätyt asiat](#lykätyt-asiat).

## Vaihe 1: ohjattu tutoriaali

**Tila: Valmis**

`quickly tutorial` luo projektin mistä tahansa hakemistosta. Se tukee
väliaikaista sijaintia tai ylähakemistoa, joka valitaan `--dir`-valitsimella.
Käyttäjä voi valita nimen ja lisenssin vuorovaikutteisesti tai valitsimilla
`--name` ja `--license`.

Tutoriaali opastaa käyttäjää lähdekoodin, käyttöliittymän ja sovelluksen ajon
läpi. Se tukee takaisin siirtymistä ja lopettamista. Projektit säilytetään
poistuttaessa, ja käyttäjä voi kopioida sellaisen olemassa olevaan hakemistoon
ylikirjoittamatta tiedostoja. Tutoriaali selittää lisenssivalinnan ja rajan
Quicklyn ja generoidun koodin välillä. [Tutoriaaliohje](../tutorial.md)
dokumentoi työnkulun.

## Vaihe 2: konfiguroitava Debian-paketointi

**Tila: Valmis**

Tee generoidun sovelluspaketin metadatasta konfiguroitavaa generoidussa
projektissa. Vältä kiinteitä pakettiarvoja Quicklyn toteutuksessa, erityisesti
ajonaikaisia riippuvuuksia, koska kiinteät arvot vanhentavat generaattorin
mallipohjien ja sovellusten muuttuessa.

Käytä generoidun projektin asetuksia, kuten `pyproject.toml`-tiedostoa,
paketin nimen, version, kuvauksen, lisenssin, ajonaikaisten vaatimusten ja muiden
pakettikenttien totuuden lähteenä. Validoi puuttuvat tai virheelliset arvot
selkeillä viesteillä.

Huomioitava laajuus:

- Lue paketin metatiedot ja riippuvuudet projektin asetuksista.
- Lisää selkeä versio- ja changelog-työnkulku.
- Tue lähdearkistoa `.deb`-paketin rinnalla.
- Varmista paketin sisältö ja ajonaikaiset metatiedot generoitua sovellusta vasten.

Valmistumiskriteerit:

- Generoitu projekti voi konfiguroida pakettimetadatansa muokkaamatta Quicklyn
  toteutusta.
- Projektin riippuvuuksien muuttaminen muuttaa generoidun paketin riippuvuusmetatietoja.
- Paketin tuloste sisältää tunnistettavan version ja lisenssin.
- Paikallinen paketin luonti toimii ilman hosting-palvelutiliä.

`quickly package` lukee nyt projektin metatiedot ja `[tool.quickly.debian]`-asetukset
`pyproject.toml`-tiedostosta. Se sisällyttää valitun lisenssin, tekijänoikeustiedot
ja changelogin binääripakettiin. `--source` luo myös projektin lähdearkiston.
[Paketointiohje](../packaging.md) dokumentoi asetukset ja migraation.

## Vaihe 3: mallipohjapohjaiset `quickly add` -ominaisuudet

**Tila: Valmis**

Laajenna `quickly add` -komentoa hyödyllisillä valinnaisilla sovellusosilla,
aloittaen About-dialogista/sivusta. Harkitse asetuksia ja lokalisointirunkoa
sen jälkeen, kun ensimmäisellä ominaisuudella on selkeä integrointimalli. Älä
lisää näitä ominaisuuksia oletuksena jokaiseen generoitun sovellukseen.

Ennen toteutusta tarkista historiallinen Quickly 12.08.1 -lähde ja
Ubuntu-sovellusmallipohja rakenteellisina viitteinä:

- [Quickly 12.08.1 -lähdearkisto](https://archive.ubuntu.com/ubuntu/pool/universe/q/quickly/quickly_12.08.1.orig.tar.gz)
- [Quickly Ubuntu -mallipohjapaketti](https://archive.ubuntu.com/ubuntu/pool/universe/q/quickly/quickly-ubuntu-template_12.08.1-0ubuntu2_all.deb)
- [Historiallinen `quickly add dialog` -esimerkki](https://askubuntu.com/questions/155581/how-can-i-add-new-window-to-my-project-in-using-quickly/195455)

Tarkista, miten vanha mallipohja liittää komennon generoituihin lähde- ja
UI-tiedostoihin. Käytä hyödyllistä mallirakennetta uudelleen, mutta säilytä
nykyiset GTK 4-, Python- ja template-renderöintikäytännöt.

Valmistumiskriteerit:

- `quickly add about` luo kaikki tarvittavat lähde- ja UI-tiedostot nykyiselle mallipohjalle.
- Komento antaa tiiviin integrointiesimerkin ja listaa luodut tiedostot.
- Toistuvat lisäykset eivät ylikirjoita olemassa olevia käyttäjän tiedostoja.
- Ominaisuus ja sen generoidut tiedostot dokumentoidaan englanniksi.

Historiallinen 12.08.1-arkisto käyttää add-dispatcheria, joka löytää pluginit
`store/`-hakemistosta ja yhdistää Python-moduulit UI-määritelmiin. Nykyinen
toteutus käyttää mallipohjakohtaisia snippet-hakemistoja ja GTK 4 Builder -tiedostoja.
`quickly add about` generoi valinnaisen dialogin ja tulostaa integrointiohjeet.
Olemassa oleva `quickly add window NAME` -syntaksi säilyy tuettuna.
Asetuksia ja lokalisointirunkoa voidaan harkita myöhempinä ominaisuuksina.

## Vaihe 4: editorin käyttömukavuus

**Tila: Valmis**

Lisää `quickly edit` pienenä käyttömukavuuskomentona, joka avaa nykyisen
projektin lähdetiedostot käyttäjän editorissa. Kunnioita `EDITOR`-ympäristömuuttujaa.
Jäsennä se turvallisesti, raportoi selkeä virhe jos se puuttuu tai on käyttökelvoton,
äläkä hiljaa palaa kovakoodattuun editoriin.

Valmistumiskriteerit:

- Komento toimii projektihakemistosta tai sen alihakemistoista.
- Se avaa projektin lähdetiedostot määritetyllä editorilla.
- Puuttuva tai virheellinen editoriasetus tuottaa toimivat ohjeet.

`quickly edit` avaa Python- ja GTK UI -lähteet projektin juuresta käyttäen
`EDITOR`-muuttujaa. Se jäsentää argumentit ilman shelliä, ohittaa generoidut
hakemistot ja raportoi editorin käynnistysvirheet ja poistumiskoodit.

## Vaihe 5: julkaisutyönkulku

**Tila: Valmis**

Kun paketin metatiedot ja versiohallinta ovat luotettavia, harkitse paikallista
`quickly release` -komentoa, joka valmistelee julkaisupaketin ja lähdearkiston
ja luo Git-tagin sen jälkeen, kun käyttäjä on tarkistanut julkaisun tiedot.

Pidä ensimmäinen julkaisutyönkulku riippumattomana hosting-palvelusta. Lisää
julkaisuintegraatio vasta sen jälkeen, kun nykyinen julkaisutavoite on valittu
ja dokumentoitu.

## Vaihe 6: Launchpad PPA -julkaisu

**Tila: Valmis**

Toteuta `quickly share` (ensisijainen) ja `quickly share --ppa` (alias) paikallista
PPA-julkaisua varten. Luo lähdepaketti, allekirjoita se paikallisesti ja lähetä
dputilla käyttäjän määrittämään Launchpadiin. Pidä prosessi paikallisena
auktorisoituun lähetykseen asti: Quickly ei koskaan lataa GitHubiin, Launchpadiin
eikä muualle automaattisesti.

### 6.1: asetukset ja komentoliittymä

Lisää `ppa`-kohde `pyproject.toml`-tiedostoon: `name` muodossa `owner/ppa`,
Ubuntu `distribution` (oletus `noble`), valinnainen `version` (oletus
`project.version-0ppa1`) ja valinnainen `signing-key`. Validoi kentät ja vaadi
eksplisiittinen PPA-kohde, joka tulee asetuksista, valitsimesta tai vuorovaikutteisesta
valinnasta. Älä koskaan kovakoodaa PPA:ta.

Komentomuodot: `quickly share ppa` ja `quickly share --ppa`, molemmat tukevat
`--ppa/--distribution/--package-version/--signing-key/--maintainer` sekä
`--dry-run/--yes/--json`. Ilman kohdetta näytä ohje.

### 6.2: paikallinen lähdepaketti

Rakenna vain lähdepaketti commitoidusta Git-snapshotista. Vaadi puhdas työpuu ja
olemassa oleva commit. Varmista, että versio on uudempi kuin aiemmin ladattu.
Sisällytä `.orig.tar.*`, `.debian.tar.*`/`.debian.tar.xz`, `.dsc` ja
`_source.changes`. Älä sisällytä .deb-binääriä PPA-lähetykseen. Rakenna
väliaikaiseen hakemistoon.

### 6.3: tarkistus ja lähetys

Tarjoa `--dry-run` paikallisten asetusten validointiin ja kohteen/version/sarjan/commitin
ja artefaktipolkujen esikatseluun ilman lähetystä. Vaadi vahvistus ennen lähetystä.
Tue `--yes` vain eksplisiittiseen automaatioon ja vaadi se `--json`-lähetyksessä.

Käytä käyttäjän määrittämää paketin allekirjoitusidentiteettiä ja `dput`ia.
Tarkista tarvittavat työkalut ja raportoi allekirjoitus-/lähetysvirheet toimivilla
viesteillä. Älä koskaan valitse hiljaa toista PPA:ta tai lähetä Ubuntu-arkistoon.
Raportoi PPA-URL ja erottele onnistunut lähetys valmiista Launchpad-buildista/julkaisusta.
Jätä artefaktit tarkasteltavaksi epäonnistuneen lähetyksen jälkeen. Jos `dput`
puuttuu, raportoi `dput was not found. Install it with: sudo apt install dput`.

### 6.4: dokumentaatio ja verifiointi

Dokumentoi vaatimukset, tuetut komentomuodot, asetukset, paikallinen esikatselu,
versiointi, vahvistus ja palautuminen hylätyistä lähetyksistä. Kuvaile Launchpad-tili,
PPA-oikeudet ja allekirjoitusvaatimukset linkeillä Launchpadin ohjeisiin.

Säilytä ihmisluettava tuloste ja `--json`-tulosrakenne. Sisällytä kohde, sarja,
versio, artefaktipolut, upload-tila ja PPA-URL dataan. Virheet palauttavat
nollasta poikkeavan koodin.

Valmistumiskriteerit

- Molemmat oletuskomentomuodot ratkaisevat samaan määritettyyn PPA:han.
- Vain-lähde-paketti voidaan rakentaa paikallisesti commitoiduista tiedostoista.
- Dry-run ja peruutetut pyynnöt eivät koskaan lähetä tai muuta repositoriota.
- Testit kattavat asetukset, lähdepaketin sisällön, vahvistuksen, JSONin,
  puuttuvat työkalut ja epäonnistuneet lähetykset simuloidulla uploaderilla.
- Mikään automaattinen testi ei lataa pakettia Launchpadiin.

[PPA-ohje](../ppa.md) dokumentoi `quickly share` -komennon, asetukset ja palautumisen.
Lähde- ja binääribuildit verifioidaan paikallisesti. Lähetystestit käyttävät
simuloituja allekirjoitus- ja lähetystyökaluja.

## Vaihe 7: Git-tallennuskomento

**Tila: Valmis**

Tuo tuttu `quickly save "commit message"` -työnkulku Gitiin. Toteuta se pienenä
wrapperina `git add -A` + `git commit -m "commit message"` projektin juuresta.

`quickly new` tukee jo `--no-git`-valitsinta. Oletuksena se tarkistaa, että
`git init` onnistuu ja että generoitu projekti on repositorion juuri. Puuttuva Git
ehdottaa `--no-git`-valitsinta. Tutoriaali luo edelleen projekteja ilman Gitiä.

Vaadi ei-tyhjä viesti ja olemassa oleva Git-repositorio. Kunnioita käyttäjän
Git-identiteettiä ja ignore-sääntöjä. Valmistele lisäykset, muutokset ja poistot
Gitin normaalilla käyttäytymisellä. Selitä, että aiemmin valmistellut muutokset
sisältyvät myös committiin. Älä alusta repositoriota tai pushaa etärepoon.

Pysähdy, jos valmistelu epäonnistuu. Jos muutoksia ei ole, raportoi ettei
commitoitavaa ole. Jos commit epäonnistuu, raportoi Gitin virhe ja selitä, että
valmistellut muutokset voivat jäädä. Palauta uuden commitin ID onnistumisessa ja
säilytä olemassa oleva `--json`-tulosmuoto ja poistumiskoodikäytännöt.

Käytä yhteisiä repositoriotarkistuksia `save`, `release` ja vaiheen 6 `share`
-työnkuluille. Vaadi commit ja puhdas työpuu kun julkaisu tai julkaiseminen sitä
tarvitsee. Älä koskaan alusta Gitiä implisiittisesti näistä komennoista.

Valmistumiskriteerit

- Esimerkkikomento luo commitin, joka sisältää projektin muutokset.
- Komento toimii projektin alihakemistoista ja säilyttää viestin.
- Puuttuva Git-identiteetti, valmisteluvirheet ja commit-virheet raportoidaan.
- Kun Git-identiteetti puuttuu, näytä komennot
  `git config --global user.name "Your Name"` ja
  `git config --global user.email "you@example.com"` korvattavina esimerkkeinä.
  Mainitse että `--global`in pois jättäminen asettaa identiteetin nykyiselle
  repositoriolle. Selitä että valmistellut muutokset voivat jäädä virheen jälkeen.
- Testit käyttävät väliaikaisia repositorioita ja kattavat lisäykset, poistot,
  puhtaat puut, virheenkäsittelyn ja JSON-tulosteen.
- Komentoviite selittää valmistelukäyttäytymisen ja changelog kirjaa ominaisuuden.

`quickly save` valmistelee ja commitoi muutokset projektin juuresta käyttäen
yhteisiä Git-repositoriotarkistuksia. Se raportoi commit-ID:n, käsittelee puhtaat
puut ja antaa Git-identiteettiohjeen, kun commit epäonnistuu ilman identiteettiä.
Katso [Git-ohje](../git.md) valmistelukäyttäytymisestä ja palautumisesta.

## Jatkokehityksen tiekartta

Alkuperäiset työnkulkuvaiheet ovat valmiit, mukaan lukien `quickly save` vaiheessa 7.
Seuraavat vaiheet ovat ehdotuksia seuraavalle kehityssyklille. Vahvista
jakeluvalinnat ennen ulkoista julkaisua.

## Vaihe 8: jakelupäätökset

**Tila: Valmis**

Lopullinen jakeluvaihe on vaihe 13. Quicklyn oma `.deb` julkaistaan ensin
Codebergin kautta ja sen jälkeen Launchpad PPA:ssa. Pidä tavallinen ja
muokattava lähdeasennus saatavilla kehityksen aikana.

Debian-paketointi on toteutettu vaiheessa 13.1. PyPI ja Flatpak pysyvät
valinnaisina tulevina vaihtoehtoina.

## Vaihe 9: jatkuva integraatio

**Tila: Valmis**

Aja CI GitHub Actionsissa Codeberg-repositorion GitHub-peilin kautta. Codeberg
pysyy ensisijaisena repositoriona. GitHub-peili on konfiguroitu ja peilityönkulku
pitää GitHubin synkassa Codebergin kanssa. Arvioi Woodpecker varavaihtoehtona
tarvittaessa.

Aja tarkistukset peilatuissa commiteissa ja GitHubissa avatuissa pull requesteissa.
Peilipäivitykset käynnistävät tarkoitetut workflow't. Tulokset näkyvät GitHub
Actionsissa peilatulle repositoriolle.

Kattaa tuetut Python-versiot, Debian-ympäristön pakettibuildeille ja asennuksen
rakennetusta wheelistä. Käytä simuloituja upload- ja allekirjoitustyökaluja
PPA-testeissä. Raportoi ohitetut integraatiotestit eksplisiittisesti. Pidä
julkaisu tavallisten CI-jobien ulkopuolella.

GitHub Actions -workflow on tiedostossa `.github/workflows/ci.yml`. Se ajaa
Python-versiomatriisin ja Debian build-and-install -jobin. Katso [CI-ohje](../ci.md).

Valmistumiskriteerit

- CI raportoi testi- ja pakettibuild-virheet commiteissa ja pull requesteissa.
- Putki ei koskaan lähetä Launchpadiin testien aikana.
- Kontribuuttorit voivat toistaa tarkistukset paikallisesti.

## Vaihe 10: versiot ja projektien yhteensopivuus

**Tila: Valmis**

Määritä erilliset versiot Quicklylle, projektin metatietoskeemalle ja
mallipohjarevisioille. Tallenna uusiin projekteihin riittävästi tietoa niiden
alkuperän tunnistamiseksi. Dokumentoi miten vanhoja projekteja ilman versiokenttiä
käsitellään ja testaa edustavia vanhoja projekteja.

Arvioi tuleva `quickly upgrade` -komento migraatiosääntöjen määrittämisen jälkeen.
Migraation pitää esikatsella muutokset ja säilyttää käyttäjän muokkaukset ja
lisenssivalinnat. Dokumentoi yhteensopivuusrajat ja palautuminen ennen takuun
antamista.

Uudet projektit tallentavat generaattorin, skeeman ja mallipohjan versiot
itsenäisesti. Legacy-metatiedot pysyvät luettavina ilman uudelleenkirjoitusta.
Uudemmat tunnetut skeema- ja mallipohjarevisiot hylätään metatietojen lukijoissa
päivitysohjeella. Testit kattavat legacy-metadatan ja ei-tuetut revisiot.
[Yhteensopivuusohje](../compatibility.md) dokumentoi rajat. `quickly upgrade` -komento
lisättiin myöhemmin vaiheessa 22.3.

## Vaihe 11: mallipohjien laajennettavuus

**Tila: Valmis**

Dokumentoi mukana tuleva `ubuntu-application`-mallipohja ja sen snippet-rakenne.
Päätä, ovatko käyttäjän toimittamat mallipohjat tuettu rajapinta. Nykyinen CLI
löytää mukana tulevat hakemistot; sillä ei ole konfiguroitua ulkoista
mallipohjahakupolkua.

Jos ulkoiset mallipohjat otetaan käyttöön, määritä löytäminen, nimeäminen,
muuttujat, lisenssimerkinnät, validointi ja törmäysten käsittely. Lisää
esimerkkimallipohja ja testit projektien generoinnille ja snippetien lisäämiselle.

Ulkoiset kokoelmat tuetaan `QUICKLY_TEMPLATE_PATH`-ympäristömuuttujan kautta.
Nimet ovat uniikkeja kokoelmien ja mukana tulevien mallipohjien välillä.
Mallipohjan metatiedot validoidaan ennen luontia, ja snippetit käyttävät samaa
renderöintiä ja lisenssikäsittelyä kuin mukana tuleva materiaali.
[Oma mallipohja -ohje](../custom-templates.md) ja `examples/custom-templates`
kuvaavat muodon. Testit kattavat generoinnin, snippetit, törmäykset ja
versiotarkistukset.

## Vaihe 12: palaute ja lokalisointi

**Tila: Valmis**

Dokumentoi repositorion issue-seuranta ja lisää bugiraporttipohja, joka kattaa
version, toistovaiheet, odotetun käyttäytymisen ja olennaisen tulosteen. Tarjoa
eksplisiittinen palauteväylä lähettämättä diagnostiikkaa automaattisesti.

Arvioi CLI-viestien ja generoidun sovelluksen merkkijonojen lokalisointi erillisenä
työnä. Määritä käännösten poiminta ja fallback-käyttäytyminen ennen tuettuihin
kieliin sitoutumista. Englanti pysyy oletuksena.

[Palauteohje](../feedback.md) linkittää Codeberg Issuesiin ja kuvaa manuaalisen
raportoinnin. Repositorion issue-pohja kerää toistotiedot. Ohje kuvaa erilliset
CLI- ja generoitu sovellus -lokalisoinnin tarpeet. CLI-käännökset ovat lykättyjä,
kunnes kielituki ja katalogit ylläpidetään.

## Vaihe 13: Quicklyn oma jakelu

**Tila: Valmis (lopullinen jakeluvaihe)**

### 13.1: Codeberg Debian -julkaisu

**Tila: Valmis**

Viimeistele Debian-paketoinnin metatiedot, ilmoita ajonaikaiset riippuvuudet ja
asenna CLI, mukana tulevat mallipohjat, snippetit ja lisenssimerkinnät. Pidä
versio lähteenä `quickly/_versio.py`. Asenna `docs/man/quickly.1` järjestelmän
man1-hakemistoon.

Rakenna ja asenna `.deb` puhtaassa Debian- tai Ubuntu-ympäristössä. Aja CLI
checkoutin ulkopuolella, mukaan lukien projektin luonti ja valinnaiset snippetit.
Dokumentoi toistettava Codeberg-julkaisuprosessi ja asennus julkaisuassetista.

Debian-paketointi ja commit-lähteestä rakentava skripti on toteutettu.
[Julkaisuohje](../quickly-release.md) ja [julkaisutiedot](../release-notes.md)
kuvaavat alkuperäisen paketin. Puhdas Debian/Ubuntu-asennus verifioitiin ja
`quickly_0.1.2-1_all.deb` julkaistiin Codebergissa.

### 13.2: Launchpad PPA

**Tila: Valmis**

Kun Codeberg `.deb` -julkaisutyönkulku on kunnossa, valmistele Quicklyn oma
Debian-lähdepaketti Launchpadille. Valitse tuetut Ubuntu-sarjat ja dokumentoi
versiointi, allekirjoitus, lähetysvahvistus ja asennus.

Varmista lähdepaketti paikallisesti ennen valtuutettua lähetystä. Dokumentoi
PPA-julkaisuprosessi ja erottele ladatut paketit julkaistuista buildeista.
Pidä julkaisu tavallisten CI-jobien ulkopuolella.

Ylläpitäjän PPA-skripti (`scripts/publish-ppa.sh`) rakentaa allekirjoitetut
lähdepaketit per Ubuntu-sarja ja tukee valinnaista `dput`-lähetystä.
[Julkaisuohje](../quickly-release.md) dokumentoi työnkulun. Quickly
`0.1.2-1ppa1` -lähdepaketit ladattiin `ppa:lahtis/quickly`-PPA:han ja julkaistiin
valituille Ubuntu-sarjoille.

## Vaihe 14: src-layout generoiduille projekteille

**Tila: Valmis**

Muuta generoitujen projektien oletusrakenne `src/`-layoutiksi pitäen olemassa
olevat flat-layout-projektit toimivina.

Kohderakenne uusille projekteille:

```text
my-app/
├── CHANGELOG.md
├── .gitignore
├── pyproject.toml
├── quickly.json
├── README.md
├── my-app.desktop
└── src/
    └── my_app/
        ├── __init__.py
        ├── __main__.py
        ├── app.py
        ├── window.py
        └── ui/
            └── main.ui
```

### 14.1: paketin lähteen resoluutio

Lisää yhteinen apufunktio `quickly/project.py`-tiedostoon (esim. `package_dir` tai
`source_root`), joka ratkaisee Python-pakettihakemiston. Järjestys:

1. `root/src/<pkg>` (uusi oletus)
2. `root/<pkg>` (legacy flat layout)

Päivitä komennot käyttämään apuria `root / project["pkg"]` sijaan:
`run`, `edit`, `design`, `add`, `license`, `package`, ja `release`.

### 14.2: mallipohja ja metatiedot

Siirrä `quickly/templates/ubuntu-application/{{pkg}}/` polkuun
`quickly/templates/ubuntu-application/src/{{pkg}}/`. Päivitä mallipohjan
`pyproject.toml` src-layout-paketin löytämistä ja pakettidataa varten. Päivitä
generoidun README:n teksti vastaamaan uutta rakennetta.

Tallenna layout-metatieto `quickly.json`iin uusille projekteille tarvittaessa
(valinnainen kenttä, schema-yhteensopiva). Nosta template-versiota, koska
generoitu rakenne muuttuu.

### 14.3: ajokäyttäytyminen

Pidä `quickly run` toimivana ilman projektin asennusta. Kun paketti on `src/`
-alla, aja `PYTHONPATH` osoittaen lähdejuureen (projektin juuri pysyy työ-
hakemistona). Legacy flat-layout -projektit säilyttävät nykyisen käyttäytymisen.

### 14.4: yhteensopivuus, testit ja dokumentaatio

- Uudet projektit käyttävät src-layoutia oletuksena.
- Olemassa olevat flat-layout-projektit toimivat edelleen ilman migraatiota.
- Lisää testit src-layout-generoinnille, komentokäyttäytymiselle ja legacy-fallbackille.
- Päivitä `docs/en/templates.md`, `docs/en/commands.md` tarpeen mukaan ja
  `docs/en/compatibility.md`.
- Lisää changelog-merkintä.

Valmistumiskriteerit

- `quickly new` luo `src/<pkg>/...` oletuksena.
- `quickly run/edit/design/add/license/package/release` toimivat src-layout-projekteissa.
- Olemassa olevat flat-layout-projektit toimivat edelleen.
- Dokumentaatio ja testit kattavat uuden oletuksen ja legacy-fallbackin.

## Vaihe 15: valinnaiset ikkunat ja lokalisointi generoiduissa sovelluksissa

**Tila: Valmis**

Lisää valinnaiset ikkunat ja lokalisointirunko generoituun
`ubuntu-application`-mallipohjaan. Tavoite on laajennusvalmis sovellus, jossa on
yleiset ikkunat ja toimiva käännösrakenne ilman sovelluskohtaista sisältöä.

(Alavaiheet 15.1–15.5 toteutettu: oletus About-dialogi, gettext-runko, domain
koodissa, locale-haku, paketointi tukee po/locale-luetteloita, testit ja dokumentaatio.)

Valmistumiskriteerit täyttyivät: uudet projektit sisältävät oletusikkunat ja
lokalisointirungon, `quickly run/package/share` käsittelevät uudet assetit,
olemassa olevat projektit toimivat ilman migraatiota.

## Vaihe 16: i18n-apukomennot

**Tila: Valmis (compile; update jää dokumentoiduksi)**

Lisää valinnaiset apukomennot generoidun projektin gettext-työnkululle.
Työnkulun pitää toimia ilman näitä komentoja; komentojen tulee kääriä
`docs/en/localization.md`:ssä dokumentoidut standardityökalut.

### 16.1: `quickly i18n compile`

- Kääntää `po/<lang>.po` -> `po/locale/<lang>/LC_MESSAGES/<domain>.mo`.
- Domain tulee projektin pakettinimestä (`project["pkg"]`).
- Kääntää oletuksena kaikki `po/LINGUAS`-kielet tai pyydetyn kielen.
- Vaatii `msgfmt`; selkeä virhe jos puuttuu.
- Tukee `--dry-run`/`--json`.

### 16.2: `quickly i18n update` (päätös ennen toteutusta)

- Arvioitu: xgettext/msgmerge/msginit-kääntö; jos säännöt hauraat, pidä vain
  dokumentoituna. `update` jätetty dokumentoiduksi.

### 16.3: testit ja dokumentaatio

- Testit compile-onnistumiselle, puuttuvalle msgfmt:lle, puuttuvalle PO/LINGUAS:lle ja JSONille.
- Dokumentaatio päivitetty.

## Vaihe 17: valinnainen SHL-lokalisointimoottori

**Tila: Suunniteltu**

Arvioi ja tarvittaessa integroi SHL (Self-Healing Localization) valinnaisena
lokalisointimoottorina generoiduille projekteille. SHL on erillinen, saman tekijän
projekti.

### Julkistus ja oletukset (pakollinen)

- Gettext pysyy generoitujen projektien oletuksena.
- SHL on opt-in myöhemmin, ei koskaan oletus. Suunniteltu rajapinta on eksplisiittinen
  `--engine=shl` (esim. `quickly add localization --engine=shl` tai eksplisiittinen
  template-optio). Ei koskaan hiljaista valintaa.
- Dokumentaation pitää kertoa selvästi, että SHL on erillinen saman tekijän projekti,
  ja linkittää SHL-repositorioon.
- CLI/dokumentaatio selittää mitä SHL tekee (automaattinen konekäännös puuttuville
  avaimille, ei manuaalista `.po`-työtä), kenelle sopii ja rajat.
- Kerro SHL:n beta-tila ja riskit/rajat (provider-laatu, API-avaimet/kustannukset,
  verkkokäyttö, ei käyttäjäsisällön käännöstä, API-muutokset ennen 1.0:aa).
- Mikä tahansa SHL:n lisäävä komento näyttää, että se lisää ulkoisen riippuvuuden
  ja mistä se tulee.
- Changelog/release notes kuvaa muodossa "Optional SHL localization engine
  (separate project by the same author)".

### Tekninen suunnitelma (jos toteutetaan)

- Pidä gettext-runko ennallaan; älä korvaa.
- Määritä integraatiomuoto: snippet/add-komento ja/tai template-optio.
- Map SHL JSON -lokalemalli Quickly-projektin rakenteeseen ja ajoon.
- Vältä Quickly-ytimen kytkentää SHL-ajoaikaan; mieluummin generoidun projektin
  riippuvuus/asetus.
- Testit/dokumentaatio opt-in-käyttäytymiselle, julkistustekstille ja generoidulle
  projektille.

### SHL on kirjasto (integraatiorajoitteet)

- **Ei `quickly i18n` -komentoja SHL:lle.** `quickly i18n compile` on gettext-
  spesifinen. SHL käyttää `locales/<lang>.json`-tiedostoja; ei compile-vaihetta.
- **Integraatio on kooditasoa, ei uusi CLI-työnkulku.** `quickly add localization --engine=shl`
  lisää: `self-healing-localization` riippuvuuden `pyproject.toml`iin, pienen
  `i18n.py`-wrapperin joka kutsuu `LocalizationEngine`ä, `locales/`-hakemiston,
  `localization.engine: "shl"` `quickly.json`iin. Ei uusia build-komentoja eikä
  `.po`-tiedostoja.
- **Paketointi yksinkertaisempi mutta erilainen.** `quickly package` ja
  `quickly share` sisällyttävät `locales/*.json` sovellusdatana (ei msgfmt, ei
  `/usr/share/locale`).
- **Ajonaikainen riippuvuus.** SHL on generoidun projektin normaali Python-riippuvuus,
  ei Quicklyn ajonaikainen riippuvuus.
- **Skannaus kuuluu SHL:lle.** Quickly vain kytkee kirjaston; ei toteuta skannausta.
- **Validoi ennen julkaisua:** testaa end-to-end aidolla generoidulla GTK-sovelluksella
  (source run + packaged run).

### Kitkalista

- GtkBuilder-merkkijonot (`.ui` `translatable="yes"`) vs. SHL.
- Kaksi merkkijonolähdettä (Python `_()` ja UI) eivät saa erkaantua hiljaa.
- Riippuvuus/konfiguraation näkyvyys generoidussa projektissa.
- Paketointi/data: JSON-lokaalit mukaan.
- Ajonaikainen polku: toimii `quickly run`issa ja asennettuna.
- API-vakaus: SHL on beta; kääri pienen wrapperin taakse.
- Julkistus/lisenssi: SHL on MIT ja saman tekijän; silti eksplisiittinen ja opt-in.
- Siltavaihtoehto: SHL JSON <-> gettext `.po`/`.mo` -vienti/tuonti.

Valmistumiskriteerit

- SHL on opt-in ja selvästi julkistettu saman tekijän erillisenä projektina.
- Gettext pysyy oletuksena eikä muutu.
- Dokumentaatio/changelog/release notes sisältävät julkistuksen.
- Testit kattavat opt-in-valinnan ja generoidun tuloksen.

## Vaihe 18: 1.0-valmiuden koventaminen

**Tila: Valmis**

Kovennetaan sopimukset, turvarajat ja kehittäjä-guardrail ennen 1.0-valmiutta.
Kyse on vakaasta käyttäytymisestä ja dokumentoiduista takeista, ei versionumeron
nostosta.

### 18.1: sopimukset lukkoon

- Lukitse `--json`-tuloksen muoto ja semantiikka testeillä ja dokumentaatiolla:
  kenttien nimet/tyypit, `status`/virhekäyttäytyminen, poistumiskoodit, stderr/stdout-erottelu.
- Lukitse template-metadatan/skeeman odotukset (layout- ja versiokentät).
- Lukitse gettext/Cambalache-lokalisointisopimus generoiduille projekteille:
  domain-valinta, locale-haku, translatable-käytäntö, `quickly i18n compile`.
- Päivitä komento-/viitedokumentaatio kun sopimus selkeytyy.

### 18.2: subprocess-turva ja virheenkäsittely

- Auditoi subprocess-rajat (`git`, `dpkg-buildpackage`/`dpkg-deb`, `dput`,
  `msgfmt`, editori/desktop-launcherit): argv-listat, ei shelliä, selkeät exit-koodit,
  toimivat virheet.
- Varmista ettei salaisuuksia (allekirjoitus/upload-yksityiskohdat, env-secretit)
  vuoda normaaliin tulosteeseen/virheisiin.
- Dokumentoi toipuvat virhetilat (puuttuva työkalu, virheellinen identity,
  epäonnistunut upload/build, puuttuvat gettext-työkalut).

### 18.3: template-polkujen ja layoutin turvallisuus

- Validoi `QUICKLY_TEMPLATE_PATH`-käsittely ja template-resoluution rajat;
  hylkää turvattomat/epäselvät polut/nimet.
- Regressiotestit path traversal / symlink -tapauksille.
- Pidä src-layout-oletus ja legacy flat-layout -fallback toimivina eksplisiittisillä
  testeillä.

### 18.4: oikea integraatiokattavuus

- Lisää vähintään yksi oikea (ei-simuloitu) integraatiopolku CI:hin, mieluiten
  Debian-jobissa `git`/`msgfmt`:lle.
- Pidä simuloidut testit determinismiin, mutta älä luota niihin yksin.
- Raportoi ohitetut integraatiotestit eksplisiittisesti.

### 18.5: kevyet guardrailit

- Lisää `ruff` ja coverage CI:hin (nopeat oletukset).
- Päätä ja dokumentoi kanoninen testikomento (`unittest` CI/docs; pytest-konfigi
  vain yhteensopivuutena).
- Lisää `mypy` vain kun tyyppiannotaatiot ovat ylläpidettyjä.

Valmistumiskriteerit: CI sisältää lint+coverage, yksi kanoninen testikomento
dokumentoitu, sopimukset testattu, ei `shell=True`, template-escape/symlink hylätään,
vähintään yksi oikea integraatiopolku CI:ssä.

## Vaihe 19: man-sivujen käännökset

**Tila: Valmis**

Lisää Quicklyn man-sivun käännökset pitäen englanti kanonisena lähteenä.

Valmistumiskriteerit:

- Käännetyt man-sivut olemassa polussa `docs/man/<locale>/man1/quickly.1`.
- Paketointi asentaa käännetyt man-sivut `share/man/<locale>/man1/`.
- Englanti pysyy kanonisena (`docs/en/`, `docs/man/quickly.1`).

## Vaihe 20: suomenkielinen dokumentaatiokäännös

**Tila: Valmis**

Käännä käyttäjä-facing dokumentaatio suomeksi `docs/fi/`-hakemistoon pitäen
englanti (`docs/en/`) kanonisena lähteenä.

Valmistumiskriteerit:

- `docs/fi/` peilaa `docs/en/`-sivut.
- Linkit ja komennot pysyvät oikein.
- Englanti säilyy kanonisena; suomenkielisiä docsia päivitetään muutosten mukana.

## Vaihe 21: Monisarja-PPA-jako

**Tila: Valmis**

Salli `quickly share ppa` -komennon kohdistaa useaan Ubuntu-sarjaan yhdessä ajossa.

Valmistumiskriteerit:

- `--distribution` hyväksyy pilkuilla/väleillä erotetut sarjat (myös config-merkkijono).
- Usealle sarjalle Quickly rakentaa/lähettää yhden lähdepaketin per sarja ja käyttää oletuksena sarjakohtaista Debian-versiota (`{upstream}-0ppa1~{sarja}1`); eksplisiittinen yksittäinen versio hylätään monisarja-ajossa.
- Dry-run/JSON näyttävät kaikki suunnitellut sarjat.
- Docs/changelog/testit päivitetty.

## Vaihe 22: Lisää templateja ja snippettejä

**Tila: Valmis**

Laajenna Quickly nykyisen yhden templaten ja kahden snippetin yli.

### 22.1: Snippet-katalogi

**Tila: Valmis, laajennettu vaiheessa 22.4**

Toteutuksen aikana tehdyt päätökset:

- Manifestin kentät ovat `name`, `version`, `description`, `requires_item`, `usage` ja
  `post_notes`. Kaikki snippetit vain kopioivat tiedostoja, joten `vars`, `requires`,
  `operations` ja ankkurilisäykset jätettiin pois, kunnes jokin snippet tarvitsee niitä.
- Snippetin tiedostoilla on oikeat nimensä `templates/*.tpl`-tiedostojen sijaan.
- Kytkentä näytettiin vain ohjeina. Vaihe 22.4 lisäsi automaattisen kytkennän.
- Toistettu lisäys hylätään, ja epäonnistunut lisäys perutaan kokonaan.

Tavoite: tee `quickly add` -komennosta hyödyllinen oikeassa projektikehityksessä
lisäämällä pieni, hyvin tuettu snippet-joukko ja tekemällä snippeteistä löydettäviä.

**Laatusaannot (aina):**

- Ei tyhjiä kuoria: jokaisessa UI- ja koodipohjassa pitää olla toimiva
  perusrakenne, turvallinen `None`/virhekäsittely ja järkevät muuttujapaikat.
- Todiste mukana: jokaiselle templatelle ja snippetille savutesti (renderöinti,
  `Gtk.Builder`/XML-parsinta tai vastaava tarkistus, idempotenssi / ei-ylikirjoitusta).

#### 22.1.1: Deterministinen snippet-ydin

- Lisää erillinen stdlib-only -ydinmoduuli (esim. `quickly/commands/snippets.py`
  tai `quickly/snippets_core.py`), jota sekä CLI että tulevat UI-virrat käyttävät.
- Pidä logiikka erillään argumenttiparsinnasta: CLI/GTK kutsuvat samaa plan/apply-APIa.

#### 22.1.2: Manifestiohjatut operaatiot

- Jokaisella snippetillä on `snippet.json`-metadata ja templatet (esim.
  `quickly/snippets/<template>/<name>/snippet.json` + `templates/*.tpl`).
- Manifestikentät: `name`, `version`, `description`, `vars` (oletukset/validointi),
  `requires` (template/markerit), `operations`, `post_notes`.
- Tuetut operaatiot aluksi pieninä: `copy_template` (renderöi placeholderit,
  ei ylikirjoita oletuksena). Lisää `insert_anchor`/JSON/desktop-patch vasta kun
  oikea snippet tarvitsee niitä.
- Muuttujarenderöinti tuottaa turvalliset muodot eksplisiittisesti
  (`module_name`, `class_name`, `kebab_name`) eikä luota yhteen raakamerkkijonoon.
- Lisenssiraja: snippet-templatet ja niistä generoitu koodi ovat käyttäjän
  projektissa vapaasti käytettävissä projektin omistajan valitsemilla ehdoilla
  (sama raja kuin template-outputilla). Quicklyn omaa copyright/lisenssiheaderia
  ei injektoida generoituun koodiin; lisenssiheaderit ovat vain käyttäjän
  valitsemia/vapaaehtoisia muuttujia. Dokumentoi snippet-templatejen lupa selvästi
  (README/snippets-merkintä tai olemassa oleva template-output-permission).

#### 22.1.3: Turvallisuus, plan ja idempotenssi

- `plan_snippet()` laskee deterministisen suunnitelman (write/skip/conflict)
  ennen muutoksia; `apply_snippet()` suorittaa suunnitelman.
- Tue `--dry-run` (ja JSON), joka näyttää suunnitellut muutokset.
- Polkuturva: resolvaa kohteet ja hylkää projektijuuren ulkopuolelle karkaavat polut.
- Ei sokeaa koko-tiedoston regex-muokkausta. Ankkurilisäykset vain Quicklyn
  omistamissa/generoimissa template-tiedostoissa, joissa on eksplisiittiset
  markerit (esim. `# quickly:imports` / `# quickly:actions`); muussa tapauksessa
  snippet tulostaa selkeät kytkentäohjeet.
- Idempotentti: toistettu ajo ei duplikoi ankkureita/sisältöä.
- Rollback virheessä: varmuuskopioi kosketetut tiedostot temp-snapshottiin ja
  palauta poikkeuksessa.

#### 22.1.4: Löytäminen ja ohje

- Lisää `quickly snippet list` (tai `quickly add --list`) listaamaan nykyisen
  templaten snippetit yhden rivin kuvauksella.
- `quickly add` ilman snippet-nimeä näyttää myös vaihtoehdot/ohjeen.
- `quickly add <nimi> --help` näyttää tiedostot/kytkennän/post-notes metadatasta.
- Tuntematon snippet antaa virheen, jossa näkyvät saatavilla olevat nimet.
- JSON-tuloste sisältää snippet-katalogin / suunnitellut operaatiot työkaluja varten.

Hyväksymiskriteerit:

- Snippetit löytyvät ilman lähdekoodin lukemista.
- Plain+JSON-testit kattavat listauksen/ohjeen/tuntemattoman snippetin,
  dry-run-planin, no-overwrite-käytöksen, polkukarkauksen eston, idempotenssin
  ja rollbackin virheessä.

#### 22.1.5: Ensimmäiset hyödylliset snippetit

- `preferences`/`settings`: GTK-dialogi/ikkuna + Python-moduuli + kytkentäpiste;
  tallennus oletuksena yksinkertainen XDG JSON -config (GSettings vain perustellusti).
  Ei Ubuntu Touch/CouchDB -riippuvuuksia.
- `test`: minimaalinen `tests/`-runko + yksi läpäisevä smoke-testi projektin
  dokumentoidulla testikomennolla.
- `url`/`open-link`: pieni apuri GTK/Gio-alustakäsittelijällä; mockatut testit.
- `dialog`/`module`: pieniä uudelleenkäytettäviä generaattoreita selkeillä
  kytkentäohjeilla; ei duplikoi nykyistä `window`/`about`-toimintoa.

Hyväksymiskriteerit:

- Jokaisella snippetillä on manifesti, templatet, testit ja generoitu-projekti smoke-kattavuus.
- Generoidut tiedostot läpäisevät normaalit projektitarkistukset; snippet ei
  ylikirjoita olemassa olevia tiedostoja ilman eksplisiittistä pyyntöä.
- Generoituun koodiin ei tule Quicklyn copyright/lisenssiheader-injektiota.

Viite (alkuperäisen Quicklyn snippetit, arvioitavaksi):

- Pääikkuna/valikot: `dialog` (uusi dialogi + kytkentä), `indicator`
  (AppIndicator), `help-guide` / `yelp` (ohjesivut/valikko).
- GTK/UI: `treeview` (lista/taulukkonäkymä), `preferences` (asetusikkuna +
  tallennus, esim. GSettings/dconf).
- Järjestelmäintegraatio: `desktop-entry` (`.desktop`-asetukset), `autostart`
  (käynnistys kirjautumisen yhteydessä).

Huom: alkuperäiset Quickly-snippetit olivat pieniä koodigeneraattoreita, jotka
saattoivat lisätä tiedostoja ja päivittää projektin kytkennät — eivät pelkkiä
editorin tekstinpätkiä. Käsittele CouchDB- ja Ubuntu Touch/Qt-spesifit snippetit
legacy/matalan prioriteetin asioina.

### 22.2: Template-katalogi

**Tila: Valmis**

- Lisää bundlattuja templateja `ubuntu-application`in rinnalle, testein ja
  dokumentaatiolla.
- Valmis: `ubuntu-cli` on komentoriviohjelma ja `python-library` kirjasto. Kumpikin
  tarvitsee vain Pythonin. Tarkemmat päätökset ovat
  [englanninkielisessä suunnitelmassa](../../en/plans/readme.md).
- `ubuntu-touch` jätettiin pois. Se vaatii omat rakennustyökalunsa ja paketointinsa sekä
  oikean laitteen testaamiseen.
- Pidä template-paketointi/asennussäännöt ja template-lisenssiraja eksplisiittisinä.

### 22.3: Projektin päivitys

**Tila: Valmis**

- `quickly upgrade` tuo mallipohjan uudet korjaukset projektiin ja säilyttää käyttäjän
  muutokset. Toiminta ja rajoitukset ovat
  [yhteensopivuusohjeessa](../compatibility.md#päivitä-projekti).

### 22.4: Automaattinen kytkentä ja lisää snippettejä

**Tila: Valmis**

Toteutuksen aikana tehdyt päätökset:

- Sovelluskoodin merkki on `# quickly:startup` eikä `# quickly:actions`, koska snippetit
  lisäävät siihen muutakin kuin toimintoja.
- Yhden snippetin kytkentä tehdään kokonaan tai ei lainkaan. Operaation `unless` pysäyttää
  sen, jos käyttäjällä on jo koodia, jonka kanssa se olisi ristiriidassa.
- Vanhemmat projektit saavat merkit komennolla `quickly upgrade` (`ubuntu-application`
  revisio 6, muut mallipohjat revisio 2).
- Sovellus jää taustalle käyntiin vain, kun paneelissa näkyy sen kuvake.

- **Esikatselu:** `add --dry-run` luettelee luotavat, päivitettävät, ohitettavat ja
  ristiriitaiset kohdat. JSON sisältää saman luettelon.
- **Manifesti:** `operations` lisää rivejä merkin kohdalle, `requires` nimeää tiedostot,
  joiden pitää olla olemassa, ja `vars` määrittelee arvot, jotka voi antaa valitsimella
  `--set NIMI=ARVO`.
- **Kytkentä:** mallipohjiin tulee merkkejä, kuten `# quickly:actions`. Snippet lisää
  rivinsä merkin eteen. Jos tiedosto tai merkki puuttuu tai tulos ei olisi kelvollinen,
  olemassa olevia tiedostoja ei muuteta ja ohjeet näytetään kuten ennen. `--no-wire`
  näyttää aina ohjeet.
- **Kytkettävät snippetit:** `window`, `dialog` ja `preferences` saavat valikkokohdan,
  `command` liitetään komentoihin ja kirjaston `module` julkaistaan. Snippeteissä `about`,
  `test`, `open-link` ja sovellusten `module` ei ole kytkettävää.
- **Uudet snippetit:** `treeview NIMI` (järjestettävä ja haettava taulukko),
  `help-guide` (Yelpissä avautuvat ohjesivut), `desktop-entry` (`.desktop`-tiedoston
  lisätiedot), `autostart` (käynnistys kirjautuessa) ja `indicator` (paneelin kuvake).

Valmistumiskriteerit:

- Jokainen kytkettävä snippet toimii uudessa projektissa ilman käsin muokkaamista.
- Projektissa, jossa ei ole merkkejä, olemassa oleva lähdekoodi ei muutu ja ohjeet
  näytetään.
- Epäonnistunut tai toistettu lisäys jättää projektin ennalleen teksti- ja JSON-tilassa.

Vaiheen 22 valmistumiskriteerit:

- Uudet snippetit/templatet bundlattu, dokumentoitu ja testattu.
- `quickly add` listaa/valitsee laajennetun snippet-joukon.
- `quickly upgrade` -komennolla on määritelty yhteensopivuus- ja turvallisuussopimus.

## Lykätyt asiat

Nämä lykättiin tai jätettiin valinnaisiksi valmiissa vaiheissa. Mitään niistä ei ole
aikataulutettu; tee asiasta oma vaihe ennen sen aloittamista.

- `quickly i18n update` käännösten poimimiseen ja yhdistämiseen. Vaiheet on dokumentoitu
  käsin tehtäviksi (vaihe 16.2).
- Quicklyn omien komentoriviviestien käännökset (vaihe 12).
- Quicklyn jakelu PyPI:ssä ja Flatpakina (vaihe 8).
- `mypy`-tarkistukset, kun tyyppiannotaatioita ylläpidetään (vaihe 18.5).
- `quickly upgrade` mallipohjan revisioille 1 ja 2, projekteille ilman revisiota ja omille
  mallipohjille (vaihe 22.3).

## Alkuperäisen suunnitelman ulkopuolella

- Historiallisen Bazaar-integraation palauttaminen. Vaihe 7 kattaa Git-pohjaisen
  `quickly save` -komennon.
- Historiallisen Ubuntu Software Center -lähetystyönkulun palauttaminen.
- Muut julkaisukohteet kuin Launchpad PPA vaiheessa 6.
- `ubuntu-touch`-mallipohja. Katso vaihe 22.2.

## Lisenssiraja kontribuuttoreille

Quicklyn toteutus ja projektin omistamat mallipohjalähteet käyttävät
GPL-3.0-or-later -lisenssiä. Mallipohjalähteissä on merkintä, joka poistetaan
kun Quickly tuottaa ne. Erillinen [template output permission](../../../quickly/TEMPLATE-LICENSE)
sallii tuotettujen projektin omistamien osien jakelun projektin omistajan
valitsemilla ehdoilla. Säilytä kolmannen osapuolen merkinnät ja niiden ehdot.

Generoituilla projekteilla ei oletuksena ole lisenssiä. Kun käyttäjä valitsee
lisenssin, generoidut lähde- ja UI-tiedostot saavat kyseisen tunnisteen.
Quicklyn omia copyright- ja lisenssimerkintöjä ei saa koskaan kopioida
generoituihin tiedostoihin. Pidä `debian/copyright` ja generointitarkistukset
linjassa tämän rajan kanssa.

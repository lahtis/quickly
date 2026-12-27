# Omat mallipohjat

Quickly löytää käyttäjän mallipohjat automaattisesti hakemistosta
`~/.config/quickly/templates/` ja niiden snippetit hakemistosta
`~/.config/quickly/snippets/`. Jos `XDG_CONFIG_HOME` on asetettu absoluuttiseen
polkuun, Quickly käyttää sen sijaan polkua `$XDG_CONFIG_HOME/quickly/`. Tälle
sijainnille ei tarvita ympäristömuuttujaa.

Hakemiston nimi on `templates` (l-kirjaimella). Väärinkirjoitusta `tempates` ei
tunnisteta. Laita jokainen mallipohja omaan nimettyyn hakemistoonsa, esimerkiksi
`~/.config/quickly/templates/oma-malli/quickly.json`.

Quickly löytää myös mukana tulevat mallipohjat ja kokoelmat, jotka on listattu
`QUICKLY_TEMPLATE_PATH`-ympäristömuuttujassa. Jokaisen merkinnän pitää olla
olemassa oleva absoluuttinen hakemisto, joka sisältää `templates/`-hakemiston ja
valinnaisesti `snippets/`-hakemiston. Erottele useat merkinnät alustan
polkuerottimella (`:` Linuxissa). Pidä ulkoiset polut saatavilla, kun työskentelet
projekteissa, jotka on luotu näistä mallipohjista. Käytä vain mallipohjakokoelmia,
joihin luotat.

Repositorio sisältää toimivan [esimerkkikokoelman](../../examples/custom-templates).
Asentaaksesi esimerkin oletushakemistoon repositorion juuresta, kopioi sen
hakemistot `~/.config/quickly/`-hakemistoon (tai vastaavaan XDG-polkuun).
Oletussijainnille aja

```bash
mkdir -p ~/.config/quickly/templates ~/.config/quickly/snippets
cp -R examples/custom-templates/templates/console-example ~/.config/quickly/templates/
cp -R examples/custom-templates/snippets/console-example ~/.config/quickly/snippets/
quickly new console-example my-app
```

Jos `XDG_CONFIG_HOME` on asetettu absoluuttiseen polkuun, korvaa `~/.config`
näissä komennoissa kyseisellä hakemistolla.

Väliaikaista esimerkkiä varten ilman kopiointia kokeile

```bash
export QUICKLY_TEMPLATE_PATH="$PWD/examples/custom-templates"
quickly new console-example my-app --no-git
cd my-app
quickly run
quickly add module helpers
```

## Kokoelman rakenne

```text
collection/
  templates/
    my-template/
      quickly.json
      {{pkg}}/
        __init__.py
        __main__.py
  snippets/
    my-template/
      module/
        {{pkg}}/
          {{item}}.py
```

`snippets`-hakemisto on valinnainen. Mallipohjan nimien pitää alkaa pienellä
kirjaimella ja sisältää vain pieniä kirjaimia, numeroita, yhdysmerkkejä ja
alaviivoja. Nimien pitää olla uniikkeja kaikissa määritetyissä kokoelmissa ja
mukana tulevissa mallipohjissa. Duplikaattinimet aiheuttavat virheen.

Jokaisen projektimallipohjan pitää sisältää `quickly.json`, jossa `template` on
hakemiston nimi, `template_version` on positiivinen kokonaisluku ja `name` sekä
`pkg` ovat `$name` ja `$pkg`. Quickly lisää generaattorin ja skeeman versiot
projektia luodessaan. Kasvata mallipohjan revisiota, kun muutat mallipohjan
sopimusta. Vanhoja projekteja ei koskaan kirjoiteta uudelleen automaattisesti.
Katso [Yhteensopivuus](compatibility.md).

Saman tiedoston valinnainen `_quickly_defaults`-olio määrittää tekstit, joita Quickly
käyttää, kun käyttäjä ei anna omiaan. Sitä ei kopioida projekteihin:

```json
"_quickly_defaults": {
  "description": "$title is a command-line program.",
  "summary": "$title command-line program",
  "next_steps": {"quickly run -- --help": "show the commands"}
}
```

`next_steps` sisältää komennot, jotka näytetään `quickly new` -komennon jälkeen, ja
niiden lyhyet selitykset. Aseta `"interface": false`, jos mallipohjassa ei ole
käyttöliittymää `quickly design` -komennolle.

## Sijoitukset ja snippetit

Tekstitiedostot käyttävät Pythonin string-template-sijoituksia. Saatavilla olevat
muuttujat ovat `$name`, `$pkg`, `$title`, `$class_name`, `$app_id`, `$author`,
`$website`, `$description`, `$summary` (paketin lyhyt kuvaus) ja `$year`. Käytä `$$`
kirjoittaaksesi kirjaimellisen dollarimerkin. Tuntemattomat sijoitukset jätetään
ennalleen. Polut käyttävät `{{pkg}}`-muotoa ja samoja muuttujanimiä kaksoisaaltosulkeissa.
Binääritiedostot kopioidaan muuttamatta.

Arvot suojataan tiedostotyypin mukaan. Sijoita ne lainausmerkkeihin `.py`-,
`.json`- ja `.toml`-tiedostoissa sekä teksti- tai attribuuttiarvoihin `.ui`-,
`.xml`- ja `.svg`-tiedostoissa. Muut tekstitiedostot saavat arvot sellaisinaan.

Jokainen snippet-hakemisto on ominaisuuden nimi. Aja
`quickly add OMINAISUUS NIMI` projektin sisällä. Snippetit saavat myös muuttujat
`$item`, `$item_name`, `$item_class` ja `$item_title` sekä niiden polkuvastineet.
Mukana tuleva `ubuntu-application` tukee lisäksi komentoa `quickly add about`
ilman nimeä. Olemassa olevia kohdetiedostoja ei koskaan ylikirjoiteta.

Snippet-hakemiston valinnainen `snippet.json` kuvaa ominaisuuden:

```json
{
  "name": "panel",
  "version": 1,
  "description": "Add a side panel.",
  "requires_item": true,
  "usage": ["from .${item} import ${item_class}Panel"],
  "post_notes": ["Open the panel from your window code."]
}
```

`name`-arvon on vastattava hakemiston nimeä. `requires_item` kertoo, tarvitseeko
ominaisuus nimen. `usage` sisältää koodirivejä tai komentoja ja `post_notes`
selityksiä. Molemmissa voi käyttää yllä olevia muuttujia. Quickly näyttää ne
lisäyksen jälkeen ja komennolla `quickly add TYYPPI --help`.

Seuraavat valinnaiset kentät kytkevät ominaisuuden olemassa oleviin tiedostoihin:

```json
"requires": ["src/{{pkg}}/app.py"],
"vars": {
  "side": {"default": "left", "description": "left or right", "pattern": "left|right"}
},
"operations": [
  {
    "operation": "insert",
    "file": "src/{{pkg}}/app.py",
    "marker": "quickly:startup",
    "lines": ["self.panel = ${item_class}Panel(self, \"$side\")"],
    "unless": "self.panel ="
  }
],
"wired_notes": ["The panel opens with the application."]
```

- `requires` luettelee tiedostot, joiden pitää olla olemassa ennen lisäystä.
- `vars` määrittelee lisämuuttujia. Käyttäjä asettaa ne valitsimella `--set side=right`, ja
  arvon pitää vastata koko `pattern`-lauseketta.
- `operations` lisää rivit (`lines`) kommentin `# quickly:startup` (tai
  `<!-- quickly:startup -->`) eteen merkin sisennyksellä. Laita merkki mallipohjaasi
  täsmälleen kerran. Jos jokin operaatio ei onnistu, yhtäkään ei tehdä ja Quickly näyttää
  `usage`-rivit. `unless` nimeää tekstin, jonka kanssa rivit olisivat ristiriidassa.
- `wired_notes` näytetään `usage`-rivien sijaan, kun operaatiot onnistuivat.

Projektin omistamalle lähdemateriaalille, joka voidaan tulostaa käyttäjän
valitsemin ehdoin, käytä esimerkin parillista SPDX- ja mallipohjamerkintää.
Quickly poistaa täsmälleen tuon merkinnän renderöinnissä. Säilytä kolmannen
osapuolen merkinnät ja varmista, että sinulla on oikeus jakaa materiaali aiotuilla
ehdoilla. Projektin lisenssiä ei valita oletuksena. Katso
[Lisenssin valinta](licenses.md).

`quickly run` käynnistää `python -m PAKETTI`. Muut komennot, jotka riippuvat
tietystä projektirakenteesta tai paketointimetadatasta, vaativat että mallipohja
tarjoaa nämä tiedostot ja asetukset.

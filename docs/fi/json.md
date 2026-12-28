# JSON-tuloste

Anna `--json` ennen komentoa tai sen argumenttien jälkeen saadaksesi yhden
JSON-olion stdout-virtaan. Ilman sitä tuloste on tarkoitettu päätteelle.

```sh
quickly add about --json
quickly --json add window settings
quickly release --dry-run --json
```

Komennolla `quickly run` laita sovelluksen argumentit `--`-merkin jälkeen.
Kaikki erotinmerkin jälkeen kuuluu sovellukselle, myös `--json`.

## Tuloksen muoto

Jokainen tulos sisältää nämä kentät.

| Kenttä | Tyyppi | Merkitys |
| --- | --- | --- |
| `status` | merkkijono | `ok` onnistumisessa tai `error` virheessä |
| `message` | merkkijono | Ihmisluettava kuvaus, mukaan lukien virhe jos saatavilla |
| `created` | merkkijonotaulukko | Komennon luomat polut |
| `modified` | merkkijonotaulukko | Komennon muuttamat olemassa olevat polut |
| `next_steps` | merkkijonotaulukko | Ehdotetut seuraavat toimet tai integrointiohjeet |
| `data` | olio | Komentokohtaiset lisätiedot |

Tyhjät taulukot ja oliot tarkoittavat, ettei tietoa ole. Polut ovat absoluuttisia.
`new` raportoi projektihakemiston `created`-kentässä. Tiedostoja lisäävät komennot
raportoivat yksittäiset tiedostot. Uusia kenttiä voidaan lisätä `data`-kenttään
tai tulosolioon. Kuluttajien pitäisi sivuuttaa kentät, joita ne eivät tunne.

Esimerkiksi virhe voi näyttää tältä:

```json
{"status":"error","message":"no quickly.json found here or in a parent directory. Run this inside a project created with 'quickly new'.","created":[],"modified":[],"next_steps":[],"data":{}}
```

Poistumiskoodi 0 tarkoittaa onnistumista. Nollasta poikkeava koodi tarkoittaa
virhettä ja vastaa arvoa `status: "error"`. Sovellus- ja editorikomennot
välittävät oman poistumiskoodinsa; signaalin päättämä prosessi esitetään
muodossa 128 + signaalinumero. Keskeytetty komento palauttaa poistumiskoodin 130
ja JSON-virhetuloksen viestillä `Interrupted.`. Käynnistettyjen sovellusten,
editorien ja Cambalachen tuloste menee stderr-virtaan JSON-tilassa. Se ei ole
osa JSON-tulosta. Virheviestit voivat sisältää ulkoisten työkalujen (esimerkiksi
`git`, `msgfmt`, `dpkg-buildpackage` tai `dput`) raportoimia yksityiskohtia,
jotta virheistä olisi mahdollista toipua.

## Komentokohtainen data

- `--version` ja `--about` palauttavat `version`-kentän ja `--about` myös
  `developer`-kentän.
- `add` palauttaa kentät `snippet`, `template`, `wired` ja `wiring_problem`. `wired` on
  true, kun osa kytkettiin sovellukseen, false, kun `next_steps` kertoo, miten se tehdään, ja
  null, kun kytkettävää ei ole. Dry-run palauttaa lisäksi kentät
  `dry_run`, `planned_outputs`, `planned_updates`, `skipped` ja `conflicts` ja jättää `created`- ja
  `modified`-kentät tyhjiksi.
- `upgrade` palauttaa kentät `template`, `old_revision`, `new_revision`, `dry_run` ja
  `changes`. Jokaisella muutoksella on `path`, `action` (`update`, `merge`, `add`,
  `conflict`, `deleted` tai `exists`) ja `reason`. `--diff` lisää kentän `diff`.
- `i18n update` palauttaa kentät `domain`, `languages`, `statistics`, `warnings` ja `dry_run`.
  `statistics` sisältää kielittäin määrät `translated`, `needs_review` ja `untranslated`.
  Dry-run palauttaa lisäksi kentät `planned_outputs` ja `planned_updates`.
- `license` palauttaa valitun `license`-arvon.
- `save` palauttaa `saved` ja `commit`. Kun commitoitavaa ei ole, `saved` on
  false ja `commit` on null.
- `run` ja `edit` palauttavat `application_exit_code`- tai
  `editor_exit_code`-kentän. `edit` palauttaa myös `files`.
- `design` palauttaa `project_file` (mahdollisesti null) ja `process_id`.
- `release` palauttaa `commit`, `tag`, `version` ja `notes`.
  Dry-run palauttaa `planned_outputs` ja jättää `created`-kentän tyhjäksi.
- `share` palauttaa PPA-kentät `target`, `distribution`, `version`, `commit`,
  `ppa_url`, `output_directory` ja `upload_state`. Tilat ovat muun muassa
  `preview`, `uploaded` ja `failed`. Epäonnistuneet lähetykset voivat jättää
  artefaktit `created`-kenttään. Kun pyydetään useita sarjoja, `series` sisältää
  sarjakohtaiset oliot kentillä `distribution`, `version`, `output_directory` ja
  `upload_state`. Uusintayritys ilmoittaa aiemmin lähetetyt sarjat tilassa
  `uploaded`.

Vuorovaikutteinen `tutorial`-komento hylkää `--json`-valitsimen luomatta
projektia. Se palauttaa `status: "error"` ja viestin
`tutorial does not support --json in interactive mode`. Käytä `quickly new`
ei-vuorovaikutteiseen luontiin. Komento poistuu nollasta poikkeavalla koodilla.
JSON-muodossa `release`- tai `share`-komento vaatii `--dry-run` tai `--yes`,
jotta vahvistuskehotetta ei tarvita.
`--help --json` palauttaa ohjetekstin `message`-kentässä.

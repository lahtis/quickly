# Paikalliset julkaisut

Aja `quickly release` generoidussa projektissa tai sen alihakemistossa.
Projektin pitää olla Git-repositorion juuri, työpuun pitää olla puhdas ja
commitin pitää olla olemassa. Committaa aiottu versio, changelog ja
projektimuutokset ennen julkaisua.

Committaamattomat muutokset, mukaan lukien seuraamattomat tiedostot, keskeyttävät
julkaisun ennen esikatselua, buildia tai tagia. Virhe listaa polut, jotka
`git status --porcelain` raportoi. Tarkista ja commitoi aiotut muutokset ennen
uudelleenyritystä. Virhe ehdottaa myös commit-komentoa ja `git stash -u` -komentoa
muutosten sivuun laittamiseen, mukaan lukien seuraamattomat tiedostot. Tarkista
ensin, mitä valmistellaan tai stashataan.

Jos loit projektin valitsimella `--no-git`, alusta repositorio projektin juureen
ja tee alkucommit ensin. Katso [Git-ohje](git.md).

```sh
quickly release --dry-run
quickly release
```

Esikatselu näyttää version, commitin, tagin, ylläpitäjän, julkaisutiedot ja
tulostepolut. Komento pyytää vahvistuksen ennen buildia. Käytä `--yes`
vahvistaaksesi eksplisiittisesti automaattisessa työnkulussa. `--dry-run`
vain esikattelee julkaisun.

Oletusmuotoinen merkitty tagi on `vVERSIO`. Käytä `--tag NIMI` valitaksesi toisen
nimen ja `--maintainer 'Nimi <sähköposti@example.com>'` ohittaaksesi paketin
ylläpitäjän. Katso [Debian-paketointi](packaging.md) metatiedoista ja
changelog-valinnasta.

Binääripaketti ja lähdearkisto rakennetaan commitoidusta Git-snapshotista ja
kopioidaan `dist/`-hakemistoon. Tagi luodaan vasta kun molemmat artefaktit ovat
valmiita. Olemassa olevia tageja tai tulostetiedostoja ei koskaan ylikirjoiteta.
Jos tagin luonti epäonnistuu, artefaktit jäävät `dist/`-hakemistoon ja virhe
selittää epäonnistumisen. Tarkista artefaktit ja Git-tila ennen uudelleenyritystä.

Julkaisukomento hylkää tällä hetkellä Git-submoduulit ja symboliset linkit
viedyssä snapshotissa. Git-arkiston attribuutit kuten `export-ignore` otetaan
huomioon. Komento ei pushaa tageja eikä julkaise artefakteja palveluun.

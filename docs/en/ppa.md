# Publish to a Launchpad PPA

`quickly share` builds a Debian source package from a clean Git commit and
uploads it to a Launchpad Personal Package Archive. Launchpad builds the binary
packages asynchronously. A successful upload does not confirm publication.

## Requirements

The project must be the Git repository root with a clean working tree and an
existing commit. Configure the project metadata described in the
[packaging guide](packaging.md). The project must use the generated Python
application layout. Existing `debian/` directories, Git submodules, and symbolic
links in the exported snapshot are currently unsupported.

If the working tree is dirty, Quickly lists the changed paths and suggests
committing or stashing them. `git stash -u` also includes untracked files.

Install the Debian packaging tools, debhelper, devscripts, and dput. The command
uses `dpkg-buildpackage`, `dpkg-source`, `dh`, `make`, `debsign`, and `dput`.
If dput is missing, Quickly reports
`dput was not found. Install it with: sudo apt install dput`.
The uploader needs a Launchpad account with permission to upload to the PPA
and an OpenPGP signing identity registered with that account. See the
[Launchpad upload guide](https://ubuntu.com/docs/launchpad/user/how-to/packaging/ppa-package-upload/).

## Configure the destination

Add a table to the project's `pyproject.toml` and replace the example values.

```toml
[tool.quickly.share.ppa]
name = "your-team/your-ppa"
distribution = "noble"
version = "0.1.0-0ppa1"
# Optional signing key identifier
# signing-key = "YOUR_KEY_ID"
```

`distribution` is the Ubuntu series codename, or a comma/space-separated list
of series. The upstream part of the Debian version must match `project.version`.
If omitted, the version defaults to the project version followed by `-0ppa1` for
one series, or `-0ppa1~<series>1` per series for multiple series. Increment the
Debian revision for a new upload of the same upstream version. Do not set an
explicit `version`/`--package-version` when uploading multiple series in one
run. Bump the upstream version whenever the committed source content changes,
since Launchpad expects the same original tarball for a given upstream version.
Keep signing secrets outside the project configuration.

## Preview and upload

```sh
quickly share ppa --dry-run
quickly share ppa
```

`quickly share --ppa` selects the same configured destination. Override settings
for one invocation with `--ppa OWNER/NAME`, `--distribution CODENAME`,
`--package-version VERSION`, or `--signing-key KEY_ID`. Use `--maintainer
'Name <email>'` to override the package maintainer.

The preview validates local configuration and Git state without building or
uploading. The upload asks for confirmation. Use `--yes` for explicitly
authorized automation. JSON uploads require `--yes`; previews can use
`--dry-run --json`.

The source package is built in a temporary directory. The source tarball,
Debian packaging archive, `.dsc`, and source `.changes` are retained under
`dist/ppa/` using Debian source format `3.0 (quilt)`. Separate patches are not
expected because packaging is generated from project metadata. Quickly signs the source
changes with `debsign` and sends them
with `dput`. Existing output directories are never overwritten.

## Recover from failure

Inspect the retained files and the reported tool error. Correct the problem and
run the same command again from the same commit. Quickly records each result in
`quickly-upload.json` in the output directory:

- Series that were already uploaded are skipped.
- A failed series is built again. Its earlier output directory is renamed with a
  `.failed-1` suffix (then `.failed-2`, and so on).

If one series was uploaded and the fix needs a new commit, increment the version.
Quickly does not upload the same version from two commits. An output directory
without a matching record, for example from an older Quickly or another PPA, must
be moved aside by hand. If signing succeeded and only upload failed, the signed
`_source.changes` and its referenced files can be uploaded with `dput` after
reviewing the destination. Check the PPA page for acceptance and build status.

The [source package guide](https://ubuntu.com/docs/launchpad/user/reference/packaging/ppas/building-a-source-package/)
describes the source-only upload format.

# Local releases

Run `quickly release` from a generated project or one of its subdirectories.
The project must be the Git repository root, with a clean working tree and
an existing commit. Commit the intended version, changelog, and project changes
before releasing.
Uncommitted changes, including untracked files, abort the release before the
preview, build, or tag. The error lists the paths reported by
`git status --porcelain`. Review and commit the intended changes before retrying.
The error also suggests a commit command and `git stash -u` to set changes
aside, including untracked files. Review what will be staged or stashed first.
If you created the project with `--no-git`, initialize a repository at the
project root and make an initial commit first. See the [Git guide](git.md).

```sh
quickly release --dry-run
quickly release
```

The preview shows the version, commit, tag, maintainer, release notes, and
output paths. The command asks for confirmation before building. Use
`--yes` to confirm explicitly in an automated workflow. `--dry-run` only
previews the release.

The default annotated tag is `vVERSION`. Use `--tag NAME` to select another
name and `--maintainer 'Name <email@example.com>'` to override the package
maintainer. See [Debian packaging](packaging.md) for metadata and changelog
selection.

The binary package and source archive are built from the committed Git
snapshot and copied to `dist/`. The tag is created only after both artifacts
are ready. Existing tags and output files are never overwritten. If tag creation
fails, the artifacts remain in `dist/` and the error explains the failure.
Review the artifacts and Git state before retrying.

The release command currently rejects Git submodules and symbolic links in the
exported snapshot. Git archive attributes such as `export-ignore` apply.
The command does not push tags or publish artifacts to a hosting service.

# SPDX-License-Identifier: GPL-3.0-or-later
"""Prepare a local release from a clean Git commit."""

import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path

from ..errors import QuicklyError
from ..project import find_project_root, load_project
from ..results import complete, json_enabled
from .package import build_deb, build_source_archive, package_config, release_notes


def register(subparsers):
    parser = subparsers.add_parser("release", help="prepare local release artifacts and a Git tag")
    parser.add_argument("--maintainer", help="maintainer as 'Name <email>' (default: project or Git)")
    parser.add_argument("--tag", help="Git tag name (default: v followed by the project version)")
    parser.add_argument("--dry-run", action="store_true", help="preview without building or tagging")
    parser.add_argument("--yes", action="store_true", help="confirm the displayed release without prompting")
    parser.set_defaults(func=run)


def git(root, *arguments, check=True):
    if not shutil.which("git"):
        raise QuicklyError("git is required for releases")
    try:
        result = subprocess.run(
            ["git", *arguments], cwd=root, capture_output=True, text=True, check=False
        )
    except OSError as error:
        raise QuicklyError(f"cannot run git: {error}") from error
    if check and result.returncode:
        raise QuicklyError(f"git {arguments[0]} failed: {result.stderr.strip()}")
    return result


def clean_commit(root):
    """Require the project to be the clean repository root and return its commit."""
    top = git(root, "rev-parse", "--show-toplevel").stdout.strip()
    if Path(top).resolve() != root.resolve():
        raise QuicklyError("release requires the project to be the Git repository root")
    status = git(root, "status", "--porcelain", "--untracked-files=all").stdout
    if status.strip():
        raise QuicklyError(
            "working tree is not clean. Uncommitted changes:\n"
            + status.rstrip("\n")
            + '\nCommit or stash the changes before releasing or sharing:\n'
            + '  git add -A && git commit -m "message"\n'
            + '  or: git stash -u'
        )
    return git(root, "rev-parse", "--verify", "HEAD").stdout.strip()


def validate_tag(root, tag):
    if not tag or tag.startswith("-") or git(
        root, "check-ref-format", f"refs/tags/{tag}", check=False
    ).returncode:
        raise QuicklyError(f"invalid Git tag '{tag}'. Choose another name with --tag.")
    if git(root, "show-ref", "--verify", "--quiet", f"refs/tags/{tag}", check=False).returncode == 0:
        raise QuicklyError(f"Git tag '{tag}' already exists")


def export_commit(root, commit, temporary):
    """Export only committed files into a temporary build directory."""
    entries = git(root, "ls-tree", "-r", commit).stdout.splitlines()
    if any(entry.startswith("160000 ") for entry in entries):
        raise QuicklyError("release does not support Git submodules")
    archive_path = temporary / "commit.tar"
    git(root, "archive", "--format=tar", f"--output={archive_path}", commit)
    snapshot = temporary / "project"
    snapshot.mkdir()
    with tarfile.open(archive_path) as archive:
        for member in archive:
            target = snapshot / member.name
            if not target.resolve().is_relative_to(snapshot.resolve()):
                raise QuicklyError(f"invalid path in Git archive: {member.name}")
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
            elif member.isfile():
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.extractfile(member) as source, target.open("wb") as destination:
                    shutil.copyfileobj(source, destination)
                target.chmod(member.mode & 0o777)
            else:
                raise QuicklyError(f"release does not support Git archive entry: {member.name}")
    return snapshot


def run(args):
    if json_enabled(args) and not (args.dry_run or args.yes):
        raise QuicklyError("release with --json requires --dry-run or --yes")
    root = find_project_root()
    project = load_project(root)
    commit = clean_commit(root)
    config = package_config(root, project, args.maintainer)
    tag = args.tag if args.tag is not None else f"v{config.version}"
    validate_tag(root, tag)
    notes = release_notes(config)
    names = (
        f"{config.name}_{config.version}_{config.architecture}.deb",
        f"{config.name}-{config.version}.tar.gz",
    )
    dist = root / "dist"
    for name in names:
        if (dist / name).exists():
            raise QuicklyError(f"release output already exists: {dist / name}")

    print(f"Release: {config.name} {config.version}")
    print(f"Commit: {commit}")
    print(f"Tag: {tag}")
    print(f"Maintainer: {config.maintainer}")
    for name in names:
        print(f"Output: dist/{name}")
    print("Release notes:")
    for note in notes:
        print(f"  - {note}")
    if args.dry_run:
        return complete(args, data={"commit": commit, "tag": tag, "version": config.version,
                                    "planned_outputs": [str(dist / name) for name in names],
                                    "notes": notes})
    if not args.yes:
        try:
            answer = input("Create these artifacts and tag? [y/N] ")
        except EOFError as error:
            raise QuicklyError("confirmation required; use --yes for noninteractive releases") from error
        if answer.strip().lower() not in ("y", "yes"):
            print("Release cancelled.")
            return complete(args, message="Release cancelled.")

    try:
        with tempfile.TemporaryDirectory() as directory:
            snapshot = export_commit(root, commit, Path(directory))
            artifacts = (
                build_deb(snapshot, project, config.maintainer),
                build_source_archive(snapshot, project, config.maintainer),
            )
            if clean_commit(root) != commit:
                raise QuicklyError("HEAD changed during release. Review the new commit and retry.")
            validate_tag(root, tag)
            dist.mkdir(exist_ok=True)
            published = []
            try:
                for artifact, name in zip(artifacts, names):
                    target = dist / name
                    with target.open("xb") as destination:
                        published.append(target)
                        with artifact.open("rb") as source:
                            shutil.copyfileobj(source, destination)
            except OSError:
                for target in published:
                    target.unlink(missing_ok=True)
                raise
    except OSError as error:
        raise QuicklyError(f"cannot prepare release artifacts: {error}") from error

    result = git(root, "tag", "-a", "-m", f"Release {config.version}", "--", tag, commit, check=False)
    if result.returncode:
        raise QuicklyError(f"artifacts are in {dist}, but Git tag creation failed: {result.stderr.strip()}")
    print(f"Created release artifacts in {dist} and tagged {tag}.")
    return complete(args, created=[str(dist / name) for name in names],
                    data={"commit": commit, "tag": tag, "version": config.version, "notes": notes})

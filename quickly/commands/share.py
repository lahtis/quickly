# SPDX-License-Identifier: GPL-3.0-or-later
"""Prepare and upload source packages to publishing targets."""

import gzip
import json
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
from dataclasses import dataclass, replace
from email.utils import format_datetime
from datetime import datetime, timezone
from pathlib import Path

from ..errors import QuicklyError
from ..git import git
from ..project import find_project_root, load_project, package_dir
from ..results import complete, json_enabled
from . import package, release


# Written next to the artifacts; see _previous_state().
STATE_FILE = "quickly-upload.json"


@dataclass(frozen=True)
class PpaConfig:
    target: str
    distribution: str
    version: str
    upstream: str
    signing_key: str | None
    package: package.PackageConfig

    @property
    def url(self):
        return f"https://launchpad.net/~{self.target.split('/')[0]}/+archive/ubuntu/{self.target.split('/')[1]}"


def register(subparsers):
    parser = subparsers.add_parser("share", help="publish a source package to a configured target")
    parser.add_argument("target", nargs="?", help="publishing target, currently ppa")
    parser.add_argument("--ppa", nargs="?", const="", help="select PPA or override it with OWNER/NAME")
    parser.add_argument("--distribution", help="override Ubuntu series codename(s), comma- or space-separated")
    parser.add_argument("--package-version", help="override the full Debian package version")
    parser.add_argument("--signing-key", help="override the package-signing key identifier")
    parser.add_argument("--maintainer", help="maintainer as 'Name <email>' (default: project or Git)")
    parser.add_argument("--dry-run", action="store_true", help="preview without building or uploading")
    parser.add_argument("--yes", action="store_true", help="confirm upload without prompting")
    parser.set_defaults(func=run)


def _series_list(value, field="Ubuntu distribution"):
    if isinstance(value, list):
        raw = value
    elif isinstance(value, str):
        raw = re.split(r"[,\s]+", value.strip())
    else:
        raise QuicklyError(f"{field} must be a series codename or list of codenames")
    series = []
    for item in raw:
        if not item:
            continue
        item = package.single_line(item, field)
        if not re.fullmatch(r"[a-z][a-z0-9]*", item):
            raise QuicklyError("Ubuntu distribution must be a series codename")
        if item not in series:
            series.append(item)
    if not series:
        raise QuicklyError(f"{field} must name at least one Ubuntu series")
    return series


def ppa_configs(root, project, args):
    metadata = package.read_config(root)
    options = metadata
    for key in ("tool", "quickly", "share", "ppa"):
        if not isinstance(options, dict):
            raise QuicklyError("tool.quickly.share.ppa must be a table")
        options = options.get(key, {})
    if not isinstance(options, dict):
        raise QuicklyError("tool.quickly.share.ppa must be a table")
    base = package.package_config(root, project, args.maintainer)
    target = package.single_line(args.ppa or options.get("name"), "PPA name (OWNER/NAME)")
    if not re.fullmatch(r"[a-z0-9][a-z0-9+.-]*/[a-z0-9][a-z0-9+.-]*", target):
        raise QuicklyError("PPA name must be OWNER/NAME")
    series_value = args.distribution or options.get("distribution")
    series = _series_list(series_value, "Ubuntu distribution")
    explicit_version = args.package_version or options.get("version")
    if explicit_version is not None and len(series) > 1:
        raise QuicklyError("multiple Ubuntu series require automatic versioning; omit --package-version and config version")
    key = args.signing_key or options.get("signing-key")
    if key is not None:
        key = package.single_line(key, "signing-key")
    configs = []
    for item in series:
        if explicit_version is not None:
            version = package.single_line(explicit_version, "PPA version")
        elif len(series) == 1:
            version = f"{base.version}-0ppa1"
        else:
            version = f"{base.version}-0ppa1~{item}1"
        match = re.fullmatch(r"(?:[0-9]+:)?([0-9][A-Za-z0-9.+~]*)-([A-Za-z0-9.+~]+)", version)
        if not match or match.group(1) != base.version:
            raise QuicklyError("PPA version must contain the project version and a Debian revision")
        configs.append(PpaConfig(target, item, version, match.group(1), key, base))
    return configs


def ppa_config(root, project, args):
    configs = ppa_configs(root, project, args)
    if len(configs) != 1:
        raise QuicklyError("multiple Ubuntu series configured; use share_ppa() for multi-series runs")
    return configs[0]


def write_debian_files(source, config):
    """Write a minimal debhelper package for the generated Python application."""
    base = config.package
    # The GUI entry point identifies the installed Python package.
    module, function = base.entry_point.split(":")
    pkg = module.split(".")[0]
    directory = source / "debian"
    if directory.exists():
        raise QuicklyError("the committed project already contains debian/; cannot replace it")
    (directory / "source").mkdir(parents=True)
    (directory / "source/format").write_text("3.0 (quilt)\n", encoding="utf-8")
    depends = [*base.depends, "${misc:Depends}"]
    control = [
        f"Source: {base.name}", f"Section: {base.section}", f"Priority: {base.priority}",
        f"Maintainer: {base.maintainer}", "Build-Depends: debhelper-compat (= 13)",
        "Standards-Version: 4.7.0", "Rules-Requires-Root: no", "",
        f"Package: {base.name}", f"Architecture: {base.architecture}",
        f"Depends: {', '.join(depends)}", f"Description: {base.description}",
        *(" " + (line if line else ".") for line in base.long_description.splitlines()),
    ]
    (directory / "control").write_text("\n".join(control) + "\n", encoding="utf-8")
    date = format_datetime(datetime.now(timezone.utc))
    notes = "".join(f"  * {note}\n" for note in package.release_notes(base))
    (directory / "changelog").write_text(
        f"{base.name} ({config.version}) {config.distribution}; urgency=medium\n\n"
        f"{notes}\n -- {base.maintainer}  {date}\n", encoding="utf-8"
    )
    (directory / "copyright").write_text(package.copyright_text(base), encoding="utf-8")
    project = load_project(source)
    pkg_source = package_dir(source, project)
    if not pkg_source.is_dir():
        raise QuicklyError(f"Python package directory '{pkg}' not found")
    pkg_relative = pkg_source.relative_to(source).as_posix()
    # Use make-safe package and module names validated by package_config.
    launcher = directory / "launcher"
    launcher.write_text(
        f"#!/usr/bin/python3\nimport sys\nfrom {module} import {function}\nsys.exit({function}())\n",
        encoding="utf-8",
    )
    rules = [
        "#!/usr/bin/make -f", "", "%:", "\tdh $@", "",
        "override_dh_auto_configure:", "", "override_dh_auto_build:", "",
        "override_dh_auto_test:", "", "override_dh_auto_clean:", "",
        "override_dh_auto_install:",
        f"\tinstall -d debian/{base.name}/usr/lib/python3/dist-packages",
        f"\tcp -a {pkg_relative} debian/{base.name}/usr/lib/python3/dist-packages/",
        f"\tinstall -D -m 755 debian/launcher debian/{base.name}/usr/bin/{base.name}",
    ]
    if base.desktop:
        desktop = base.desktop.relative_to(source).as_posix()
        rules.append(
            f"\tinstall -D -m 644 {shlex.quote(desktop).replace('$', '$$')} "
            f"debian/{base.name}/usr/share/applications/{base.name}.desktop"
        )
    if base.license_file:
        license_path = base.license_file.relative_to(source).as_posix()
        rules.append(
            f"\tinstall -D -m 644 {shlex.quote(license_path).replace('$', '$$')} "
            f"debian/{base.name}/usr/share/doc/{base.name}/LICENSE"
        )
    locale_root = source / "po" / "locale"
    if locale_root.is_dir():
        for mo in sorted(locale_root.rglob("*.mo")):
            rel = mo.relative_to(locale_root).as_posix()
            rules.append(
                f"\tinstall -D -m 644 {shlex.quote('po/locale/' + rel).replace('$', '$$')} "
                f"debian/{base.name}/usr/share/locale/{rel}"
            )
    rule_file = directory / "rules"
    rule_file.write_text("\n".join(rules) + "\n", encoding="utf-8")
    rule_file.chmod(0o755)


def build_source_package(root, project, config, temporary, commit):
    """Build an unsigned Debian source package from the committed snapshot."""
    snapshot = release.export_commit(root, commit, temporary)
    if (snapshot / "debian").exists():
        raise QuicklyError("the committed project already contains debian/; cannot replace it")
    archive = package.build_source_archive(snapshot, project, config.package.maintainer)
    orig = temporary / f"{config.package.name}_{config.upstream}.orig.tar.gz"
    # The commit date keeps the archive identical for every series built from this commit.
    write_orig_archive(archive, orig, int(git(root, "show", "-s", "--format=%ct", commit).stdout))
    # The archive was generated from our exported snapshot and contains regular files only.
    source = temporary / f"{config.package.name}-{config.upstream}"
    with tarfile.open(orig) as stream:
        for member in stream:
            target = temporary / member.name
            if not target.resolve().is_relative_to(source.resolve()):
                raise QuicklyError(f"invalid source archive path: {member.name}")
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
            elif member.isfile():
                target.parent.mkdir(parents=True, exist_ok=True)
                with stream.extractfile(member) as original, target.open("wb") as destination:
                    shutil.copyfileobj(original, destination)
                target.chmod(member.mode & 0o777)
            else:
                raise QuicklyError(f"unsupported source archive entry: {member.name}")
    local_config = replace(config, package=package.package_config(source, project, config.package.maintainer))
    write_debian_files(source, local_config)
    run_tool(["dpkg-buildpackage", "-S", "-us", "-uc", "-sa"], source)
    changes = list(temporary.glob("*_source.changes"))
    if len(changes) != 1:
        raise QuicklyError("source build did not produce exactly one _source.changes file")
    artifacts = sorted(temporary.glob(f"{config.package.name}_*"))
    return artifacts, changes[0]


def write_orig_archive(archive, destination, timestamp):
    """Normalize archive metadata and dates so repeated uploads retain the same orig checksum."""
    with tarfile.open(archive, "r:gz") as source, destination.open("wb") as output:
        with gzip.GzipFile(filename="", mode="wb", fileobj=output, mtime=timestamp) as compressed:
            with tarfile.open(fileobj=compressed, mode="w") as target:
                for member in source:
                    member.mtime = timestamp
                    member.uid = member.gid = 0
                    member.uname = member.gname = ""
                    member.pax_headers = {}
                    if member.isfile():
                        with source.extractfile(member) as content:
                            target.addfile(member, content)
                    else:
                        target.addfile(member)


def run_tool(command, cwd):
    try:
        result = subprocess.run(command, cwd=cwd, capture_output=True, text=True, check=False)
    except OSError as error:
        raise QuicklyError(f"cannot run {command[0]}: {error}") from error
    if result.returncode:
        detail = (result.stderr or result.stdout).strip()
        raise QuicklyError(f"{command[0]} failed: {detail}")


def _series_output(root, config):
    return root / "dist/ppa" / f"{config.package.name}_{config.version.replace(':', '%3a')}_{config.distribution}"


def _write_state(output, config, commit, state):
    """Record the upload result for a later run. Returns the files written."""
    path = output / STATE_FILE
    record = {"target": config.target, "version": config.version, "commit": commit, "upload_state": state}
    try:
        path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    except OSError as error:  # The upload result itself must still be reported.
        print(f"quickly: warning: cannot write {path}: {error}", file=sys.stderr)
        return []
    return [str(path)]


def _previous_state(output, config, commit):
    """Return "uploaded" or "failed" for an earlier run, or None when there was none."""
    if not output.exists():
        return None
    try:
        record = json.loads((output / STATE_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        record = None
    if not isinstance(record, dict) or record.get("target") != config.target:
        raise QuicklyError(f"output directory already exists: {output}")
    state = record.get("upload_state")
    if state == "uploaded" and record.get("commit") != commit:
        raise QuicklyError(
            f"{config.version} was already uploaded from another commit. "
            "Increment the version before uploading new changes."
        )
    if state not in ("uploaded", "failed"):
        raise QuicklyError(f"output directory already exists: {output}")
    return state


def _set_aside(output):
    """Rename the output of a failed upload, keeping its files for inspection."""
    number = 1
    while (target := output.with_name(f"{output.name}.failed-{number}")).exists():
        number += 1
    output.rename(target)
    print(f"Moved the failed attempt to {target}")


def share_ppa(args):
    if json_enabled(args) and not (args.dry_run or args.yes):
        raise QuicklyError("share with --json requires --dry-run or --yes")
    root = find_project_root()
    project = load_project(root)
    commit = release.clean_commit(root)
    configs = ppa_configs(root, project, args)
    first = configs[0]
    series_data = []
    for config in configs:
        output = _series_output(root, config)
        series_data.append({
            "distribution": config.distribution,
            "version": config.version,
            "output_directory": str(output),
            "upload_state": "preview",
        })
    data = {"target": first.target, "distribution": ",".join(c.distribution for c in configs),
            "version": ",".join(c.version for c in configs), "commit": commit, "ppa_url": first.url,
            "output_directory": str(series_data[0]["output_directory"]) if len(configs) == 1 else str(root / "dist/ppa"),
            "upload_state": "preview", "series": series_data}
    print(f"PPA: {first.target}")
    for config in configs:
        output = _series_output(root, config)
        print(f"Series: {config.distribution}")
        print(f"Version: {config.version}")
        print(f"Output: {output}")
    print(f"Commit: {commit}")
    if args.dry_run:
        return complete(args, data=data)
    pending = []
    for config, item in zip(configs, series_data):
        output = _series_output(root, config)
        previous = _previous_state(output, config, commit)
        if previous == "uploaded":
            item["upload_state"] = "uploaded"
            print(f"Already uploaded, skipping: {config.distribution}")
        else:
            pending.append((config, item, output, previous))
    if not pending:
        raise QuicklyError("this version is already uploaded. Increment the version to upload again.")
    for tool in ("dpkg-buildpackage", "dpkg-source", "dh", "make", "debsign", "dput"):
        if not shutil.which(tool):
            if tool == "dput":
                raise QuicklyError("dput was not found. Install it with: sudo apt install dput")
            raise QuicklyError(f"{tool} is required for PPA publishing")
    if not args.yes:
        try:
            prompt = "Build and upload this source package to the PPA? [y/N] "
            if len(pending) > 1:
                prompt = f"Build and upload {len(pending)} source packages to the PPA? [y/N] "
            answer = input(prompt)
        except EOFError as error:
            raise QuicklyError("confirmation required; use --yes for noninteractive uploads") from error
        if answer.strip().lower() not in ("y", "yes"):
            print("Upload cancelled.")
            data["upload_state"] = "cancelled"
            for _, item, _, _ in pending:
                item["upload_state"] = "cancelled"
            return complete(args, message="Upload cancelled.", data=data)

    created = []
    for config, item, output, previous in pending:
        built = False
        try:
            with tempfile.TemporaryDirectory() as directory:
                artifacts, changes = build_source_package(root, project, config, Path(directory), commit)
                if release.clean_commit(root) != commit:
                    raise QuicklyError("HEAD changed during the build. Review the new commit and retry.")
                if previous == "failed":
                    _set_aside(output)
                output.mkdir(parents=True, exist_ok=False)
                built = True
                for artifact in artifacts:
                    destination = output / artifact.name
                    shutil.copyfile(artifact, destination)
                    created.append(str(destination))
            changes = output / changes.name
            command = ["debsign"]
            if config.signing_key:
                command.append(f"-k{config.signing_key}")
            run_tool([*command, str(changes)], output)
            run_tool(["dput", f"ppa:{config.target}", str(changes)], output)
            item["upload_state"] = "uploaded"
            created += _write_state(output, config, commit, "uploaded")
        except (QuicklyError, OSError) as error:
            if built:
                created += _write_state(output, config, commit, "failed")
            item["upload_state"] = "failed"
            data["upload_state"] = "failed"
            message = f"{error}. Inspect any artifacts in {output} before retrying."
            if not json_enabled(args):
                print(f"quickly: error: {message}", file=sys.stderr)
            return complete(args, exit_code=1, message=message, created=created, data=data)
    data["upload_state"] = "uploaded"
    print(f"Uploaded source package(s) to {first.url}. Launchpad builds them asynchronously.")
    return complete(args, created=created, data=data)


TARGETS = {"ppa": share_ppa}


def run(args):
    target = args.target or ("ppa" if args.ppa is not None else None)
    if args.ppa is not None and target != "ppa":
        raise QuicklyError("--ppa conflicts with the selected target")
    if target not in TARGETS:
        raise QuicklyError(f"select a publishing target: {', '.join(TARGETS)}")
    return TARGETS[target](args)

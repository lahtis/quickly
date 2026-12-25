#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail

usage() {
    cat <<'EOF'
Usage: scripts/publish-ppa.sh --ppa PPA --series SERIES[,SERIES...] [options]

Build signed Debian source packages for Ubuntu PPA upload, one per series.

Options:
  --ppa PPA             Launchpad PPA target, for example ppa:owner/name.
  --series SERIES       Comma- or space-separated Ubuntu series (for example noble,jammy).
  --version-suffix SFX  Debian version suffix before series suffix (default: ppa1).
  --key KEYID           GPG key ID to pass to dpkg-buildpackage (-kKEYID).
  --include-orig        Include original source tarball for all series (-sa).
  --no-orig             Do not include original source tarball (-sd), use when orig is already in PPA.
  --orig-file PATH      Use this existing orig tarball instead of generating one.
  --git-ref REF         Git ref to archive (default: HEAD).
  --upload              Upload each built _source.changes with dput.
  --dry-run             Show actions without building or uploading.
  -h, --help            Show this help.

The script builds from a committed Git ref (default: HEAD), like scripts/build-debian.sh.
It does not modify the working tree or the current debian/changelog.
EOF
}

ppa=""
series_raw=""
version_suffix="ppa1"
key_id=""
orig_mode="auto"
orig_file=""
git_ref="HEAD"
upload=0
dry_run=0

while [[ $# -gt 0 ]]; do
    case "$1" in
        --ppa)
            ppa="${2:-}"
            shift 2
            ;;
        --series)
            series_raw="${2:-}"
            shift 2
            ;;
        --version-suffix)
            version_suffix="${2:-}"
            shift 2
            ;;
        --key)
            key_id="${2:-}"
            shift 2
            ;;
        --include-orig)
            orig_mode="sa"
            shift
            ;;
        --no-orig)
            orig_mode="sd"
            shift
            ;;
        --orig-file)
            orig_file="${2:-}"
            shift 2
            ;;
        --git-ref)
            git_ref="${2:-}"
            shift 2
            ;;
        --upload)
            upload=1
            shift
            ;;
        --dry-run)
            dry_run=1
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo "Unknown argument: $1" >&2
            usage >&2
            exit 2
            ;;
    esac
done

if [[ -z "$ppa" || -z "$series_raw" ]]; then
    echo "--ppa and --series are required." >&2
    usage >&2
    exit 2
fi

if [[ "$upload" -eq 1 ]] && [[ "$dry_run" -eq 1 ]]; then
    echo "--dry-run cannot be combined with --upload." >&2
    exit 2
fi

cd "$(git rev-parse --show-toplevel)"

if [[ -n "$(git status --porcelain)" ]]; then
    echo "Commit or stash changes before building a PPA source package." >&2
    exit 1
fi

version="$(python3 -c 'from quickly._versio import __version__; print(__version__)')"
debian_version="$(dpkg-parsechangelog -SVersion)"
if [[ "${debian_version%-*}" != "$version" ]]; then
    echo "Debian changelog upstream version must match quickly/_versio.py." >&2
    exit 1
fi

IFS=', ' read -r -a series_list <<< "$series_raw"
if [[ ${#series_list[@]} -eq 0 ]]; then
    echo "No series specified." >&2
    exit 2
fi

for cmd in git python3 dpkg-parsechangelog dpkg-buildpackage dch tar; do
    if ! command -v "$cmd" >/dev/null 2>&1; then
        echo "Required command not found: $cmd" >&2
        exit 1
    fi
done
if [[ "$upload" -eq 1 ]] && ! command -v dput >/dev/null 2>&1; then
    echo "dput was not found. Install it with: sudo apt install dput" >&2
    exit 1
fi

orig_work="$(mktemp -d)"
cleanup_orig() { rm -rf "$orig_work"; }
trap cleanup_orig EXIT
if [[ -n "$orig_file" ]]; then
    if [[ ! -f "$orig_file" ]]; then
        echo "Orig file not found: $orig_file" >&2
        exit 1
    fi
    cp "$orig_file" "$orig_work/quickly_${version}.orig.tar.gz"
else
    orig_source_dir="quickly-$version"
    mkdir -p "$orig_work/$orig_source_dir"
    git archive "$git_ref" | tar -x -C "$orig_work/$orig_source_dir" 
    tar -C "$orig_work" --exclude="$orig_source_dir/debian" -czf \
        "$orig_work/quickly_${version}.orig.tar.gz" "$orig_source_dir"
    rm -rf "$orig_work/$orig_source_dir"
fi

declare -a built_changes=()
first_series=1
for series in "${series_list[@]}"; do
    [[ -n "$series" ]] || continue
    ppa_version="${debian_version}${version_suffix}~${series}1"
    output="dist/ppa/$ppa_version"
    if [[ -e "$output" ]]; then
        echo "Output already exists: $output" >&2
        exit 1
    fi

    echo "Series: $series"
    echo "  Version: $ppa_version"
    echo "  Output:  $output/"

    if [[ "$dry_run" -eq 1 ]]; then
        first_series=0
        continue
    fi

    work="$(mktemp -d)"
    cleanup() { rm -rf "$work" "$orig_work"; }
    trap cleanup EXIT
    directory="quickly-$version"
    mkdir -p "$work/$directory"
    git archive "$git_ref" | tar -x -C "$work/$directory" 
    cp "$orig_work/quickly_${version}.orig.tar.gz" "$work/"

    (
        cd "$work/$directory"
        dch --distribution "$series" --newversion "$ppa_version" --force-distribution \
            "Build for Ubuntu ${series} PPA."
        dpkg_buildpackage_args=(-S)
        case "$orig_mode" in
            sa) dpkg_buildpackage_args+=(-sa) ;;
            sd) dpkg_buildpackage_args+=(-sd) ;;
            auto)
                if [[ "$first_series" -eq 1 ]]; then
                    dpkg_buildpackage_args+=(-sa)
                else
                    dpkg_buildpackage_args+=(-sd)
                fi
                ;;
            *)
                echo "Invalid orig mode: $orig_mode" >&2
                exit 2
                ;;
        esac
        if [[ -n "$key_id" ]]; then
            dpkg_buildpackage_args+=("-k${key_id}")
        fi
        dpkg-buildpackage "${dpkg_buildpackage_args[@]}"
    )

    mkdir -p "$output"
    find "$work" -maxdepth 1 -type f -exec cp -t "$output" {} +
    built_changes+=("$output/quickly_${ppa_version}_source.changes")
    rm -rf "$work"
    trap cleanup_orig EXIT
    echo "  Built: $output/quickly_${ppa_version}_source.changes"
    first_series=0
done

if [[ "$upload" -eq 1 ]]; then
    for changes_file in "${built_changes[@]}"; do
        echo "Uploading: $changes_file"
        dput "$ppa" "$changes_file"
    done
fi

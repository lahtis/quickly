# SPDX-License-Identifier: GPL-3.0-or-later
"""Build support for setuptools older than 61, such as in Ubuntu 22.04.

Those versions do not read project metadata from pyproject.toml, so it is passed to
them here. Newer versions read pyproject.toml themselves.
"""
from pathlib import Path

import setuptools


def metadata_from_pyproject() -> dict:
    """Return pyproject.toml metadata as setup() arguments."""
    try:
        import tomllib
    except ModuleNotFoundError:
        import tomli as tomllib

    root = Path(__file__).resolve().parent
    data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    project, options = data["project"], data["tool"]["setuptools"]
    version: dict = {}
    module, _, attribute = options["dynamic"]["version"]["attr"].rpartition(".")
    source = root.joinpath(*module.split(".")).with_suffix(".py")
    exec(source.read_text(encoding="utf-8"), version)
    # Old versions do not support recursive "**" patterns, so list the files instead.
    package_data = {
        package: sorted({
            path.relative_to(root / package).as_posix()
            for pattern in patterns
            for path in (root / package).glob(pattern)
            if path.is_file()
        })
        for package, patterns in options["package-data"].items()
    }
    return {
        "name": project["name"],
        "version": version[attribute],
        "description": project["description"],
        "long_description": (root / project["readme"]).read_text(encoding="utf-8"),
        "long_description_content_type": "text/markdown",
        "python_requires": project["requires-python"],
        "install_requires": project["dependencies"],
        "entry_points": {
            "console_scripts": [f"{name}={target}" for name, target in project["scripts"].items()]
        },
        "packages": options["packages"],
        "package_data": package_data,
        "data_files": list(options["data-files"].items()),
    }


if int(setuptools.__version__.split(".")[0]) < 61:
    setuptools.setup(**metadata_from_pyproject())
else:
    setuptools.setup()

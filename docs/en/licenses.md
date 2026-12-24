# Project licenses

New projects use `GPL-3.0-or-later` by default. Choose another available
license when creating a project:

```sh
quickly new ubuntu-application my-app --license MIT
```

Quickly writes the license text to `LICENSE`, records the SPDX identifier in
`quickly.json`, and includes a short license description in the generated
README. Use `quickly new --help` to see license IDs available on the current
system.

To change an existing generated project's license, run this inside the project:

```sh
quickly license MIT
```

License texts are read from `/usr/share/common-licenses` on Debian-based
systems. MIT, ISC, and BSD-2-Clause texts are included in Quickly. A license is
available only when its text is present. Review the generated copyright holder
and year placeholders before distributing a project.

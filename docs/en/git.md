# Git and project creation

`quickly new` initializes a Git repository in the generated project by default.
Git must be installed. Quickly verifies that the project directory is the
repository root after initialization. The repository has no commits yet.

```sh
quickly new ubuntu-application my-app
cd my-app
git status
```

## Skip initialization

Use `--no-git` when you want to manage version control yourself.

```sh
quickly new ubuntu-application my-app --no-git
```

This skips `git init` in the project directory. A project created inside an
existing repository may still be tracked by that parent repository. The
[guided tutorial](tutorial.md) also skips Git initialization.

To initialize a repository later, enter the project directory and run
`git init` before configuring a repository-local identity or making a commit.

## First commit

Set your Git identity if it is not already configured. Replace the example
values with your own name and email. To configure the identity for all
repositories, use the following commands.

```sh
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```

Omit `--global` to configure the identity only for the current repository.
Then stage and commit the project.

```sh
git add -A
git commit -m "Initial application"
```

Run these commands from the project directory. `git add -A` stages additions,
modifications, and deletions. Review `git status` before committing.
The [local release workflow](releases.md) requires the project to be the
repository root with a clean working tree and an existing commit.

## Save changes with Quickly

```sh
quickly save "Describe the changes"
```

Run this from the project directory or a subdirectory. Quickly runs
`git add -A` at the project root and then `git commit -m` with your message.
This includes additions, modifications, deletions, and previously staged
changes. Git's ignore rules still apply. Review `git status` before saving.
The command reports when there is nothing to commit. Use `--json` to obtain
the commit ID in `data.commit` and the `data.saved` flag.

If staging fails, Quickly reports Git's error and stops. If committing fails,
staged changes may remain. Inspect `git status`, resolve the error, and retry.
For a missing identity, use the configuration commands above. Quickly does not
initialize a repository or push changes when saving.

## Initialization errors

If Git is missing, install it or create the project with `--no-git`.
If initialization or verification fails after the files are generated,
Quickly leaves the project directory on disk and reports the error. Inspect
the directory, resolve the reported problem, and run `git init` there if
you want to initialize it manually.

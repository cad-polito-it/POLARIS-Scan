# Contributing

Thank you for your interest in contributing to this project. These rules apply to everyone, maintainers included.

## Maintainers

- <Filippo Carlone> (@<FilippoCarlone11>)
- <Gabriele Belli> (@<sGabellee>)
- <Riccardo Cantoro> (@<magseet>)


## Workflow

- Every change starts from an issue and reaches `main` through a pull request. No direct pushes and no force pushes to `main`.
- A maintainer other than the author reviews and approves it before the merge.
- One topic per pull request. The description says what was tested and how; if something could not be tested, it says so.
- Code comments, program messages, commit messages, issues and pull requests are in English.

## Sign-off

We use the [Developer Certificate of Origin 1.1](https://developercertificate.org/) (DCO). Every commit carries a `Signed-off-by` line, which `git commit -s` adds. With it you certify that you have the right to submit the work under the licence of this repository. If your employer or institution has rights over your work, get its permission first.

The name and e-mail address in your commits become public and stay in the history. Check them before your first commit, and use the same ones every time:

```bash
git config user.name
git config user.email

```

When a pull request is squashed, keep the `Signed-off-by` and `Assisted-by` lines in the final message.

## AI-assisted contributions

They are welcome, under the same rules as any other contribution:

* You have read, understood and tested the change, and you answer for it as if you had written it by hand.
* Only people sign off. An AI tool never appears in `Signed-off-by` or `Co-authored-by`.
* If an AI tool generated code or text that ends up in the commit, declare it with a line in the commit message: `Assisted-by: <tool> (<model>)`. Completing a line and fixing spelling do not count.
* If the output reproduces existing code, that code is third-party material: see the next section.
* Do not give non-public material to AI services that may reuse it.

## Third-party material

* Code copied, translated or closely adapted from another project is third-party material, even when it is rewritten in another language. Reimplementing an idea or a file format is not, but name the project you started from.
* Add third-party material only if its licence allows redistribution and is compatible with ours. Record where it comes from, which version and under which licence, and keep its copyright notices.
* Declare every new dependency, with its licence.
* Do not commit technology libraries or models derived from them, whatever their licence. Document where to download each one, which version, and under which licence.

## What stays out of the repository

This also applies to issues, pull requests and commit messages.

* Material under a non-disclosure agreement; proprietary files, manuals and data sheets.
* Files produced by commercial EDA tools, such as netlists, compiled libraries, logs and reports, unless the maintainers have confirmed that the licence of the tool allows publishing them.
* Results of comparisons with commercial tools, under the same condition.
* Files that can be regenerated: synthesised and scan netlists, logs, waveforms.
* Passwords, keys and tokens; server names, user names and internal paths.

What is pushed here is public and stays in the history: deleting it in a later commit does not remove it. If something slips through, tell the maintainers privately and at once. Do not open a public issue about it.

## Source files

New source files start with the copyright line used in `LICENSE` and an SPDX identifier, instead of the full licence text:

```python
# SPDX-FileCopyrightText: 2026 CAD & Reliability Group, DAUIN, Polytechnic of Turin
# SPDX-License-Identifier: MIT
```


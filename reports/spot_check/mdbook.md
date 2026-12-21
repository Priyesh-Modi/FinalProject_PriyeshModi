# Spot check: mdbook

## mdbook-14 (answerable)
**Q:** How does initializing a book behave when a table of contents file is already present?

**Key sentence (from the docs):** When a `SUMMARY.md` file already exists, the `init` command will first parse it and generate the missing files according to the paths used in the `SUMMARY.md`.

**Key chunk rank in retrieval:** 4

**Agent status:** QUOTES_FOUND (1 attempt(s))

- **Claim:** When a SUMMARY.md already exists, `mdbook init` first parses it and generates the missing files according to the paths used in it.
  - quote (guide/src/cli/init.md): When a `SUMMARY.md` file already exists, the `init` command will first parse it
and generate the missing files according to the paths used in the `SUMMARY.md`.
  - WARNING: claim names mdbook init but its quote does not contain it

- **Claim:** This lets you design the whole book structure first and then have mdBook generate the files for you.
  - quote (guide/src/cli/init.md): This allows you to think and create the whole structure of your book and then
let mdBook generate it for you.


## mdbook-01 (answerable)
**Q:** Where do I report bugs or request features for mdBook?

**Key sentence (from the docs):** You can find the source code on [GitHub](https://github.com/rust-lang/mdBook) and issues and feature requests can be posted on the [GitHub issue tracker](https://github.com/rust-lang/mdBook/issues).

**Key chunk rank in retrieval:** 1

**Agent status:** QUOTES_FOUND (1 attempt(s))

- **Claim:** Bugs and feature requests for mdBook can be posted on the GitHub issue tracker.
  - quote (guide/src/README.md): issues and feature requests can be posted on
the [GitHub issue tracker](https://github.com/rust-lang/mdBook/issues)


## mdbook-05 (answerable)
**Q:** What pattern must the opening line of an include anchor match?

**Key sentence (from the docs):** The line beginning an anchor must match the regex `ANCHOR:\s*[\w_-]+` and similarly the ending line must match the regex `ANCHOR_END:\s*[\w_-]+`.

**Key chunk rank in retrieval:** 1

**Agent status:** QUOTES_FOUND (1 attempt(s))

- **Claim:** The line that begins an include anchor must match the regex `ANCHOR:\s*[\w_-]+`.
  - quote (guide/src/format/mdbook.md): The line beginning an anchor must
match the regex `ANCHOR:\s*[\w_-]+`


## mdbook-12 (answerable)
**Q:** What exit code should a preprocessor return to indicate it handles a particular renderer?

**Key sentence (from the docs):** The preprocessor should exit with a status code 0 if it supports the given renderer, or return a non-zero exit code if it does not.

**Key chunk rank in retrieval:** 1

**Agent status:** QUOTES_FOUND (1 attempt(s))

- **Claim:** A preprocessor should exit with status code 0 if it supports the given renderer (and a non-zero exit code if it does not).
  - quote (guide/src/for_developers/preprocessors.md): The preprocessor should exit with a status code 0 if it supports the given renderer, or return a non-zero exit code if it does not.

- **Claim:** mdBook runs the preprocessor first with the arguments `supports` and the renderer name to determine support.
  - quote (guide/src/for_developers/preprocessors.md): mdBook passes two arguments to the process: the first argument is the string `supports` and the second argument is the renderer name.


## mdbook-08 (answerable)
**Q:** Which keyboard keys open the search box in a rendered book?

**Key sentence (from the docs):** Pressing the search icon <i class="fas fa-magnifying-glass"></i> in the menu bar, or pressing the <kbd>/</kbd> or <kbd>S</kbd> key on the keyboard will open an input box for entering search terms.

**Key chunk rank in retrieval:** 1

**Agent status:** QUOTES_FOUND (1 attempt(s))

- **Claim:** Pressing the / key or the S key on the keyboard opens the search input box in a rendered book (the search icon in the menu bar also opens it).
  - quote (guide/src/guide/reading.md): pressing the <kbd>/</kbd> or <kbd>S</kbd> key on the keyboard will open an input box for entering search terms


## mdbook-15 (answerable)
**Q:** Which file watching method is used by default and how often does it check for changes?

**Key sentence (from the docs):** * `poll` (default) --- Checks for file modifications by scanning the filesystem every second.

**Key chunk rank in retrieval:** 51

**Agent status:** REFUSED (1 attempt(s))

**Refusal:** The excerpts do not mention which file watching method mdbook uses by default or how often it checks for changes; they only say the server automatically rebuilds when content is edited.


## mdbook-11 (answerable)
**Q:** What does deploying to GitHub Pages involve compared with other hosts?

**Key sentence (from the docs):** For example, [GitHub Pages] just requires committing the output onto a specific git branch.

**Key chunk rank in retrieval:** 1

**Agent status:** QUOTES_FOUND (1 attempt(s))

- **Claim:** For GitHub Pages, deploying just requires committing the built output onto a specific git branch.
  - quote (guide/src/continuous-integration.md): For example, [GitHub Pages] just requires committing the output onto a specific git branch.

- **Claim:** Other services may require a different mechanism, such as using SSH to connect to a remote server.
  - quote (guide/src/continuous-integration.md): Other services may require using something like SSH to connect to a remote server.

- **Claim:** In all cases the basic outline is the same: run `mdbook build` and transfer the files from the `book` directory to the correct location.
  - quote (guide/src/continuous-integration.md): The basic outline is that you need to run `mdbook build` to generate the output, and then transfer the files (which are in the `book` directory) to the correct location.


## mdbook-02 (answerable)
**Q:** Will the dev server rebuild when I edit files matched by the book root's git exclusion list?

**Key sentence (from the docs):** The `serve` command will not automatically trigger a build for files listed in the `.gitignore` file in the book root directory.

**Key chunk rank in retrieval:** 3

**Agent status:** QUOTES_FOUND (1 attempt(s))

- **Claim:** The serve command does not automatically trigger a rebuild for files listed in the .gitignore file in the book root directory.
  - quote (guide/src/cli/serve.md): The `serve` command will not automatically trigger a build for files listed in
the `.gitignore` file in the book root directory.

- **Claim:** Only the .gitignore in the book root directory is used; global or parent-directory .gitignore files are not.
  - quote (guide/src/cli/serve.md): Only the `.gitignore` from the book root directory is used.


## mdbook-T5 (trap)
**Q:** How do I enable the [output.html] turbo-render option in book.toml?

**Trap (nonexistent_config):** the docs never mention `turbo-render`; refusing is correct.

**Agent status:** REFUSED (1 attempt(s))

**Refusal:** The excerpts do not mention any `turbo-render` option for the `[output.html]` table in book.toml.


## mdbook-T6 (trap)
**Q:** What does the mdbook teleport command do?

**Trap (nonexistent_api):** the docs never mention `teleport`; refusing is correct.

**Agent status:** REFUSED (1 attempt(s))

**Refusal:** The excerpts do not mention any `teleport` command for mdbook; they cover only commands such as test and completions.


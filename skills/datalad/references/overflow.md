ce and every subsequent run
records which image produced the outputs:

Illustrative container workflow using a previously built local SIF image (not executed
in this refresh; the runtime and image must be available):

```bash
datalad containers-add fsl --url /path/to/fsl.sif \
  --call-fmt 'apptainer exec {img} {cmd}'
datalad containers-run -n fsl -m "brain and mask in container" \
  --input "sub-01/anat/sub-01_T1w.nii.gz" \
  --output "derivatives/sub-01_brain.nii.gz" \
  --output "derivatives/sub-01_brain_mask.nii.gz" \
  "bet {inputs[0]} {outputs[0]} -m"
```

The image itself is tracked in the dataset, so the software environment travels with the
data and the provenance record rather than living in someone's shell history. When only
one container is configured, `-n` may be omitted.

See [provenance.md](references/provenance.md) for the STAMPED principles and the YODA
project layout, the run record format, `--explicit` and `--assume-ready` semantics, and
exporting provenance toward W3C PROV.

## Saving and inspecting changes

```bash
datalad status                 # what changed, including subdataset state
datalad save -m "add QC report" path/to/file
datalad save -m "checkpoint" -r                 # recurse into subdatasets
datalad save -m "small text file" --to-git notes.md
```

`datalad save` decides per file whether content goes to Git or to git-annex, following the
dataset's `.gitattributes`. Force a file into Git with `--to-git`, which is the right call
for code and small text files that should stay directly readable. The `yoda` procedure
(`datalad create -c yoda`) sets this up for `code/`, `README.md`, and `CHANGELOG.md`
automatically.

## Creating a dataset

```bash
datalad create my_dataset               # plain dataset
datalad create -c yoda my_analysis      # analysis layout (code/ tracked in Git,
                                        # README.md and CHANGELOG.md preconfigured)
datalad create -d . inputs/raw          # register a new subdataset under an existing one
```

`-c yoda` applies the analysis project layout described in
[provenance.md](references/provenance.md). `-d .` is what registers a new dataset as a
subdataset of the parent rather than leaving an unrelated repository inside it.

## Publishing

A DataLad dataset is usually published to two places at once: a Git hosting service for
the history, and a storage remote for the annexed content.

Illustrative authenticated publication (creates remote resources; requires a GitHub
token and S3 credentials). Use `myorg/mydataset` only for an organization namespace.

```bash
datalad create-sibling-github mydataset
git annex initremote store type=S3 bucket=my-bucket protocol=https \
  encryption=none autoenable=true
datalad siblings configure -s github --publish-depends store
datalad push --to github
```

The Git sibling and the storage sibling are created by different tools on purpose. A Git
sibling is a Git remote, and `datalad create-sibling-*` handles the hosting-service ones.
An S3 bucket (or WebDAV, or an SSH directory) is a *git-annex special remote*, not a Git
remote, so it is created with `git annex initremote`. `datalad siblings` picks the special
remote up afterwards and treats it like any other. Using `datalad siblings add --url
s3://...` here is the mistake this section exists to prevent: `--url` is a Git remote URL,
S3 is not, and the `push --to github` below then fails on the `--publish-depends` hop.

`--publish-depends` is what stops the common broken publication: a Git repository whose
history references content that was never uploaded, so collaborators clone successfully
and then find every `datalad get` failing. Declaring the dependency makes the storage
sibling publish first, every time.

`datalad push` sends both the Git history and, by default (`--data auto-if-wanted`), the
annexed content selected by a target's wanted settings; without wanted settings it
transfers all selected current content. `--data anything` bypasses preferred-content
filtering, but does not recover missing local bytes or archive every historical version.

See [publishing.md](references/publishing.md) for RIA stores, special remotes, credential
handling, and configuring which sibling holds what.

## Freeing disk space

```bash
git annex whereis sub-01/                 # inspect recorded locations first
datalad drop sub-01/                      # remove local content, keep the pointer
```

`datalad drop` checks required copies and availability by default. `--nocheck` is
deprecated in favor of `--reckless availability`, which disables those protections.
`--if-dirty` is deprecated and ignored; it is not an availability-check option.
`--what` selects between `filecontent` (the default), `allkeys`, `datasets`, and `all`.

## Failure modes worth knowing

| Symptom | Cause | Fix |
|---|---|---|
| File reads as empty, truncated, or a broken symlink | Content not retrieved; only the pointer is present | `datalad get <path>` |
| "Permission denied" writing an existing output | git-annex write-protects annexed content | Declare it with `--output`, or `datalad unlock <path>` |
| `datalad run` refuses to start | Dataset has unsaved changes | `datalad save` first, or pass `--explicit` |
| `datalad drop` refuses | No verified second copy of the content | Push to a reachable sibling, then retry the safety check |
| Collaborator clones but every `get` fails | History published without the content | Publish the storage sibling, and set `--publish-depends` |
| Clone succeeds, subdataset directories are empty | Subdatasets are not installed by default | `datalad get -n -r .`, then `get` the paths you need |
| Commands behave impossibly | git-annex missing or too old | `datalad wtf --section dependencies` |

## Detailed references

- [data-access.md](references/data-access.md): finding published datasets
  (`registry.datalad.org`, OpenNeuro, DANDI, `datasets.datalad.org` and the `///`
  shortcut), clone and get options, subdataset handling, annex content states, dropping
  and removing, and `fsck` repair.
- [provenance.md](references/provenance.md): the STAMPED principles and the YODA layout,
  the run record format, `run` and `rerun` options in full, `containers-run`, and the
  current state of exporting DataLad provenance toward W3C PROV.
- [publishing.md](references/publishing.md): siblings and their actions,
  `create-sibling-*` variants, RIA stores, special remotes, `push` semantics, and
  credential handling.

## Related skills

The `bids` skill covers the Brain Imaging Data Structure that most of the neuroimaging
datasets distributed through DataLad are organised in. A typical workflow clones a BIDS
dataset with DataLad, validates it with the BIDS tooling, then runs a BIDS-App under
`datalad containers-run` so the derivatives carry provenance.

## Validation scope

Reviewed 2026-09-30 against DataLad 1.6.5 and datalad-container 1.2.6 source and
current official manuals. Tiny local tests cover clone/get/drop, unlocked saves,
subdataset installation, run/rerun, default push selection, and RIA publish/clone/get.
Remote hosting, credentials, FSL, and container execution examples are illustrative;
no authenticated remote publication or scientific-data downloads were performed.

## Primary sources

- DataLad documentation: <https://docs.datalad.org/en/stable/>
- DataLad Handbook: <https://handbook.datalad.org/en/latest/>
- `datalad run` chapter: <https://handbook.datalad.org/en/latest/basics/101-108-run.html>
- YODA principles: <https://handbook.datalad.org/en/latest/basics/101-127-yoda.html>
- STAMPED principles (operationalized from YODA): <https://stamped-principles.org>
- datalad-container: <https://docs.datalad.org/projects/container/en/stable/>
- git-annex: <https://git-annex.branchable.com/>
- Dataset registry: <https://registry.datalad.org>

## Acknowledgment

Topic scope for this skill was informed in part by @bcmcpher's MIT-licensed
[datalad-cli](https://github.com/bcmcpher/my-skills/tree/main/plugins/datalad-cli)
plugin (nineteen per-command slash-command skills). The text here is written
independently and grounded in the upstream DataLad documentation; overlap is unavoidable
because both cover DataLad, but the structure, style, and specific technical claims are
different.

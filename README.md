# comfy-workflow-io-nodes

Custom ComfyUI nodes that let a workflow author declare its **API contract
inside the graph** instead of hand-mapping it in a deploy UI. When a workflow
is exported from ComfyUI (**Export (API)**), the nodes' widget values carry the
contract, and Brand Brain's parser builds the `api_config` from them. This repo
doesn't produce that JSON; its releases publish the node pack and a TypeScript
contract (see [Releasing](#releasing)).

- **Input nodes** are passthrough: they hold a `value` and output it. The API
  runner overrides `value` per call, always on this node's own field, never on a
  third-party node.
- **Editing nodes** pass media through; the app shows a crop, trim or point
  tool on it and sends the node's fields back.
- **Output nodes** mark what's returned to the caller and set its filename.

Docs: [Vision](docs/vision.md) ·
[Comfy JSON ↔ Brand Brain contract](docs/comfy-json-ui-contract.md)
(`value_type`, `api_config` mapping, actions) ·
[Editing nodes](docs/editing-nodes.md) · [Testing suggestions](docs/testing-suggestions.md) ·
[Changelog](CHANGELOG.md) ·
[AGENTS.md](AGENTS.md)

## Nodes

### Inputs (`Workflow IO/Inputs`)

| Node | Output | Notes |
|------|--------|-------|
| Text Input | STRING | single/multi-line |
| Int Input | INT | min/max/step; optional `value_type` |
| Float Input | FLOAT | min/max/step; optional `value_type` |
| Bool Input | BOOLEAN | optional `value_type` |
| Enum Input | STRING | `options` → API enum allowlist; optional `value_type` |
| Multi Enum Input | STRING | several `options`, joined by `separator` (default `,`); optional `value_type` |
| Seed Input | INT | `randomize_if_omitted` |
| Image Input | IMAGE, MASK | LoadImage-style, reads the file the runner writes |
| Video Input | VIDEO | LoadVideo-style, decoding deferred to the consumer; optional trim (`start_frame`, `end_frame`, `max_length`) |

Every input shares `param_name` (the API key), `required`, `description`,
`example`, `advanced`, `group`, `order`. `value_type` says what a value means,
never how to show it; see the [contract doc](docs/comfy-json-ui-contract.md#value_type-vocabulary).
The optional `enabled_by` names the `param_name` of an `enables` Bool: the app
shows the input only while that Bool is on (see [`enabled_by`](docs/comfy-json-ui-contract.md#enabled_by-an-input-shown-only-while-a-bool-is-on)).

### Editing nodes (`Workflow IO/Inputs`)

| Node | App tool |
|------|----------|
| Image/Video Reframe | crop / pad / rotate an image or video |
| Image/Video Reframe Composite | (none: pastes the processed crop back) |
| Video Trim | trim, optionally with a keyframe |
| Video Trim Composite | (none: puts the processed part back) |
| Point Selector | positive / negative points, e.g. for SAM |

No metadata block: the app finds them by class. Fields, outputs and editor
behaviour: [docs/editing-nodes.md](docs/editing-nodes.md).

### Outputs (`Workflow IO/Outputs`)

| Node | Takes | Notes |
|------|-------|-------|
| Image Output | IMAGE | png/jpg/webp |
| Video Output | VIDEO | audio preserved; `codec` (auto/h264/av1/prores, ComfyUI 0.44+) and a wirable `video_format` (MP4, ProRes, WebM, MKV) |
| 3D Output | FILE_3D | GLB, glTF, FBX, OBJ, STL in their own format, under the `3d` UI key |
| SVG Output | SVG | `.svg` as it came (no prompt metadata, unlike core Save SVG), under the `images` UI key |
| Text Output | STRING | a UTF-8 `.txt` returned as a `file` output; `action` + `fills` make it an app button such as **Suggest prompt** ([actions](docs/comfy-json-ui-contract.md#actions-a-step-the-app-runs-before-the-real-run-suggest-prompt)) |

Outputs are `OUTPUT_NODE`s that pass their input through, so they can sit
mid-graph. Wire `filename` for dynamic names.

## Install

Upload the zip from a [release](https://github.com/Silverside-AI/comfy-workflow-io-nodes/releases) (`comfy-workflow-io-nodes-<version>.zip`)
to Comfy; it unpacks to `custom_nodes/comfy-workflow-io-nodes/`, so a newer
zip replaces the old one. For local dev, clone into `ComfyUI/custom_nodes/`
and restart. No pip dependencies beyond ComfyUI's own.

Instead of uploading a zip, you can also bump the nodes from the Comfy UI: on
the **Builds** page, edit the `silverside-comfyui` build and pin this custom
node's version to the latest commit on `main`. That alone creates a draft
build, which you can then use to create the next build.

Deploy to **both the editor and the runner**: a workflow saved in one fails at
cold start in the other if its nodes are missing.

## Development

Same flow as [LoRA-forge](https://github.com/Silverside-AI/LoRA-forge):
**`develop`** is the default branch and takes every PR; **`main`** only moves
when a release merges into it, so `main` is always the latest release. There's
no staging: alphas take its place.

1. Branch from the latest `develop` with the Linear ticket's branch name.
2. Change the nodes, then run the checks:

   ```bash
   python3 tests/test_saved_workflows.py   # saved workflows still validate (CI runs this on every PR)
   python3 tests/update_fixtures.py        # after adding a node, input, dropdown option or VALUE_TYPES meaning
   ```

   Node changes must be additive: fixtures in `tests/fixtures/` only grow, new
   inputs go in `optional`, `VALUE_TYPES` is append-only. Details in
   [push-changes](.cursor/skills/push-changes/SKILL.md). Optional pre-commit
   hook: `pip install pre-commit && pre-commit install`.
3. Add a line to [CHANGELOG.md](CHANGELOG.md) if the change affects what
   workflows can contain or what Brand Brain must handle.
4. Open a PR into `develop` titled `SIL-1234: <ticket title>`. **Saved
   workflows** must pass, and Bugbot reviews it.
5. Optional: if local testing isn't enough, publish an **alpha** from the
   branch before merging (see [Releasing](#releasing)), upload its zip to
   `silverside-comfyui/brand-brain-dev`, and check the change there. When
   local testing already covers the change, skip this step.
6. Once Bugbot approves the PR, merge it into `develop`.
7. Release: run **Create Release Branch** (`patch` unless the change calls for
   `minor` or `major`). The bot opens the `release: <version>` PR into `main`,
   so GitHub holds its **Saved workflows** run: click **Approve and run
   workflows** on the PR. Bugbot reviews it on its own. Once both pass, merge
   it with a merge commit.
8. Roll the release out: upload its zip to the Comfy editor and runner (or pin
   the build to the latest commit on `main`, see [Install](#install)), and,
   if the contract changed, bump `#contract-v<version>` for
   `@silverside-ai/workflow-io-contract` in the `package.json` of
   [LoRA-forge](https://github.com/Silverside-AI/LoRA-forge) and run
   `npm install` (a PR into `develop`).

## Releasing

Releases go from `develop` to `main` through a release branch, as in
LoRA-forge (Actions → Run workflow):

| Action | Run from | Result |
|--------|----------|--------|
| **Create Release Branch** (`patch` default / `minor` / `major`) | any (always uses `develop`) | Bumps `version` in `pyproject.toml` on `develop`, cuts `release/<version>` from it and opens the PR `release: <version>` into `main`, listing the PRs it includes. Stops if a release PR is already open or `develop` has no changes from `main`. |
| **Post Release** | runs by itself when a `release/*` PR merges into `main` | Tags `v<version>`, creates the GitHub Release with the PR's list as notes, pushes the contract package to `contract-v<version>`, and merges `main` back into `develop`. |
| **Publish alpha** | any branch | Pre-release `alpha-<branch>`, versioned `<latest>+alpha.<branch>.<sha>`, and contract package `contract-alpha-<branch>`. Both replaced on each run, linked in a comment on the branch's PR, deleted when the PR closes (**Alpha cleanup**). |

A release and an alpha both carry two files:

- `comfy-workflow-io-nodes-<version>.zip`: the node pack to upload to Comfy.
- `workflow-io-contract.ts`: the TypeScript contract generated from the nodes, followed by the types of a
  workflow as Brand Brain's API returns it (`WorkflowIoApiWorkflow`, written by hand in
  `scripts/contract_api_workflow.ts`)
  (`scripts/generate_workflow_io_contract.py`); its header names the release
  it came from.

The same contract is also an npm package, `@silverside-ai/workflow-io-contract`
(compiled `.js` and `.d.ts`, plus the `.ts`), that isn't published to a
registry (its `"private": true` makes `npm publish` refuse it): `scripts/push_contract_package.sh` commits it on the `contract`
branch and tags it `contract-v<version>` (an alpha's tag is
`contract-alpha-<branch>`, on no branch). Brand Brain installs it from git:

```json
"@silverside-ai/workflow-io-contract": "github:Silverside-AI/comfy-workflow-io-nodes#contract-v0.1.5"
```

and imports it from there (so does its design system, `brand-brain-design-system`), so rolling out a
contract change is bumping that tag. Its lockfile pins the tag's commit; a
release tag never moves, but an alpha's does, so run `npm install` again after
each alpha.

The run summary links the zip and contract and names the package tag. After a release, roll it out as in
step 8 of [Development](#development).

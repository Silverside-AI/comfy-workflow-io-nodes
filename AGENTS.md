# Agents working in `comfy-workflow-io-nodes`

Read [docs/comfy-json-ui-contract.md](docs/comfy-json-ui-contract.md) first for the Comfy JSON ↔ Brand Brain UI contract.

The process from a change to a release (local checks, PR into `develop`, an optional alpha tested in `silverside-comfyui/brand-brain-dev`, release, rollout) is in the README's [Development](README.md#development) section.

Before changing **`VALUE_TYPES`** or **`value_type`**, follow:

- [.cursor/skills/push-changes/SKILL.md](.cursor/skills/push-changes/SKILL.md)

Repo facts: default branch **`develop`** (PRs go there); `main` only moves when a `release/*` PR merges, as in LoRA-forge; CI runs `tests/test_saved_workflows.py` on pull requests: node changes must keep the fixtures in `tests/fixtures/` validating; see the push-changes skill. Node changes add a line to `CHANGELOG.md`. Contract changes affect saved workflows and downstream parsers—keep diffs small and backward compatible.

# Comfy JSON UI contract

Workflow IO nodes attach an API contract to a ComfyUI graph. Exported workflow JSON should carry enough information for **Brand Brain Composer** to build the run form without admins configuring every field by hand in the mapping editor. Authors set inputs once in ComfyUI; the app translates that into widgets. The saved mapping remains authoritative after pre-fill (admins can override).

This document describes what belongs in **this repository** versus the frontend, and how semantic fields such as `value_type` fit in.

## Comfy vs Brand Brain

| Where | Responsibility |
|-------|------------------|
| **Comfy / this repo** | Exported JSON describes what each input **is** and **how it behaves** (type, `options`, multi-value + `separator`, `value_type`, `enabled_by`). |
| **Brand Brain** | Renders the **UI**: widget choice, layout, grid, styling. Parser and mapping editor bridge Comfy → composer; the composer reads the saved mapping. |

Node widgets must not encode layout, colours, or toolbar placement. Passthrough at `run()` time; semantics exist for export and the app only.

## Semantic fields (behavior, not presentation)

Input **classes** (Text, Int, Enum, …) name data types. They do not say how choices should **look**. For enum-like inputs, the app may also need:

| Source in export / mapping | What it declares | What Brand Brain infers |
|----------------------------|------------------|-------------------------|
| **Workflow IO Multi Enum Input** (or `multiple: true` on the mapping) | Several options at once | Multi picker |
| `separator` | How the downstream node splits the string value | How to join picks when calling the API |
| `value_type` (e.g. `aspect_ratio`, `strength`) | What each option, a number or a Bool **means** | Which control to use (e.g. ratio shapes instead of plain labels; a slider for a strength; a switch for a Bool that `enables` a step) |

Do **not** add to Workflow IO nodes: grid area names, Svelte widget ids, colours, or CSS hints.

**Workflow IO Multi Enum Input** is implemented in this repo (merged SIL-1730). Wiring it through parser, mapping editor, and composer is platform work in other repositories.

## `value_type` vocabulary

`value_type` says what a value means, so Brand Brain can show it appropriately. It's an optional widget (default `none`) on Enum, Multi Enum, Int, Float and Bool nodes: on an Enum it says what each option means; on a number or a Bool, what the value means.

The meanings live in [`VALUE_TYPES`](../api_nodes/common.py) in `api_nodes/common.py`, the single list to read or add to. Each entry gives the **kinds** of value it applies to (`enum`, `int`, `float`, `bool`) and what it says, and a node's dropdown offers only the meanings for its kind.

**Rules**

- A meaning describes the value, never the widget: `strength`, not "slider". Brand Brain picks the control.
- Filter by kind, never by node. A new input declares its kind (`enum`, `int`, `float`, `bool`); don't give a node class its own list or ask authors to pick a type. `VALUE_TYPES` grows with meanings, not with nodes.
- Append-only, per kind: add meanings at the end, or kinds to a meaning; never remove, rename, or take a kind away. ComfyUI rejects a saved value that is no longer in a node's list.
- If a meaning changes, add a new one and treat the old one as legacy in the app; do not edit the list in place.

### Bool: `none` or `enables`

`enables` says the Bool switches on an optional extra: off is the normal state. `none` says both states are real ways of running. Brand Brain can use this to pick a control (e.g. a switch for `enables`, labelled On/Off buttons for `none`), but that's its decision.

**Set `enables` when** it's an optional step or add-on that's off by default (Upscale Result, Add Grain, Suggest Prompt), most users never touch it, or turning it on brings in more inputs.

**Leave `none` when** neither state is obviously the normal one (Keep Original Audio: some jobs need it on, others off), or the choice changes the output a lot and should be made deliberately.

### `enabled_by`: an input shown only while a Bool is on

Turning on an `enables` Bool often brings in more inputs (Upscale Result brings
in an upscale factor). `enabled_by`, an optional widget on every Workflow IO
input, ties such an input to its Bool: it holds the Bool's `param_name`, the
same way a Text Output's `fills` names an input.

```
WorkflowIOBoolInput   param_name: "Upscale",        value_type: "enables"
WorkflowIOFloatInput  param_name: "Upscale Factor", enabled_by: "Upscale"
```

What Brand Brain does with it:

- **Shown while on.** The input appears only while the Bool is on. Off, it's
  hidden, the app sends nothing for it (the node keeps the value saved in the
  workflow) and doesn't require it, even if it's `required`.
- **Fails open.** If `enabled_by` names no input, or an input that isn't a Bool
  set to `enables`, the input is always shown. The mapping editor warns about it
  and an admin can correct or clear it; it never blocks saving or a run.
- **One level, one Bool.** An input names one Bool. A Bool may itself have
  `enabled_by` (shown only while another Bool is on): it's then off whenever
  it's hidden.

In the ComfyUI editor, `enabled_by` is a dropdown of the graph's Bool Inputs set
to `enables` ([`web/workflow_io_enabled_by.js`](../web/workflow_io_enabled_by.js)),
read each time it opens. A saved name that matches none of them stays listed,
marked *not found*. The widget is still a STRING in the node definition, so the
export carries the name as text and saved workflows validate as before.

`param_name` is unique within a workflow, so it identifies the Bool. The syntax
leaves room for conditions on other kinds of input later, such as an Enum option
(`Mode=custom`), so a `param_name` that an `enabled_by` names shouldn't contain
`=`. Empty (the default) means always shown, as before.

## Exported JSON → `api_config`

Each API node serializes its widgets into the API JSON `inputs`. The
parser maps:

```
WorkflowIOTextInput node "2"  ->  api_config.mappings["prompt"] = {
    node_id: "2", field: "value", type: "string", required: true,
    default: {enabled: true, value: "a photograph of a cat"},
    tooltip: "<description>", advanced_setting: false }

WorkflowIOFloatInput node "5"  ->  api_config.mappings["strength"] = {
    node_id: "5", field: "value", type: "float", ...,
    limit: {min: 0, max: 1, enabled: true}, step: 0.05,
    value_type: "strength",          # "none" when absent
    enabled_by: "Upscale" }        # shown only while the Upscale Bool is on; absent = always

WorkflowIOVideoInput node "6"  ->  api_config.mappings["video"] = {
    node_id: "6", field: "value", ...,
    start_frame: 1, end_frame: 0,    # trim; (1, 0) = the whole video
    max_length: 0 }                  # most frames the trim may keep; 0 = no limit

WorkflowIOImageOutput node "8"  ->  api_config.output_nodes = ["8", ...]

WorkflowIOTextOutput node "9" with action  ->  api_config.actions = [{
    node_id: "9", label: "Suggest prompt", fills: "prompt", inputs: ["video", "reference_image"] }, ...]
    # left out of output_nodes and of the normal run's workflow
```

A Video Input's optional `start_frame` / `end_frame` trim the uploaded video
before it reaches the graph: frames counted from 1, inclusive, `end_frame` 0 =
the last frame (the same convention as Workflow IO Video Trim). The app sends
them per call next to `value`; when absent the whole video is used, as before.
`max_length`, set by the workflow author, caps the trim's length in frames (0 =
no limit): the app's trim tool should keep the selection within it, and a
longer range that still arrives is cut short at its end.

Because `output_nodes` is emitted as an allowlist (not a rename map), the runner
returns each output with the exact filename the node saved — no server-side
renaming. See [`examples/sample_api_workflow.json`](../examples/sample_api_workflow.json)
for the full exported shape the parser consumes. What the app receives in the end, a workflow as
`GET /api/comfy-workflows` returns it, is typed in the TypeScript contract (`WorkflowIoApiWorkflow`).

## Actions: a step the app runs before the real run (Suggest prompt)

A Workflow IO Text Output with `action` set (a button label, e.g. `Suggest
prompt`) and `fills` (the `param_name` of an input, e.g. `Prompt`) is a step the
app runs on its own. Example: a video edit whose prompt an LLM can write from the
clip and the reference. The user presses **Suggest prompt**, the written prompt
appears in the Prompt field, they read it, change it if they like, and press
Generate: the real run uses the field as it is, so what they see is what runs.

How the app runs it:

1. **The action** (button pressed): send the workflow trimmed to that Text Output
   and every node that feeds it. ComfyUI runs every output node it is given, and
   deployments drop ComfyUI's `partial_execution_targets`, so trimming is how
   only the suggestion branch runs (no render). Send values only for the inputs
   left in the trimmed workflow; enable the button once those are filled.
2. **The result**: the job returns one `file` output, `<output_name>.txt` (UTF-8);
   its content goes into the input named by `fills`.
3. **The real run**: send the workflow without its action outputs, with the
   input as the user left it. Nodes that only fed the action don't run.

[`tools/action_graph.py`](../tools/action_graph.py) does both trims and lists each
action's inputs (`python tools/action_graph.py workflow_api.json [--write]`).
With `action` empty, the text is simply returned with the normal run.

## How data flows

```
Workflow IO widgets  →  Comfy API JSON inputs  →  parser  →  api_config.mappings  →  Composer
```

Deploy and rollout order (editor + runner, backend registration, Image Reframer, etc.) are documented with the platform rollout notes, not in this repo.

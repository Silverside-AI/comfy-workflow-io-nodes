import { app } from "../../scripts/app.js";

// enabled_by on every Workflow IO input: a dropdown of the graph's Bool Inputs set to `enables`, instead of a
// free-text box. Editor only: the widget stays a STRING in Python, so a saved workflow stores the chosen
// param_name as text and ComfyUI validates it as before (a COMBO declared in Python has one fixed list per node
// type, and ComfyUI rejects a saved value that isn't in it).

const INPUT_CLASSES = new Set([
    "WorkflowIOTextInput",
    "WorkflowIOIntInput",
    "WorkflowIOFloatInput",
    "WorkflowIOBoolInput",
    "WorkflowIOEnumInput",
    "WorkflowIOMultiEnumInput",
    "WorkflowIOSeedInput",
    "WorkflowIOImageInput",
    "WorkflowIOVideoInput",
]);
const WIDGET = "enabled_by";
const ALWAYS = "Always";
const NOT_FOUND = " (not found)";

const widgetValue = (node, name) => node.widgets?.find((w) => w.name === name)?.value;

/** param_names of the graph's Bool Inputs set to `enables`, other than `self`, sorted. */
function enablingParamNames(self) {
    const names = new Set();
    for (const node of app.graph?._nodes ?? []) {
        if (node === self || node.comfyClass !== "WorkflowIOBoolInput") continue;
        if (widgetValue(node, "value_type") !== "enables") continue;
        const name = String(widgetValue(node, "param_name") ?? "").trim();
        if (name) names.add(name);
    }
    return [...names].sort((a, b) => a.localeCompare(b));
}

/** Swap the node's enabled_by text box for a dropdown in the same place, keeping its value. */
function useDropdown(node) {
    const index = node.widgets?.findIndex((w) => w.name === WIDGET) ?? -1;
    if (index < 0 || node.widgets[index].type === "combo") return;
    const text = node.widgets[index];
    const combo = node.addWidget("combo", WIDGET, text.value ?? "", () => {}, {
        // Read each time the list opens, so it follows Bools added, renamed or set to enables since.
        values: () => {
            const names = enablingParamNames(node);
            const current = String(combo.value ?? "");
            // A saved name that matches no such Bool stays listed (and marked), as Brand Brain keeps it visible.
            return ["", ...names, ...(current && !names.includes(current) ? [current] : [])];
        },
        getOptionLabel: (value) => {
            if (!value) return ALWAYS;
            return enablingParamNames(node).includes(value) ? value : value + NOT_FOUND;
        },
    });
    combo.tooltip = text.tooltip ?? text.options?.tooltip;
    // addWidget appends; put the dropdown where the text box was, so widgets_values keeps its order.
    node.widgets.pop();
    node.widgets.splice(index, 1, combo);
    text.onRemove?.();
}

app.registerExtension({
    name: "workflow_io.EnabledBy",
    beforeRegisterNodeDef(nodeType, nodeData) {
        if (!INPUT_CLASSES.has(nodeData.name)) return;

        const onNodeCreated = nodeType.prototype.onNodeCreated;
        nodeType.prototype.onNodeCreated = function () {
            const result = onNodeCreated?.apply(this, arguments);
            useDropdown(this);
            return result;
        };
    },
});

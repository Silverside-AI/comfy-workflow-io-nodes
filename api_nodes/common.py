"""Shared constants and widget helpers for the API node pack.

Every API input node carries the same block of "API metadata" widgets.
Those widget values are what ComfyUI serializes into the exported API JSON, and
they are exactly what a workflow parser reads to auto-build an ``api_config``
(no manual mapping). The runtime behaviour of the input nodes is deliberately
trivial: they pass ``value`` straight through. The API runner overrides
``value`` per call by injecting into this node's own ``value`` field.
"""

CATEGORY_INPUT = "Workflow IO/Inputs"
CATEGORY_OUTPUT = "Workflow IO/Outputs"


class _AnyType(str):
    """A type string that compares equal to every other type.

    ComfyUI validates links by comparing the source RETURN_TYPE against the
    target input type. COMBO inputs (e.g. KSampler.sampler_name / scheduler,
    CheckpointLoaderSimple.ckpt_name) have their option-list as their type, so a
    plain ``STRING`` output cannot connect to them. An output typed with this
    wildcard connects into any input, including combos. Standard ComfyUI idiom.
    """

    def __ne__(self, other):  # noqa: D105 - "not-equal" is always False
        return False


# Wildcard output type for nodes that feed COMBO/typed widgets (e.g. enums).
ANY_TYPE = _AnyType("*")

# Bumped when the widget contract changes so the parser can branch on it.
NODE_SCHEMA = "1"

# What a value means, so the app can show it appropriately. One vocabulary for
# every node that declares it: meaning -> (kinds of value it applies to, what it
# says). A node offers only the meanings for its kind, so an Enum never shows
# "strength" and a Float never shows "aspect_ratio".
# Only add: a new meaning (at the end), or a new kind on an existing one. Never
# remove, rename or take a kind away: ComfyUI rejects a saved value that is no
# longer in that node's list. Order doesn't break saved values, it just keeps
# the dropdowns stable.
VALUE_TYPES = {
    "none": (("enum", "int", "float", "bool"), "no particular meaning"),
    "aspect_ratio": (("enum",), "ratios like 16:9, drawn as shapes"),
    "strength": (("int", "float"), "an amount judged by eye between min and max"),
    "degrees": (("int", "float"), "an angle in degrees"),
    "frame_count": (("int",), "an exact number of video frames"),
    "enables": (("bool",), "turns a step of the workflow on or off"),
}


def value_types_for(kind: str) -> list:
    """The meanings a node of this kind offers, in vocabulary order."""
    return [name for name, (kinds, _) in VALUE_TYPES.items() if kind in kinds]


def value_type_widget(kind: str) -> dict:
    """The optional ``value_type`` widget, for a node's ``optional`` section.

    ``kind`` is the node's kind of value (``enum``, ``int``, ``float`` or
    ``bool``); the dropdown lists only the meanings that apply to it. Optional so workflows
    saved before a node had it keep passing ComfyUI's validation; a missing
    value means ``none``.
    """
    names = value_types_for(kind)
    subject = "each option" if kind == "enum" else "the value"
    meanings = "; ".join(f"{name}: {VALUE_TYPES[name][1]}" for name in names if name != "none")
    return {
        "value_type": (
            names,
            {
                "default": "none",
                "tooltip": f"What {subject} means, so the app can show it appropriately ({meanings}).",
            },
        ),
    }


def enabled_by_widget() -> dict:
    """The optional ``enabled_by`` widget, for an input node's ``optional`` section.

    The ``param_name`` of a Bool input whose ``value_type`` is ``enables``: the
    app shows this input only while that Bool is on. Empty (the default) means
    always shown. Optional so workflows saved before a node had it keep passing
    ComfyUI's validation.

    The syntax leaves room for conditions on other inputs later (e.g.
    ``mode=custom`` for an Enum option), so a ``param_name`` used here should
    not contain ``=``.
    """
    return {
        "enabled_by": (
            "STRING",
            {
                "default": "",
                "tooltip": "param_name of a Bool input set to 'enables'. The app shows this input only while that "
                           "Bool is on. Empty = always shown.",
            },
        ),
    }


def meta_widgets(default_required: bool = True) -> dict:
    """The metadata widgets shared by every input node.

    Returned as a plain dict so callers can splat it into INPUT_TYPES and add
    their type-specific ``value`` widget alongside.
    """
    return {
        "param_name": (
            "STRING",
            {
                "default": "",
                "tooltip": "API parameter name callers use in their request. Must be unique within the workflow.",
            },
        ),
        "required": (
            "BOOLEAN",
            {
                "default": default_required,
                "tooltip": "If true, callers must supply this input. If false, the current value is the default.",
            },
        ),
        "description": (
            "STRING",
            {
                "default": "",
                "multiline": True,
                "tooltip": "Human-readable description surfaced in the generated API docs.",
            },
        ),
        "example": (
            "STRING",
            {
                "default": "",
                "tooltip": "Example value shown in the API docs. Purely documentation.",
            },
        ),
        "advanced": (
            "BOOLEAN",
            {
                "default": False,
                "tooltip": "Mark as an advanced parameter (hidden behind a toggle in the caller UI).",
            },
        ),
        "group": (
            "STRING",
            {
                "default": "",
                "tooltip": "Optional group label for organizing related parameters in docs/UI.",
            },
        ),
        "order": (
            "INT",
            {
                "default": 0,
                "min": 0,
                "max": 9999,
                "tooltip": "Display order in the caller UI / docs (lower shows first).",
            },
        ),
    }


def editor_run(extra_pnginfo) -> bool:
    """True when a run was queued from the ComfyUI editor, which sends the UI
    workflow along in extra_pnginfo. Nodes write their editor previews only
    then, so deployed (API) runs don't spend time on files nobody sees."""
    return isinstance(extra_pnginfo, dict) and "workflow" in extra_pnginfo


# The metadata widget names, in the order they appear. The parser can iterate
# these to strip metadata from a node's inputs and find the real payload field.
META_FIELDS = ("param_name", "required", "description", "example", "advanced", "group", "order")

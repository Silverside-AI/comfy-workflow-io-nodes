"""API input nodes.

Each node exposes a single ``value`` payload widget plus the shared metadata
block. At runtime the node passes ``value`` through unchanged (the API runner
overrides ``value`` per call). Because the injection target is always this
node's OWN ``value`` field, the mapping is stable and unambiguous — it never
points into a third-party node the user might swap out.

These nodes are passthrough on purpose: they can sit anywhere in the graph,
including mid-workflow to expose an intermediate value as an API knob.
"""

import os

from .common import ANY_TYPE, CATEGORY_INPUT, enabled_by_widget, meta_widgets, value_type_widget
from .trim import MAX_FRAMES


class _WorkflowIOInputBase:
    CATEGORY = CATEGORY_INPUT
    FUNCTION = "run"


class WorkflowIOTextInput(_WorkflowIOInputBase):
    """String parameter (single or multi-line)."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "param_name": meta_widgets()["param_name"],
                "value": ("STRING", {"default": "", "multiline": True}),
                **{k: v for k, v in meta_widgets().items() if k != "param_name"},
            },
            "optional": enabled_by_widget(),
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("value",)

    def run(self, param_name, value, **_meta):
        return (value,)


class WorkflowIOIntInput(_WorkflowIOInputBase):
    """Integer parameter with optional min/max/step. The optional ``value_type``
    says what the value means (see ``common.VALUE_TYPES``)."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "param_name": meta_widgets()["param_name"],
                "value": ("INT", {"default": 0, "min": -2147483648, "max": 2147483647}),
                "min": ("INT", {"default": 0, "min": -2147483648, "max": 2147483647,
                                "tooltip": "Minimum accepted value (documented + validated)."}),
                "max": ("INT", {"default": 2147483647, "min": -2147483648, "max": 2147483647,
                                "tooltip": "Maximum accepted value (documented + validated)."}),
                "step": ("INT", {"default": 1, "min": 1, "tooltip": "Step hint for the caller UI."}),
                **{k: v for k, v in meta_widgets().items() if k != "param_name"},
            },
            "optional": {**value_type_widget("int"), **enabled_by_widget()},
        }

    RETURN_TYPES = ("INT",)
    RETURN_NAMES = ("value",)

    def run(self, param_name, value, **_meta):
        return (int(value),)


class WorkflowIOFloatInput(_WorkflowIOInputBase):
    """Float parameter with optional min/max/step. The optional ``value_type``
    says what the value means (see ``common.VALUE_TYPES``)."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "param_name": meta_widgets()["param_name"],
                "value": ("FLOAT", {"default": 0.0, "step": 0.01}),
                "min": ("FLOAT", {"default": 0.0, "tooltip": "Minimum accepted value."}),
                "max": ("FLOAT", {"default": 1.0, "tooltip": "Maximum accepted value."}),
                "step": ("FLOAT", {"default": 0.01, "tooltip": "Step hint for the caller UI."}),
                **{k: v for k, v in meta_widgets().items() if k != "param_name"},
            },
            "optional": {**value_type_widget("float"), **enabled_by_widget()},
        }

    RETURN_TYPES = ("FLOAT",)
    RETURN_NAMES = ("value",)

    def run(self, param_name, value, **_meta):
        return (float(value),)


class WorkflowIOBoolInput(_WorkflowIOInputBase):
    """Boolean parameter. The optional ``value_type`` says what the value means
    (see ``common.VALUE_TYPES``)."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "param_name": meta_widgets()["param_name"],
                "value": ("BOOLEAN", {"default": False}),
                **{k: v for k, v in meta_widgets().items() if k != "param_name"},
            },
            "optional": {**value_type_widget("bool"), **enabled_by_widget()},
        }

    RETURN_TYPES = ("BOOLEAN",)
    RETURN_NAMES = ("value",)

    def run(self, param_name, value, **_meta):
        return (bool(value),)


class WorkflowIOEnumInput(_WorkflowIOInputBase):
    """String parameter restricted to a fixed set of options.

    ``options`` lists the allowed values, one per line or comma-separated; the
    parser turns it into the api_config ``options`` allowlist. ``value`` holds
    the current/default choice. The optional ``value_type`` says what each option
    means (see ``common.VALUE_TYPES``).
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "param_name": meta_widgets()["param_name"],
                "value": ("STRING", {"default": "", "tooltip": "Current/default choice. Should be one of the options."}),
                "options": ("STRING", {
                    "default": "",
                    "multiline": True,
                    "tooltip": "Allowed values, one per line or comma-separated. Becomes the API enum allowlist.",
                }),
                **{k: v for k, v in meta_widgets().items() if k != "param_name"},
            },
            "optional": {**value_type_widget("enum"), **enabled_by_widget()},
        }

    # Wildcard so the choice can drive COMBO inputs (sampler_name, scheduler,
    # ckpt_name, lora_name, ...) as well as plain STRING inputs.
    RETURN_TYPES = (ANY_TYPE,)
    RETURN_NAMES = ("value",)

    def run(self, param_name, value, options="", **_meta):
        return (value,)


class WorkflowIOMultiEnumInput(_WorkflowIOInputBase):
    """Several of a fixed set of options at once.

    Like the Enum input, but ``value`` holds the picks joined by ``separator``
    (e.g. ``1:1,16:9``), which is how the downstream node splits what it
    receives. Its own class because the output must be a plain STRING: several
    values can never feed a COMBO input, so it can't share the Enum's wildcard.
    ``separator`` and ``value_type`` are optional, like on the Enum input.
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "param_name": meta_widgets()["param_name"],
                "value": ("STRING", {"default": "", "tooltip": "Current/default picks, joined by the separator."}),
                "options": ("STRING", {
                    "default": "",
                    "multiline": True,
                    "tooltip": "Allowed values, one per line or comma-separated. Becomes the API enum allowlist.",
                }),
                **{k: v for k, v in meta_widgets().items() if k != "param_name"},
            },
            "optional": {
                "separator": ("STRING", {
                    "default": ",",
                    "tooltip": "How the downstream node splits the value it receives.",
                }),
                **value_type_widget("enum"),
                **enabled_by_widget(),
            },
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("value",)

    def run(self, param_name, value, options="", **_meta):
        return (value,)


class WorkflowIOSeedInput(_WorkflowIOInputBase):
    """Integer seed. When omitted at call time the runner can auto-randomize it."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "param_name": meta_widgets(default_required=False)["param_name"],
                "value": ("INT", {"default": 0, "min": 0, "max": 0xffffffffffffffff}),
                "randomize_if_omitted": ("BOOLEAN", {
                    "default": True,
                    "tooltip": "If the caller omits this input, generate a fresh random seed per run.",
                }),
                **{k: v for k, v in meta_widgets(default_required=False).items() if k != "param_name"},
            },
            "optional": enabled_by_widget(),
        }

    RETURN_TYPES = ("INT",)
    RETURN_NAMES = ("value",)

    def run(self, param_name, value, randomize_if_omitted=True, **_meta):
        return (int(value),)


class WorkflowIOImageInput(_WorkflowIOInputBase):
    """Image parameter. Behaves like LoadImage: reads a file from the ComfyUI
    input directory named by ``value``. The API runner writes the caller's
    uploaded bytes to that directory and sets ``value`` to the filename per
    request.

    An optional input (``required`` off) left empty outputs no image (None for
    both outputs), so a node that takes it as an optional input, such as a
    reference image slot, runs without it. A node that needs the image fails
    as it would without it. A required input left empty raises a clear error.

    Outputs (IMAGE, MASK) just like LoadImage so it drops into existing graphs.
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "param_name": meta_widgets()["param_name"],
                "value": ("STRING", {"default": "", "tooltip": "Filename in the input dir (set by the API runner per call)."}),
                "accepted_formats": ("STRING", {
                    "default": "png,jpg,jpeg,webp",
                    "tooltip": "Comma-separated accepted upload formats (documentation + validation hint).",
                }),
                "max_size_mb": ("INT", {"default": 100, "min": 1, "max": 500,
                                        "tooltip": "Maximum accepted upload size in MB."}),
                **{k: v for k, v in meta_widgets().items() if k != "param_name"},
            },
            "optional": enabled_by_widget(),
        }

    RETURN_TYPES = ("IMAGE", "MASK")
    RETURN_NAMES = ("image", "mask")

    def run(self, param_name, value, accepted_formats="", max_size_mb=100, required=True, **_meta):
        if not (value or "").strip():
            # No file. Optional: hand on no image, so nodes that take it as an optional input (a reference
            # image) run without it. Required: say so, rather than failing to open the input folder itself.
            if not required:
                return (None, None)
            raise ValueError(f"WorkflowIOImageInput '{param_name}': no image was given, and it is required.")

        import numpy as np
        import torch
        from PIL import Image, ImageOps
        import folder_paths

        path = folder_paths.get_annotated_filepath(value)
        if not path or not os.path.exists(path):
            # Fall back to the input dir directly (the runner writes there).
            path = os.path.join(folder_paths.get_input_directory(), value)
        if not os.path.exists(path):
            raise FileNotFoundError(
                f"WorkflowIOImageInput '{param_name}': image '{value}' not found in the input directory."
            )

        img = Image.open(path)
        img = ImageOps.exif_transpose(img)  # bake orientation
        rgb = img.convert("RGB")
        arr = np.array(rgb).astype(np.float32) / 255.0
        image = torch.from_numpy(arr)[None,]

        if "A" in img.getbands():
            alpha = np.array(img.getchannel("A")).astype(np.float32) / 255.0
            mask = 1.0 - torch.from_numpy(alpha)
        else:
            mask = torch.zeros((rgb.height, rgb.width), dtype=torch.float32)
        return (image, mask[None,])


class WorkflowIOVideoInput(_WorkflowIOInputBase):
    """Video parameter. Behaves like ComfyUI's core LoadVideo node: the API
    runner writes the caller's uploaded video to the input directory and sets
    ``value`` to the filename; this node just resolves that path and hands
    back a VIDEO handle (``comfy_api`` ``VideoInput``), so it drops into any
    graph that consumes VIDEO (GetVideoComponents, VideoSlice, SaveVideo, ...).

    Decoding is deferred to whatever node consumes the VIDEO downstream —
    unlike eagerly decoding to frames here, this preserves audio and avoids
    paying the decode cost when it isn't needed.

    Optional ``start_frame`` / ``end_frame`` trim the video to a frame range, so
    the app can send a trim with the upload. Same convention as Workflow IO
    Video Trim: frames counted from 1, inclusive, ``end_frame`` 0 = the last
    frame. The defaults (1, 0) keep the whole video, as before.

    Optional ``max_length`` caps how many frames the trim may keep, for models
    that take at most so many frames. The app's trim tool should keep the
    selection within it; if a longer range arrives anyway, ``end_frame`` is
    pulled in to ``start_frame + max_length - 1``. 0 (the default) = no limit.
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "param_name": meta_widgets()["param_name"],
                "value": ("STRING", {"default": "", "tooltip": "Filename in the input dir (set by the API runner per call)."}),
                "accepted_formats": ("STRING", {
                    "default": "mp4,mov,webm",
                    "tooltip": "Comma-separated accepted upload formats (documentation + validation hint).",
                }),
                "max_size_mb": ("INT", {"default": 100, "min": 1, "max": 2000,
                                        "tooltip": "Maximum accepted upload size in MB."}),
                **{k: v for k, v in meta_widgets().items() if k != "param_name"},
            },
            "optional": {
                "start_frame": ("INT", {"default": 1, "min": 1, "max": MAX_FRAMES,
                                        "tooltip": "Trim: first frame kept (1 = first frame of the video). "
                                                   "The app may set it per call."}),
                "end_frame": ("INT", {"default": 0, "min": 0, "max": MAX_FRAMES,
                                      "tooltip": "Trim: last frame kept, inclusive. 0 = last frame of the video. "
                                                 "The app may set it per call."}),
                "max_length": ("INT", {"default": 0, "min": 0, "max": MAX_FRAMES,
                                      "tooltip": "Trim: most frames the trim may keep. 0 = no limit. "
                                                 "A longer range is cut short at its end."}),
                **enabled_by_widget(),
            },
        }

    RETURN_TYPES = ("VIDEO",)
    RETURN_NAMES = ("video",)

    def run(self, param_name, value, accepted_formats="", max_size_mb=100, start_frame=1, end_frame=0,
            max_length=0, **_meta):
        import folder_paths
        from comfy_api.input_impl import VideoFromFile

        path = folder_paths.get_annotated_filepath(value) if value else ""
        if not path or not os.path.exists(path):
            # Fall back to the input dir directly (the runner writes there).
            path = os.path.join(folder_paths.get_input_directory(), value)
        if not os.path.exists(path):
            raise FileNotFoundError(
                f"WorkflowIOVideoInput '{param_name}': video '{value}' not found in the input directory."
            )

        if start_frame <= 1 and end_frame <= 0 and max_length <= 0:
            return (VideoFromFile(path),)  # no trim: the whole video, as before

        from . import _video as V

        info = V.probe(path)
        total = len(info["pts"])
        start, end, _ = V.clamp_range(total, start_frame, end_frame, 0)
        if max_length > 0:
            end = min(end, start + max_length - 1)
        if start == 1 and end == total:
            return (VideoFromFile(path),)
        start_time, duration = V.window(info, start - 1, end - 1)
        return (V._video_from_file_cls()(path, start_time=start_time, duration=duration),)

"""Built-in-compatible UNET, CLIP, VAE, and LoRA loaders with slash-agnostic names.

`this/is/my/path/model.safetensors` and `this\\is\\my\\path\\model.safetensors`
resolve to the same file on Windows and Linux. Loading itself is delegated to
the built-in nodes.
"""

import os

import folder_paths
import nodes
from comfy_api.latest import io


_PATH_NOTE = (
    "Subfolders accept either slash style, so this/is/model.safetensors and "
    "this\\is\\model.safetensors work on both Windows and Linux."
)

# V3 execute runs on a locked class clone, which cannot keep the built-in
# per-node LoRA cache. Hold one LoraLoaderModelOnly per graph node instead.
_lora_loaders: dict[str, nodes.LoraLoaderModelOnly] = {}


def normalize_model_name(name: str) -> str:
    """Fold both separators into the relative path this OS uses.

    Backslashes are turned into forward slashes first, so Linux treats them as
    separators. os.path.normpath then applies this OS's separator and collapses
    duplicate slashes and '.' segments.
    """
    if not isinstance(name, str):
        return name
    return os.path.normpath(name.replace("\\", "/"))


def resolve_listed_name(names: list[str], name: str) -> str | None:
    """Return the dropdown entry that names the same file, or None."""
    if not isinstance(name, str):
        return None
    target = normalize_model_name(name)
    for candidate in names:
        if isinstance(candidate, str) and normalize_model_name(candidate) == target:
            return candidate
    return None


def name_for_loader(names: list[str], name: str) -> str:
    """Prefer the listed spelling, then the normalized relative path."""
    found = resolve_listed_name(names, name)
    if found is not None:
        return found
    if not isinstance(name, str):
        return name
    return normalize_model_name(name)


def _widget(node_cls, name: str) -> tuple[list, dict, bool]:
    spec = node_cls.INPUT_TYPES()
    for group in ("required", "optional"):
        entry = spec.get(group, {}).get(name)
        if entry is None:
            continue
        options = entry[0]
        extra = entry[1] if len(entry) > 1 and isinstance(entry[1], dict) else {}
        return list(options), extra, group == "optional"
    raise KeyError(f"{node_cls.__name__}.{name}")


def _validate_listed(names: list[str], name, folder: str) -> bool | str:
    # Linked inputs are still unresolved during validation.
    if name is None:
        return True
    if resolve_listed_name(names, name) is not None:
        return True
    return f"Model in folder '{folder}' with filename '{name}' not found."


def _aliases(*extra: str) -> list[str]:
    aliases = ["cherry", *extra]
    seen = set()
    ordered = []
    for alias in aliases:
        if alias not in seen:
            seen.add(alias)
            ordered.append(alias)
    return ordered


def _lora_loader_for(node_cls) -> nodes.LoraLoaderModelOnly:
    hidden = getattr(node_cls, "hidden", None)
    key = getattr(hidden, "unique_id", None) if hidden is not None else None
    if not key:
        key = "_shared"
    loader = _lora_loaders.get(key)
    if loader is None:
        loader = nodes.LoraLoaderModelOnly()
        _lora_loaders[key] = loader
    return loader


class CherryUNETLoader(io.ComfyNode):
    @classmethod
    def define_schema(cls) -> io.Schema:
        unet_names, _, _ = _widget(nodes.UNETLoader, "unet_name")
        dtypes, dtype_extra, _ = _widget(nodes.UNETLoader, "weight_dtype")
        return io.Schema(
            node_id="CherryUNETLoader",
            display_name="Load Diffusion Model 🍒",
            category="model/loaders",
            description="Loads a diffusion model the same way as Load Diffusion Model. " + _PATH_NOTE,
            search_aliases=_aliases("unet", "diffusion", "load diffusion model", "model loader"),
            inputs=[
                io.Combo.Input(
                    "unet_name",
                    options=unet_names,
                    tooltip=_PATH_NOTE,
                ),
                io.Combo.Input(
                    "weight_dtype",
                    options=dtypes,
                    advanced=dtype_extra.get("advanced"),
                ),
            ],
            outputs=[io.Model.Output()],
        )

    @classmethod
    def validate_inputs(cls, unet_name):
        names, _, _ = _widget(nodes.UNETLoader, "unet_name")
        return _validate_listed(names, unet_name, "diffusion_models")

    @classmethod
    def execute(cls, unet_name, weight_dtype) -> io.NodeOutput:
        names, _, _ = _widget(nodes.UNETLoader, "unet_name")
        unet_name = name_for_loader(names, unet_name)
        model, = nodes.UNETLoader().load_unet(unet_name, weight_dtype)
        return io.NodeOutput(model)


class CherryCLIPLoader(io.ComfyNode):
    @classmethod
    def define_schema(cls) -> io.Schema:
        clip_names, _, _ = _widget(nodes.CLIPLoader, "clip_name")
        clip_types, _, _ = _widget(nodes.CLIPLoader, "type")
        devices, device_extra, device_optional = _widget(nodes.CLIPLoader, "device")
        description = getattr(nodes.CLIPLoader, "DESCRIPTION", "") or ""
        if description:
            description = description + "\n\n" + _PATH_NOTE
        else:
            description = "Loads a text encoder the same way as Load CLIP. " + _PATH_NOTE
        return io.Schema(
            node_id="CherryCLIPLoader",
            display_name="Load CLIP 🍒",
            category="model/loaders",
            description=description,
            search_aliases=_aliases("clip", "text encoder", "load clip", "clip loader"),
            inputs=[
                io.Combo.Input(
                    "clip_name",
                    options=clip_names,
                    tooltip=_PATH_NOTE,
                ),
                io.Combo.Input("type", options=clip_types),
                io.Combo.Input(
                    "device",
                    options=devices,
                    optional=device_optional,
                    advanced=device_extra.get("advanced"),
                ),
            ],
            outputs=[io.Clip.Output()],
        )

    @classmethod
    def validate_inputs(cls, clip_name):
        names, _, _ = _widget(nodes.CLIPLoader, "clip_name")
        return _validate_listed(names, clip_name, "text_encoders")

    @classmethod
    def execute(cls, clip_name, type="stable_diffusion", device="default") -> io.NodeOutput:
        names, _, _ = _widget(nodes.CLIPLoader, "clip_name")
        clip_name = name_for_loader(names, clip_name)
        clip, = nodes.CLIPLoader().load_clip(clip_name, type=type, device=device)
        return io.NodeOutput(clip)


class CherryVAELoader(io.ComfyNode):
    @classmethod
    def define_schema(cls) -> io.Schema:
        vae_names, _, _ = _widget(nodes.VAELoader, "vae_name")
        return io.Schema(
            node_id="CherryVAELoader",
            display_name="Load VAE 🍒",
            category="model/loaders",
            description=(
                "Loads a VAE the same way as Load VAE, including pixel_space and the TAESD approximations. "
                + _PATH_NOTE
            ),
            search_aliases=_aliases("vae", "load vae", "vae loader"),
            inputs=[
                io.Combo.Input(
                    "vae_name",
                    options=vae_names,
                    tooltip=_PATH_NOTE,
                ),
            ],
            outputs=[io.Vae.Output()],
        )

    @classmethod
    def validate_inputs(cls, vae_name):
        names, _, _ = _widget(nodes.VAELoader, "vae_name")
        return _validate_listed(names, vae_name, "vae")

    @classmethod
    def execute(cls, vae_name) -> io.NodeOutput:
        names, _, _ = _widget(nodes.VAELoader, "vae_name")
        vae_name = name_for_loader(names, vae_name)
        vae, = nodes.VAELoader().load_vae(vae_name)
        return io.NodeOutput(vae)


class CherryLoraLoaderModelOnly(io.ComfyNode):
    @classmethod
    def define_schema(cls) -> io.Schema:
        lora_names, _, _ = _widget(nodes.LoraLoaderModelOnly, "lora_name")
        _, strength_extra, _ = _widget(nodes.LoraLoaderModelOnly, "strength_model")
        description = getattr(nodes.LoraLoaderModelOnly, "DESCRIPTION", "") or ""
        description = (description + " " if description else "") + _PATH_NOTE
        aliases = list(getattr(nodes.LoraLoaderModelOnly, "SEARCH_ALIASES", []) or [])
        return io.Schema(
            node_id="CherryLoraLoaderModelOnly",
            display_name="Load LoRA 🍒",
            category="model/loaders",
            essentials_category=getattr(nodes.LoraLoader, "ESSENTIALS_CATEGORY", None),
            description=description,
            search_aliases=_aliases(*aliases),
            inputs=[
                io.Model.Input(
                    "model",
                    tooltip="The diffusion model the LoRA will be applied to.",
                ),
                io.Combo.Input(
                    "lora_name",
                    options=lora_names,
                    tooltip=_PATH_NOTE,
                ),
                io.Float.Input(
                    "strength_model",
                    default=strength_extra.get("default", 1.0),
                    min=strength_extra.get("min", -100.0),
                    max=strength_extra.get("max", 100.0),
                    step=strength_extra.get("step", 0.01),
                    tooltip="How strongly to modify the diffusion model. This value can be negative.",
                ),
            ],
            outputs=[io.Model.Output()],
            hidden=[io.Hidden.unique_id],
        )

    @classmethod
    def validate_inputs(cls, lora_name):
        names, _, _ = _widget(nodes.LoraLoaderModelOnly, "lora_name")
        return _validate_listed(names, lora_name, "loras")

    @classmethod
    def execute(cls, model, lora_name, strength_model) -> io.NodeOutput:
        names, _, _ = _widget(nodes.LoraLoaderModelOnly, "lora_name")
        lora_name = name_for_loader(names, lora_name)
        model, = _lora_loader_for(cls).load_lora_model_only(model, lora_name, strength_model)
        return io.NodeOutput(model)

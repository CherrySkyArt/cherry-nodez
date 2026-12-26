"""Load Audio, plus a Supabase bucket fallback and an Upload button.

The chosen file is read from ComfyUI's input folder, the same way Load Audio
does. If it is not there, the same filename is downloaded from the bucket's
audio/ folder into input and then loaded. Upload sends that input file to
audio/ and stops when the name is already there. Storage creates the audio/
prefix on the first upload.
"""

import logging
import os

import folder_paths
from comfy_api.latest import io
from comfy_extras.nodes_audio import load as load_audio_file

from .load_image_deluxe import (
    StorageError,
    _file_hash,
    _publish,
    ensure_local,
    fetch_named,
    image_name,
    upload_named,
)

log = logging.getLogger("cherry-nodez")

_PREFIX = "audio"
_STATUS_EVENT = "cherry-load-audio-deluxe-status"
_EMPTY = "Choose an audio file."
_REJECTED = "That audio name is not allowed."


def audio_name(audio: str) -> str:
    return image_name(audio, empty=_EMPTY, rejected=_REJECTED)


def audio_path(audio: str) -> str:
    return folder_paths.get_annotated_filepath(audio_name(audio))


def input_audio_choices() -> list[str]:
    folder = folder_paths.get_input_directory()
    os.makedirs(folder, exist_ok=True)
    try:
        names = os.listdir(folder)
    except OSError:
        names = []
    # Load Audio lists audio and video files in the input folder.
    return sorted(folder_paths.filter_files_content_types(names, ["audio", "video"]))


def _upload_audio(audio):
    return upload_named(audio, _PREFIX, empty=_EMPTY, rejected=_REJECTED)


def _fetch_audio(audio):
    return fetch_named(audio, _PREFIX, empty=_EMPTY, rejected=_REJECTED)


class LoadAudioDeluxe(io.ComfyNode):
    @classmethod
    def define_schema(cls) -> io.Schema:
        return io.Schema(
            node_id="LoadAudioDeluxe_Cherry",
            display_name="Load Audio Deluxe 🍒",
            category="audio",
            essentials_category="Audio",
            search_aliases=["load audio", "audio", "upload", "bucket", "supabase", "input", "cherry"],
            description=(
                "Loads audio from the input folder, the same way Load Audio does. "
                "If that file is not in input, downloads the same filename from audio/ in the Supabase bucket "
                "into input and loads it. Upload sends the input file to audio/ and refuses "
                "when that filename is already there."
            ),
            inputs=[
                io.Combo.Input(
                    "audio",
                    options=input_audio_choices(),
                    upload=io.UploadType.audio,
                    tooltip="Audio in the input folder. The chooser copies a new file into input.",
                ),
            ],
            outputs=[io.Audio.Output()],
            hidden=[io.Hidden.unique_id],
        )

    @classmethod
    def validate_inputs(cls, audio) -> bool | str:
        # Accept a name that is not in input yet. Execution downloads it from the bucket.
        # Declaring `audio` here also skips the combo-list check that would block that name.
        try:
            audio_name(audio)
        except ValueError as exc:
            return str(exc)
        return True

    @classmethod
    def fingerprint_inputs(cls, audio):
        try:
            path = audio_path(audio)
            name = audio_name(audio)
        except ValueError:
            return f"invalid:{audio}"
        if not os.path.isfile(path):
            return f"missing:{name}"
        try:
            return _file_hash(path)
        except OSError:
            return f"missing:{name}"

    @classmethod
    def execute(cls, audio) -> io.NodeOutput:
        node_id = cls.hidden.unique_id if cls.hidden is not None else None
        created = None
        try:
            message, created = ensure_local(audio, _PREFIX, empty=_EMPTY, rejected=_REJECTED)
            waveform, sample_rate = load_audio_file(audio_path(audio))
            loaded = {"waveform": waveform.unsqueeze(0), "sample_rate": sample_rate}
        except StorageError as exc:
            _publish(node_id, str(exc), _STATUS_EVENT)
            raise
        except Exception as exc:
            if created:
                try:
                    os.remove(created)
                except OSError:
                    pass
            text = str(exc).strip() or "The audio could not be opened."
            _publish(node_id, text, _STATUS_EVENT)
            raise
        _publish(node_id, message, _STATUS_EVENT)
        return io.NodeOutput(loaded)


def register_routes() -> None:
    if getattr(register_routes, "done", False):
        return
    try:
        from aiohttp import web
        from server import PromptServer
    except Exception:
        return
    server = getattr(PromptServer, "instance", None)
    if server is None:
        return

    @server.routes.post("/cherry/load-audio-deluxe/upload")
    async def load_audio_deluxe_upload(request):
        import asyncio

        try:
            payload = await request.json()
        except Exception:
            payload = {}
        audio = payload.get("audio") if isinstance(payload, dict) else None
        try:
            ok, message = await asyncio.get_running_loop().run_in_executor(None, _upload_audio, audio)
        except Exception:
            log.exception("Load Audio Deluxe upload failed")
            ok, message = False, "Upload failed."
        return web.json_response({"ok": ok, "message": message})

    @server.routes.post("/cherry/load-audio-deluxe/fetch")
    async def load_audio_deluxe_fetch(request):
        import asyncio

        try:
            payload = await request.json()
        except Exception:
            payload = {}
        audio = payload.get("audio") if isinstance(payload, dict) else None
        try:
            ok, message = await asyncio.get_running_loop().run_in_executor(None, _fetch_audio, audio)
        except Exception:
            log.exception("Load Audio Deluxe fetch failed")
            ok, message = False, "Fetch failed."
        return web.json_response({"ok": ok, "message": message})

    register_routes.done = True


register_routes()

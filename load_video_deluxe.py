"""Load a video file, plus a Supabase bucket fallback and an Upload button.

The file stays a video. It is read from ComfyUI's input folder, and if it is
not there the same filename is downloaded from the bucket's videos/ folder
into input. Upload sends that input file to videos/ and stops when the name
is already there. The node then outputs the selected frames as an IMAGE batch, the audio
track, and video info. frame_load_cap, skip_first_frames, and
select_every_nth follow Video Helper Suite.
"""

import logging
import os

import folder_paths
from comfy_api.latest import InputImpl, io

from .load_image_deluxe import (
    StorageError,
    _publish,
    ensure_local,
    fetch_named,
    image_name,
    upload_named,
)

log = logging.getLogger("cherry-nodez")

_PREFIX = "videos"
_STATUS_EVENT = "cherry-load-video-deluxe-status"
_EMPTY = "Choose a video."
_REJECTED = "That video name is not allowed."
# One decoded frame is float32 RGB. Keep 2 GB free, then use at most half of what remains.
_BYTES_PER_FRAME_PIXEL = 3 * 4
_RESERVE_BYTES = 2 << 30
_FALLBACK_BUDGET = 4 << 30
_FRAME_MAX = 2**31 - 1


class VideoTooLarge(Exception):
    """The frame batch would use too much memory. The video file is left as it is."""


def video_name(file: str) -> str:
    return image_name(file, empty=_EMPTY, rejected=_REJECTED)


def video_path(file: str) -> str:
    return folder_paths.get_annotated_filepath(video_name(file))


def input_video_choices() -> list[str]:
    folder = folder_paths.get_input_directory()
    os.makedirs(folder, exist_ok=True)
    try:
        names = [name for name in os.listdir(folder) if os.path.isfile(os.path.join(folder, name))]
    except OSError:
        names = []
    return sorted(folder_paths.filter_files_content_types(names, ["video"]))


def _upload_video(file):
    return upload_named(file, _PREFIX, empty=_EMPTY, rejected=_REJECTED)


def _fetch_video(file):
    return fetch_named(file, _PREFIX, empty=_EMPTY, rejected=_REJECTED)


def frame_byte_budget() -> int:
    """How many bytes the frame batch may use."""
    try:
        import psutil

        available = int(psutil.virtual_memory().available)
    except Exception:
        return _FALLBACK_BUDGET
    leftover = available - _RESERVE_BYTES
    if leftover <= 0:
        return 0
    return leftover // 2


def ensure_frame_budget(frames: int, width: int, height: int) -> None:
    needed = int(frames) * int(width) * int(height) * _BYTES_PER_FRAME_PIXEL
    budget = frame_byte_budget()
    if needed <= budget:
        return
    raise VideoTooLarge(
        f"Too large to load as frames: {frames} frames at {width}x{height} "
        f"need about {needed / (1024 ** 3):.1f} GB, and {budget / (1024 ** 3):.1f} GB is free for this. "
        "The video file was not changed."
    )


def frame_window(total: int, skip: int, nth: int, cap: int) -> tuple[int, int]:
    """Source frame indexes to decode, first and last included.

    Same rules as Video Helper Suite: skip that many frames, then keep every
    nth, and stop after cap frames. A cap of 0 means the rest of the file.
    A negative skip counts back from the end, so -20 on a 100-frame video
    starts at frame 80.
    """
    if nth < 1:
        raise ValueError("select_every_nth must be at least 1.")
    if cap < 0:
        raise ValueError("frame_load_cap cannot be negative.")
    if total <= 0:
        raise ValueError("The video has no frames.")
    if skip < 0:
        skip = max(0, total + skip)
    if skip >= total:
        raise ValueError("skip_first_frames is past the end of the video.")
    if cap == 0:
        last = skip + ((total - 1 - skip) // nth) * nth
    else:
        last = skip + (cap - 1) * nth
        if last >= total:
            last = skip + ((total - 1 - skip) // nth) * nth
    return skip, last


def frames_from_video(path: str, frame_load_cap: int = 0, skip_first_frames: int = 0, select_every_nth: int = 1):
    """Decode the selected frames. The file itself is unchanged."""
    source = InputImpl.VideoFromFile(path)
    width, height = source.get_dimensions()
    total = int(source.get_frame_count())
    fps = float(source.get_frame_rate() or 0)
    skip = int(skip_first_frames)
    nth = int(select_every_nth)
    cap = int(frame_load_cap)
    first, last = frame_window(total, skip, nth, cap)
    decode_count = last - first + 1
    ensure_frame_budget(decode_count, width, height)

    full_file = first == 0 and last >= total - 1
    if full_file or fps <= 0:
        chosen = source
        already_skipped = False
    else:
        chosen = source.as_trimmed(first / fps, decode_count / fps, strict_duration=False)
        if chosen is None:
            raise ValueError("Those frame settings land past the end of the video.")
        already_skipped = True

    components = chosen.get_components()
    images = components.images
    if images is None or images.ndim != 4 or images.shape[0] == 0:
        raise ValueError("The video has no frames.")
    if not already_skipped and first:
        images = images[first:]
    if nth > 1:
        images = images[::nth]
    if cap > 0:
        images = images[:cap]
    if images.shape[0] == 0:
        raise ValueError("No frames selected.")
    if first or nth > 1 or cap > 0:
        images = images.contiguous()

    loaded_count = int(images.shape[0])
    source_duration = (total / fps) if fps else float(source.get_duration())
    loaded_fps = (fps / nth) if fps else 0.0
    # Same fields Video Helper Suite puts on its video_info output.
    video_info = {
        "source_fps": fps,
        "source_frame_count": total,
        "source_duration": source_duration,
        "source_width": int(width),
        "source_height": int(height),
        "loaded_fps": loaded_fps,
        "loaded_frame_count": loaded_count,
        "loaded_duration": (loaded_count * nth / fps) if fps else 0.0,
        "loaded_width": int(images.shape[2]),
        "loaded_height": int(images.shape[1]),
    }
    return images, components.audio, video_info


class LoadVideoDeluxe(io.ComfyNode):
    @classmethod
    def define_schema(cls) -> io.Schema:
        return io.Schema(
            node_id="LoadVideoDeluxe_Cherry",
            display_name="Load Video Deluxe 🍒",
            category="video",
            essentials_category="Basics",
            has_intermediate_output=True,
            search_aliases=["load video", "video", "upload", "bucket", "supabase", "input", "cherry"],
            description=(
                "Loads a video file from the input folder. If that file is not in input, downloads the same "
                "filename from videos/ in the Supabase bucket into input. Upload sends the video file to videos/ "
                "and refuses when that filename is already there. Outputs frames as IMAGE, plus audio and video info."
            ),
            inputs=[
                io.Combo.Input(
                    "file",
                    options=input_video_choices(),
                    upload=io.UploadType.video,
                    tooltip="Video in the input folder. The chooser copies a new file into input.",
                ),
                io.Int.Input(
                    "frame_load_cap",
                    default=0,
                    min=0,
                    max=_FRAME_MAX,
                    step=1,
                    tooltip="Maximum frames to keep. 0 loads through the end of the file.",
                ),
                io.Int.Input(
                    "skip_first_frames",
                    default=0,
                    min=-_FRAME_MAX,
                    max=_FRAME_MAX,
                    step=1,
                    tooltip="Frames to skip at the start. A negative number counts back from the end, so -20 on a 100-frame video starts at frame 80.",
                ),
                io.Int.Input(
                    "select_every_nth",
                    default=1,
                    min=1,
                    max=_FRAME_MAX,
                    step=1,
                    tooltip="After the skip, keep every nth frame. 1 keeps every frame.",
                ),
            ],
            outputs=[
                io.Image.Output(
                    display_name="IMAGE",
                    tooltip="The selected frames, as an image batch. Refuses when that batch would use more than half of free memory.",
                ),
                io.Audio.Output(
                    display_name="audio",
                    tooltip="The audio track from the video. Empty when the file has no audio.",
                ),
                io.Custom("VHS_VIDEOINFO").Output(
                    display_name="video_info",
                    tooltip="Frame rate, size, and length, in the form Video Helper Suite uses.",
                ),
            ],
            hidden=[io.Hidden.unique_id],
        )

    @classmethod
    def validate_inputs(cls, file, frame_load_cap=0, skip_first_frames=0, select_every_nth=1) -> bool | str:
        # Accept a name that is not in input yet. Execution downloads it from the bucket.
        # Declaring `file` here also skips the combo-list check that would block that name.
        try:
            video_name(file)
        except ValueError as exc:
            return str(exc)
        if int(select_every_nth) < 1:
            return "select_every_nth must be at least 1."
        if int(frame_load_cap) < 0:
            return "frame_load_cap cannot be negative."
        return True

    @classmethod
    def fingerprint_inputs(cls, file, frame_load_cap=0, skip_first_frames=0, select_every_nth=1):
        # Load Video uses the file's modification time so large videos are not hashed.
        try:
            path = video_path(file)
            name = video_name(file)
        except ValueError:
            return f"invalid:{file}"
        choice = f"{int(skip_first_frames)}:{int(select_every_nth)}:{int(frame_load_cap)}"
        if not os.path.isfile(path):
            return f"missing:{name}:{choice}"
        try:
            return f"{os.path.getmtime(path)}:{choice}"
        except OSError:
            return f"missing:{name}:{choice}"

    @classmethod
    def execute(cls, file, frame_load_cap=0, skip_first_frames=0, select_every_nth=1) -> io.NodeOutput:
        node_id = cls.hidden.unique_id if cls.hidden is not None else None
        created = None
        try:
            message, created = ensure_local(file, _PREFIX, empty=_EMPTY, rejected=_REJECTED)
            path = video_path(file)
            images, audio, video_info = frames_from_video(
                path, frame_load_cap, skip_first_frames, select_every_nth
            )
        except StorageError as exc:
            _publish(node_id, str(exc), _STATUS_EVENT)
            raise
        except VideoTooLarge as exc:
            _publish(node_id, str(exc), _STATUS_EVENT)
            raise
        except Exception as exc:
            if created:
                try:
                    os.remove(created)
                except OSError:
                    pass
            text = str(exc).strip() or "The video could not be opened."
            _publish(node_id, text, _STATUS_EVENT)
            raise
        _publish(node_id, message, _STATUS_EVENT)
        return io.NodeOutput(images, audio, video_info)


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

    @server.routes.post("/cherry/load-video-deluxe/upload")
    async def load_video_deluxe_upload(request):
        import asyncio

        try:
            payload = await request.json()
        except Exception:
            payload = {}
        file = payload.get("file") if isinstance(payload, dict) else None
        try:
            ok, message = await asyncio.get_running_loop().run_in_executor(None, _upload_video, file)
        except Exception:
            log.exception("Load Video Deluxe upload failed")
            ok, message = False, "Upload failed."
        return web.json_response({"ok": ok, "message": message})

    @server.routes.post("/cherry/load-video-deluxe/fetch")
    async def load_video_deluxe_fetch(request):
        import asyncio

        try:
            payload = await request.json()
        except Exception:
            payload = {}
        file = payload.get("file") if isinstance(payload, dict) else None
        try:
            ok, message = await asyncio.get_running_loop().run_in_executor(None, _fetch_video, file)
        except Exception:
            log.exception("Load Video Deluxe fetch failed")
            ok, message = False, "Fetch failed."
        return web.json_response({"ok": ok, "message": message})

    register_routes.done = True


register_routes()

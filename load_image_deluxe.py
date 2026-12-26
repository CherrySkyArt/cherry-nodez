"""Load Image, plus a Supabase bucket fallback and an Upload button.

The chosen file is read from ComfyUI's input folder. If it is not there, the
same filename is downloaded from the bucket's images/ folder into input and
then loaded. Upload sends that input file to images/ and stops when the name
is already there. Storage creates the images/ prefix on the first upload.
"""

import hashlib
import json
import logging
import mimetypes
import os
import urllib.error
import urllib.parse
import urllib.request

import folder_paths
import nodes
from comfy_api.latest import io

log = logging.getLogger("cherry-nodez")

_MISSING_CONFIG = (
    "Supabase settings are missing. Set CHERRY_SUPABASE_URL, CHERRY_SUPABASE_KEY, "
    "and CHERRY_SUPABASE_BUCKET in cherry-nodez/.env."
)
_STATUS_EVENT = "cherry-load-image-deluxe-status"
_IMAGE_PREFIX = "images"


class StorageError(Exception):
    """A bucket call failed in a way the node should show on its status line."""


def load_env_file(path: str) -> None:
    """Fill any unset CHERRY_SUPABASE_* variables from a local env file."""
    try:
        handle = open(path, "r", encoding="utf-8")
    except OSError:
        return
    with handle:
        for raw in handle:
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
                value = value[1:-1]
            if key and key not in os.environ:
                os.environ[key] = value


def image_name(
    image: str,
    *,
    empty: str = "Choose an image.",
    rejected: str = "That image name is not allowed.",
) -> str:
    """Return the input-folder relative name, or raise ValueError."""
    if not isinstance(image, str):
        raise ValueError(empty)
    name, _base = folder_paths.annotated_filepath(image.strip())
    name = name.strip().replace("\\", "/")
    if not name or name.startswith("/") or (len(name) >= 2 and name[1] == ":"):
        raise ValueError(rejected)
    parts = [part for part in name.split("/") if part]
    if not parts or any(part in (".", "..") for part in parts):
        raise ValueError(rejected)
    return "/".join(parts)


def local_path(image: str) -> str:
    """Resolve a widget value to a file inside the input folder."""
    return folder_paths.get_annotated_filepath(image_name(image))


def bucket_key(filename: str, prefix: str = _IMAGE_PREFIX) -> str:
    """Object key under prefix/. Storage creates that folder on the first upload."""
    return f"{prefix}/{filename}"


def input_image_choices() -> list[str]:
    folder = folder_paths.get_input_directory()
    try:
        names = [name for name in os.listdir(folder) if os.path.isfile(os.path.join(folder, name))]
    except OSError:
        names = []
    names = folder_paths.filter_files_content_types(names, ["image"])
    return sorted(names)


def _settings() -> tuple[str, str, str]:
    url = os.environ.get("CHERRY_SUPABASE_URL", "").strip().rstrip("/")
    key = os.environ.get("CHERRY_SUPABASE_KEY", "").strip()
    bucket = os.environ.get("CHERRY_SUPABASE_BUCKET", "").strip().strip("/")
    if not url or not key or not bucket:
        raise StorageError(_MISSING_CONFIG)
    if not url.startswith("https://") or "/" in bucket or "\\" in bucket:
        raise StorageError("Supabase settings in cherry-nodez/.env look wrong.")
    return url, key, bucket


def _json_body(raw: bytes) -> dict:
    # Image bytes are not an error payload. Parsing them would also waste time on big files.
    if not raw or raw[:1] not in (b"{", b"["):
        return {}
    try:
        data = json.loads(raw.decode("utf-8", errors="replace"))
    except (UnicodeError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _server_message(data: dict) -> str:
    message = data.get("message") or data.get("error") or data.get("msg") or ""
    text = str(message).strip()
    return " ".join(text.split())[:180]


def _classify(status: int, data: dict) -> str:
    message = _server_message(data).lower()
    code = str(data.get("statusCode") or data.get("code") or "")
    if "bucket" in message and "not found" in message:
        return "no_bucket"
    if status in (401, 403) or "unauthorized" in message or "permission" in message or "jwt" in message:
        return "denied"
    if "already exists" in message or "duplicate" in message or status == 409:
        return "duplicate"
    if status in (200, 201, 204):
        return "exists"
    if status == 404 or code == "404" or "not found" in message or "does not exist" in message:
        return "missing"
    return "error"


def _object_url(bucket: str, key: str, info: bool = False) -> str:
    base, _key, _bucket = _settings()
    bucket_part = urllib.parse.quote(bucket, safe="")
    object_part = urllib.parse.quote(key, safe="/")
    kind = "object/info" if info else "object"
    return f"{base}/storage/v1/{kind}/{bucket_part}/{object_part}"


def _request(method: str, url: str, data: bytes | None = None, headers: dict | None = None) -> tuple[int, bytes]:
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        return exc.code, raw
    except urllib.error.URLError as exc:
        raise StorageError("Could not reach the bucket.") from exc


def _auth_headers(content_type: str | None = None, extra: dict | None = None) -> dict:
    _url, key, _bucket = _settings()
    headers = {
        "apikey": key,
        "Authorization": f"Bearer {key}",
    }
    if content_type:
        headers["Content-Type"] = content_type
    if extra:
        headers.update(extra)
    return headers


def object_state(key: str) -> tuple[str, str]:
    """Return (kind, server_message). kind is exists, missing, duplicate, denied, no_bucket, or error."""
    _url, _secret, bucket = _settings()
    status, raw = _request("GET", _object_url(bucket, key, info=True), headers=_auth_headers())
    data = _json_body(raw)
    kind = _classify(status, data)
    if kind != "error":
        return kind, _server_message(data)
    # A storage server that has no /object/info route answers with a generic error.
    # This project answers a missing object with HTTP 400 and an empty body.
    status, raw = _request("HEAD", _object_url(bucket, key), headers=_auth_headers())
    if status == 400 and not raw:
        return "missing", ""
    data = _json_body(raw)
    return _classify(status, data), _server_message(data)


def _state_message(
    kind: str,
    data_message: str,
    filename: str,
    missing_message: str,
    prefix: str = _IMAGE_PREFIX,
) -> str | None:
    if kind == "missing":
        return missing_message
    if kind == "denied":
        return "The bucket refused access. Check the storage policy for the publishable key."
    if kind == "no_bucket":
        return "That bucket was not found."
    if kind == "duplicate":
        return f"{filename} is already in {prefix}/. Not uploaded."
    if kind == "error":
        detail = data_message or "the bucket returned an unexpected response"
        return f"Could not use the bucket: {detail}"
    return None


def ensure_local(
    image: str,
    prefix: str = _IMAGE_PREFIX,
    *,
    empty: str = "Choose an image.",
    rejected: str = "That image name is not allowed.",
) -> tuple[str, str | None]:
    """Make sure the file is in input.

    Returns the status sentence and, when this call created the file, its path.
    The path lets a failed decode delete only the file we just downloaded.
    `prefix` is the bucket folder. Storage creates it on the first upload.
    """
    filename = image_name(image, empty=empty, rejected=rejected)
    key = bucket_key(filename, prefix)
    path = folder_paths.get_annotated_filepath(filename)
    if os.path.isfile(path):
        return f"Loaded {filename} from input.", None

    missing = f"{filename} is not in input or in {prefix}/."
    _url, _key, bucket = _settings()
    kind, detail = object_state(key)
    if kind != "exists":
        message = _state_message(kind, detail, filename, missing, prefix)
        raise StorageError(message or missing)

    status, raw = _request("GET", _object_url(bucket, key), headers=_auth_headers())
    body = _json_body(raw)
    kind = _classify(status, body)
    if kind != "exists" or not raw or body.get("statusCode") or body.get("error"):
        message = _state_message(kind, _server_message(body), filename, missing, prefix)
        raise StorageError(message or f"Could not download {filename}.")

    folder = os.path.dirname(path)
    os.makedirs(folder, exist_ok=True)
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
    if hasattr(os, "O_BINARY"):
        flags |= os.O_BINARY
    try:
        handle = os.open(path, flags)
    except FileExistsError:
        return f"Loaded {filename} from input.", None
    try:
        os.write(handle, raw)
    except Exception:
        os.close(handle)
        os.remove(path)
        raise
    os.close(handle)
    return f"Loaded {filename} from {prefix}/ into input.", path


def upload_named(
    image,
    prefix: str = _IMAGE_PREFIX,
    *,
    empty: str = "Choose an image.",
    rejected: str = "That image name is not allowed.",
) -> tuple[bool, str]:
    """Upload the input file to prefix/ unless that name is already there."""
    try:
        filename = image_name(image, empty=empty, rejected=rejected)
        key = bucket_key(filename, prefix)
        path = folder_paths.get_annotated_filepath(filename)
    except ValueError as exc:
        return False, str(exc)
    if not os.path.isfile(path):
        return False, f"{filename} is not in the input folder."

    try:
        _url, _key, bucket = _settings()
        kind, detail = object_state(key)
    except StorageError as exc:
        return False, str(exc)

    if kind == "exists" or kind == "duplicate":
        return False, f"{filename} is already in {prefix}/. Not uploaded."
    if kind != "missing":
        return False, _state_message(kind, detail, filename, "", prefix) or "Could not check the bucket."

    content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"
    with open(path, "rb") as handle:
        payload = handle.read()
    if not payload:
        return False, f"{filename} is empty."

    try:
        status, raw = _request(
            "POST",
            _object_url(bucket, key),
            data=payload,
            headers=_auth_headers(content_type, {"x-upsert": "false"}),
        )
    except StorageError as exc:
        return False, str(exc)

    body = _json_body(raw)
    result = _classify(status, body)
    if result == "exists":
        return True, f"Uploaded {filename} to {prefix}/."
    if result == "duplicate":
        return False, f"{filename} is already in {prefix}/. Not uploaded."
    message = _state_message(result, _server_message(body), filename, f"Could not upload {filename}.", prefix)
    return False, message or f"Could not upload {filename}."


def fetch_named(
    name,
    prefix: str = _IMAGE_PREFIX,
    *,
    empty: str = "Choose an image.",
    rejected: str = "That image name is not allowed.",
) -> tuple[bool, str]:
    """Download prefix/name into input when that file is not already there."""
    try:
        filename = image_name(name, empty=empty, rejected=rejected)
        _message, created = ensure_local(name, prefix, empty=empty, rejected=rejected)
    except StorageError as exc:
        return False, str(exc)
    except ValueError as exc:
        return False, str(exc)
    if created:
        return True, f"Fetched {filename} from {prefix}/ into input."
    return True, f"{filename} is already in the input folder."


def _publish(node_id, message: str, event: str = _STATUS_EVENT) -> None:
    if not node_id:
        return
    try:
        from server import PromptServer
    except Exception:
        return
    server = getattr(PromptServer, "instance", None)
    if server is None:
        return
    server.send_sync(event, {"node_id": str(node_id), "message": message})


def _file_hash(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class LoadImageDeluxe(io.ComfyNode):
    @classmethod
    def define_schema(cls) -> io.Schema:
        return io.Schema(
            node_id="LoadImageDeluxe_Cherry",
            display_name="Load Image Deluxe 🍒",
            category="image",
            essentials_category="Basics",
            search_aliases=["load image", "image", "upload", "bucket", "supabase", "input", "cherry"],
            description=(
                "Loads an image from the input folder, the same way Load Image does. "
                "If that file is not in input, downloads the same filename from images/ in the Supabase bucket "
                "into input and loads it. Upload sends the input file to images/ and refuses "
                "when that filename is already there."
            ),
            inputs=[
                io.Combo.Input(
                    "image",
                    options=input_image_choices(),
                    upload=io.UploadType.image,
                    image_folder=io.FolderType.input,
                    tooltip="Image in the input folder. The chooser copies a new file into input.",
                ),
            ],
            outputs=[
                io.Image.Output(display_name="IMAGE"),
                io.Mask.Output(display_name="MASK"),
            ],
            hidden=[io.Hidden.unique_id],
        )

    @classmethod
    def validate_inputs(cls, image) -> bool | str:
        # Accept a name that is not in input yet. Execution downloads it from the bucket.
        # Declaring `image` here also skips the combo-list check that would block that name.
        try:
            image_name(image)
        except ValueError as exc:
            return str(exc)
        return True

    @classmethod
    def fingerprint_inputs(cls, image):
        try:
            path = local_path(image)
            name = image_name(image)
        except ValueError:
            return f"invalid:{image}"
        if not os.path.isfile(path):
            return f"missing:{name}"
        try:
            return _file_hash(path)
        except OSError:
            return f"missing:{name}"

    @classmethod
    def execute(cls, image) -> io.NodeOutput:
        node_id = cls.hidden.unique_id if cls.hidden is not None else None
        created = None
        try:
            message, created = ensure_local(image)
            loaded = nodes.LoadImage().load_image(image_name(image))
        except StorageError as exc:
            _publish(node_id, str(exc))
            raise
        except Exception as exc:
            if created:
                try:
                    os.remove(created)
                except OSError:
                    pass
            text = str(exc).strip() or "The image could not be opened."
            _publish(node_id, text)
            raise
        _publish(node_id, message)
        return io.NodeOutput(loaded[0], loaded[1])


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

    @server.routes.post("/cherry/load-image-deluxe/upload")
    async def load_image_deluxe_upload(request):
        import asyncio

        try:
            payload = await request.json()
        except Exception:
            payload = {}
        image = payload.get("image") if isinstance(payload, dict) else None
        try:
            ok, message = await asyncio.get_running_loop().run_in_executor(None, upload_named, image)
        except Exception:
            log.exception("Load Image Deluxe upload failed")
            ok, message = False, "Upload failed."
        return web.json_response({"ok": ok, "message": message})

    @server.routes.post("/cherry/load-image-deluxe/fetch")
    async def load_image_deluxe_fetch(request):
        import asyncio

        try:
            payload = await request.json()
        except Exception:
            payload = {}
        image = payload.get("image") if isinstance(payload, dict) else None
        try:
            ok, message = await asyncio.get_running_loop().run_in_executor(None, fetch_named, image)
        except Exception:
            log.exception("Load Image Deluxe fetch failed")
            ok, message = False, "Fetch failed."
        return web.json_response({"ok": ok, "message": message})

    register_routes.done = True


load_env_file(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))
register_routes()

import { app } from "/scripts/app.js";
import { api } from "/scripts/api.js";

const UPLOAD_NAME = "Upload to Supabase";
const FETCH_NAME = "Fetch from Supabase";
const STATUS_WIDGET = "cherry_status_line";
const FONT = "12px sans-serif";
const LINE_HEIGHT = 16;
const PAD_Y = 8;

const NODES = {
  LoadImageDeluxe_Cherry: {
    event: "cherry-load-image-deluxe-status",
    uploadPath: "/cherry/load-image-deluxe/upload",
    fetchPath: "/cherry/load-image-deluxe/fetch",
    field: "image",
    log: "[Cherry Load Image Deluxe]",
  },
  LoadAudioDeluxe_Cherry: {
    event: "cherry-load-audio-deluxe-status",
    uploadPath: "/cherry/load-audio-deluxe/upload",
    fetchPath: "/cherry/load-audio-deluxe/fetch",
    field: "audio",
    log: "[Cherry Load Audio Deluxe]",
  },
  LoadVideoDeluxe_Cherry: {
    event: "cherry-load-video-deluxe-status",
    uploadPath: "/cherry/load-video-deluxe/upload",
    fetchPath: "/cherry/load-video-deluxe/fetch",
    field: "file",
    log: "[Cherry Load Video Deluxe]",
  },
};

function nodeConfig(node) {
  return NODES[node?.type] || NODES[node?.comfyClass] || null;
}

function isDeluxe(node) {
  return nodeConfig(node) != null;
}

function ensureAudioPlayer(nodeData) {
  // Comfy adds the file button for any input named "audio", then reads a player
  // it only creates for the built-in LoadAudio node. Add that player first.
  if (nodeData.name !== "LoadAudioDeluxe_Cherry") return;
  const required = nodeData.input?.required;
  if (!required || required.audioUI) return;
  const upload = required.upload;
  delete required.upload;
  required.audioUI = ["AUDIO_UI", {}];
  if (upload) required.upload = upload;
}

function eachNode(fn) {
  const seen = new Set();
  const visit = (graph) => {
    if (!graph || seen.has(graph)) return;
    seen.add(graph);
    for (const node of graph.nodes || graph._nodes || []) {
      fn(node);
      if (node.subgraph) visit(node.subgraph);
    }
  };
  visit(app.rootGraph || app.graph);
}

function findNode(id) {
  if (id == null) return null;
  const wanted = String(id);
  let found = null;
  eachNode((node) => {
    if (!found && String(node.id) === wanted && isDeluxe(node)) found = node;
  });
  if (found) return found;
  if (!wanted.includes(":")) return null;
  const tail = wanted.split(":").pop();
  const matches = [];
  eachNode((node) => {
    if (String(node.id) === tail && isDeluxe(node)) matches.push(node);
  });
  return matches.length === 1 ? matches[0] : null;
}

function messageLines(node, message) {
  if (!message) return [];
  const width = Math.max(80, (node.size?.[0] || 240) - 20);
  const canvas = messageLines.canvas || (messageLines.canvas = document.createElement("canvas"));
  const ctx = canvas.getContext("2d");
  ctx.font = FONT;
  const lines = [];
  for (const paragraph of String(message).split("\n")) {
    const words = paragraph.split(/\s+/).filter(Boolean);
    if (!words.length) {
      lines.push("");
      continue;
    }
    let line = "";
    for (const word of words) {
      const next = line ? `${line} ${word}` : word;
      if (ctx.measureText(next).width <= width) {
        line = next;
        continue;
      }
      if (line) lines.push(line);
      if (ctx.measureText(word).width <= width) {
        line = word;
        continue;
      }
      let chunk = "";
      for (const ch of word) {
        const trial = chunk + ch;
        if (chunk && ctx.measureText(trial).width > width) {
          lines.push(chunk);
          chunk = ch;
        } else {
          chunk = trial;
        }
      }
      line = chunk;
    }
    if (line) lines.push(line);
  }
  return lines;
}

function messageHeight(node) {
  const lines = messageLines(node, node.properties?.cherry_status || "");
  if (!lines.length) return 0;
  return lines.length * LINE_HEIGHT + PAD_Y;
}

function fitNode(node) {
  if (node.__cherryFitting || !node.size) return;
  const size = node.computeSize?.();
  if (!size || node.size[1] >= size[1]) {
    node.setDirtyCanvas?.(true, true);
    return;
  }
  node.__cherryFitting = true;
  try {
    node.setSize?.([node.size[0], size[1]]);
  } finally {
    node.__cherryFitting = false;
  }
}

function pinStatusWidget(node) {
  const widget = node.widgets?.find((item) => item.name === STATUS_WIDGET);
  if (!widget) return;
  // A widget with computeLayoutSize becomes an "auto" grid row and splits
  // leftover node height with the preview. This row stays at the text height.
  widget.computeLayoutSize = undefined;
  widget.computeSize = (width) => [width, messageHeight(node)];
}

function applyStatus(node) {
  const message = node.properties?.cherry_status || "";
  const el = node.__cherryStatusEl;
  if (el) {
    el.textContent = message;
    el.style.display = message ? "block" : "none";
    el.style.setProperty("flex", "0 0 auto", "important");
    el.style.setProperty("height", message ? "auto" : "0px", "important");
    el.style.setProperty("min-height", "0", "important");
    el.style.overflow = "hidden";
  }
  pinStatusWidget(node);
  fitNode(node);
}

function setStatus(node, message) {
  node.properties = node.properties || {};
  node.properties.cherry_status = message || "";
  applyStatus(node);
}

function refreshMedia(node, field) {
  const widget = node.widgets?.find((item) => item.name === field);
  const value = widget?.value;
  if (widget && value != null && value !== "") {
    const values = widget.options?.values;
    if (Array.isArray(values) && !values.includes(value)) values.push(value);
    widget.callback?.(value);
  }
  if (!value) return;
  const raw = String(value);
  for (const item of node.widgets || []) {
    const root = item.element;
    if (!root) continue;
    const media = root.matches?.("img,audio,video") ? root : root.querySelector?.("img,audio,video");
    if (!media?.src || (!media.src.includes(raw) && !media.src.includes(encodeURIComponent(raw)))) continue;
    const url = new URL(media.src, window.location.href);
    url.searchParams.set("t", String(Date.now()));
    media.src = url.toString();
  }
}

async function postAction(node, widget, path, pending, doneLabel, refresh) {
  const config = nodeConfig(node);
  if (!config || !path || node.__cherryBusy) return;
  node.__cherryBusy = true;
  if (widget) widget.label = pending;
  setStatus(node, pending);
  try {
    const value = node.widgets?.find((item) => item.name === config.field)?.value;
    const res = await api.fetchApi(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ [config.field]: value }),
    });
    const text = await res.text();
    let parsed = {};
    try {
      parsed = text ? JSON.parse(text) : {};
    } catch {
      parsed = {};
    }
    setStatus(node, parsed.message || (res.ok ? "Done." : "Request failed."));
    if (parsed.ok && refresh) refreshMedia(node, config.field);
  } catch (err) {
    console.warn(config.log, err);
    setStatus(node, "Could not reach ComfyUI.");
  } finally {
    node.__cherryBusy = false;
    if (widget) widget.label = doneLabel;
    node.setDirtyCanvas?.(true, true);
  }
}

function addButton(node, name, onClick) {
  if (node.widgets?.some((item) => item.type === "button" && item.name === name)) return;
  const widget = node.addWidget("button", name, null, () => {
    onClick(widget);
  }, { serialize: false });
  widget.serialize = false;
  widget.label = name;
}

function ensureWidgets(node) {
  addButton(node, UPLOAD_NAME, (widget) => {
    void postAction(node, widget, nodeConfig(node)?.uploadPath, "Uploading…", UPLOAD_NAME, false);
  });
  addButton(node, FETCH_NAME, (widget) => {
    void postAction(node, widget, nodeConfig(node)?.fetchPath, "Fetching…", FETCH_NAME, true);
  });

  const existing = node.widgets?.find((item) => item.name === STATUS_WIDGET);
  if (existing) {
    node.__cherryStatusEl = existing.element || node.__cherryStatusEl;
    pinStatusWidget(node);
    return;
  }

  const el = document.createElement("div");
  el.style.cssText = [
    "box-sizing:border-box",
    "padding:2px 8px 6px",
    `font:${FONT}`,
    "line-height:16px",
    "color:#d5d5d5",
    "white-space:pre-wrap",
    "word-break:break-word",
    "user-select:text",
    "flex:0 0 auto",
    "height:auto",
    "min-height:0",
  ].join(";");
  node.__cherryStatusEl = el;

  const widget = node.addDOMWidget(STATUS_WIDGET, "cherry_status", el, {
    serialize: false,
    hideOnZoom: false,
    getValue: () => node.properties?.cherry_status || "",
    setValue() {},
  });
  widget.serialize = false;
  pinStatusWidget(node);
}

app.registerExtension({
  name: "Cherry.LoadImageDeluxe",
  async setup() {
    for (const config of Object.values(NODES)) {
      api.addEventListener(config.event, ({ detail }) => {
        const node = findNode(detail?.node_id);
        if (!node || nodeConfig(node)?.event !== config.event) return;
        setStatus(node, detail?.message || "");
      });
    }
  },

  async beforeRegisterNodeDef(nodeType, nodeData) {
    if (!NODES[nodeData.name]) return;
    ensureAudioPlayer(nodeData);

    const onNodeCreated = nodeType.prototype.onNodeCreated;
    nodeType.prototype.onNodeCreated = function () {
      const result = onNodeCreated?.apply(this, arguments);
      ensureWidgets(this);
      applyStatus(this);
      return result;
    };

    const onConfigure = nodeType.prototype.onConfigure;
    nodeType.prototype.onConfigure = function () {
      const result = onConfigure?.apply(this, arguments);
      ensureWidgets(this);
      applyStatus(this);
      return result;
    };

  },
});

import { app } from "/scripts/app.js";

// The dropdown lists each file once, with this OS's slashes. A workflow from
// the other OS still has the same files, just with the other slash. Point the
// widget at the listed spelling so the selection matches without a second entry.
const NODE_TYPES = new Set([
  "CherryUNETLoader",
  "CherryCLIPLoader",
  "CherryVAELoader",
  "CherryLoraLoaderModelOnly",
]);

const MODEL_WIDGETS = new Set(["unet_name", "clip_name", "vae_name", "lora_name"]);

function slashKey(value) {
  return String(value).replaceAll("\\", "/");
}

function listedSpelling(value, options) {
  if (typeof value !== "string" || !Array.isArray(options) || options.includes(value)) return value;
  const key = slashKey(value);
  return options.find((option) => typeof option === "string" && slashKey(option) === key) ?? value;
}

function alignModelWidgets(node) {
  for (const widget of node.widgets ?? []) {
    if (!MODEL_WIDGETS.has(widget.name)) continue;
    const next = listedSpelling(widget.value, widget.options?.values);
    if (next !== widget.value) widget.value = next;
  }
}

function alignSavedValues(node, info) {
  const values = info?.widgets_values;
  const widgets = node.widgets ?? [];
  if (!Array.isArray(values)) return;
  for (let i = 0; i < values.length && i < widgets.length; i++) {
    const widget = widgets[i];
    if (!MODEL_WIDGETS.has(widget?.name)) continue;
    values[i] = listedSpelling(values[i], widget.options?.values);
  }
}

app.registerExtension({
  name: "Cherry.PathLoaders",
  async beforeRegisterNodeDef(nodeType, nodeData) {
    if (!NODE_TYPES.has(nodeData?.name)) return;

    const configure = nodeType.prototype.configure;
    nodeType.prototype.configure = function (info) {
      alignSavedValues(this, info);
      const result = configure?.apply(this, arguments);
      alignModelWidgets(this);
      return result;
    };
  },
});

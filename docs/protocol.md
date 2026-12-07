# Govee LAN protocol: what this project relies on

Collected on 2026-12-05. Each statement says where it comes from: **measured** (seen on our own lights),
**source** (taken from another project, not yet checked on our hardware).

## Discovery

- Send a UDP datagram to multicast `239.255.255.250:4001`:
  `{"msg":{"cmd":"scan","data":{"account_topic":"reserve"}}}`
- Every light with LAN Control answers to the sender's IP on **port 4002** with
  `{"msg":{"cmd":"scan","data":{"ip":…,"device":…,"sku":…,"bleVersionHard":…,"bleVersionSoft":…,"wifiVersionHard":…,"wifiVersionSoft":…}}}`
  (**measured**, H6022 and H6841). `device` is an 8-byte id written like a MAC address.
- The built-in Home Assistant integration *Govee lights local* keeps port 4002 bound. A second listener on the same
  host does not reliably get the answers. Open question, see [PLAN.md](PLAN.md).

## Control

- UDP to `<ip>:4003`, JSON. The light sends no acknowledgement.
- Scenes use the command `ptReal`: `{"msg":{"cmd":"ptReal","data":{"command":[<base64 frame>, …]}}}`.
  Each frame is one 20-byte packet, the same the Govee Home app sends over Bluetooth (**measured**: works on H6022
  and H6841 for scenes without parameter).

## Frames

- A frame is up to 19 data bytes, padded with zeros to 19 bytes, followed by one checksum byte: XOR over the 19 bytes.
- A scene is sent as:
  1. parameter frames (only if the scene has a parameter block):
     - first: `a3 00 01 <number of a3 frames> <header…> <data…>`
     - middle: `a3 <index starting at 1> <17 data bytes>`
     - last: `a3 ff <data…>`
  2. final frame: `33 05 04 <code low byte> <code high byte>`

## Header of the parameter block (the model-specific part)

`scenceParam` from the catalogue is base64. How its bytes go into the `a3` frames depends on the model.

| Rule | Where from | Status |
| --- | --- | --- |
| Header `02`, then the whole parameter | govee2mqtt (`src/ble.rs`, `SetSceneCode::encode`); default group in AlgoClaw | **source**; this is what our first Pyscript sent |
| H6022: first parameter byte `41` → drop it, header `58 5a`. First byte `00` → drop it, header `04` | AlgoClaw `model_specific_parameters.json`; casi-3 applies the same two cases to every model for `sceneType` 5 | case `41`: **measured** on our H6022 on 2026-12-05 ("Fall", code 8494, plays correctly; a send with header `02` was never judged). Case `00`: **source**, test pending |
| By `sceneType`: 1 → `01`, 2 → `02`, 3 → `07` (drop two bytes), 4 → `04`, 5 → `58` (drop first byte), 6 → `0a` | casi-3 `scene_library.py` | **source** |

AlgoClaw lists more models with their own rules (H6061, H6065, H6066, H6079, H6092, H610A, …). Its table is the
starting point for the rule table of this project.

What our two catalogues contain:

| Model | Effects | without parameter | with parameter |
| --- | --- | --- | --- |
| H6022 | 96 | 11 | 79 start with `41`, 6 start with `00` (all `sceneType` 5) |
| H6841 | 123 | 12 | 111 start with `50` (all `sceneType` 5) |

Confirmed on the real light so far (**measured**): H6841 "Meteor" (code 38) and H6022 "Rainbow" (code 42), both
without parameter, and H6022 "Fall" (code 8494, parameter starts with `41`).

Open edge case: a parameter short enough to fit into the first frame (H6022 "Flash", 14 bytes). govee2mqtt then sends a
single frame `a3 ff 01 01 …`; casi-3 sends `a3 00 01 02 …` followed by an empty `a3 ff` frame. Not checked on hardware.

## Scene catalogue

- `GET https://app2.govee.com/appsku/v1/light-effect-libraries?sku=<SKU>` with the headers `AppVersion` and a
  `User-Agent` of the Govee Home app. No login (**measured**).
- Structure: `data.categories[].scenes[]` with `sceneId`, `sceneName`; each scene has `lightEffects[]` with
  `scenceParamId`, `scenceParam` (base64, may be empty), `sceneCode`, `sceneType`, `specialEffect[]`
  (per-model overrides with `supportSku`).
- `sceneId` and `scenceParamId` are the `id` / `paramId` of the Govee cloud API (**measured**: all 95 cloud scenes of
  the H6022 matched).
- Scene names can contain a no-break space (`Spring Wind`).

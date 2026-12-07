# Govee LAN Scenes for Home Assistant

![Status: beta](https://img.shields.io/badge/status-beta-orange)
![Vibe coded with Claude Code](https://img.shields.io/badge/vibe%20coded-with%20Claude%20Code-8A2BE2)

Play the scenes of the Govee Home app on your Govee lights over the local network, without the Govee cloud.
The integration adds scenes only. It does not create a light entity and does not replace any other integration, so it
runs next to Matter, the built-in *Govee lights local* integration or govee2mqtt.

> [!NOTE]
> **Beta.** This works on the maintainer's own lights. Scenes on models that are not listed as confirmed below may
> play wrong or not at all. Please report what you see as a GitHub issue: the model number, the scene name and what
> happened.

## Transparency: this project is vibe coded

All code and documentation in this repository is written by an AI (Claude, through Claude Code). The maintainer
directs the work, decides what is built and tests it on real lights, but does not review the code line by line.

What that means for you:

- Read the code before you trust it. It is small on purpose, and the packet logic is covered by tests.
- A model counts as supported only after someone has seen the scenes play on the real device. The list of confirmed
  models below says who checked what.
- Commits written by the AI carry a `Co-Authored-By` line naming the model.

## The idea

Many Govee lights are controlled through Matter today: on, off, brightness and colours work locally and fast. What
Matter does not offer are the animated scenes of the Govee Home app. This integration fills exactly that gap:

- one **select entity "Scene"** per light, with every scene the Govee Home app lists for that model
- an optional second select entity **"Favorite scene"** with only the scenes you pick
- the scene catalogue of a model is downloaded once from Govee's public scene library and stored; after that
  everything is local (UDP to port 4003 of the light, command `ptReal`)

## Installation

With HACS:

1. In HACS open the three-dots menu and choose **Custom repositories**.
2. Enter `https://github.com/Coernel82/homeassistant-govee-lan-scenes` and choose the category **Integration**.
3. Download **Govee LAN Scenes** and restart Home Assistant.

Manually: copy the folder `custom_components/govee_lan_scenes` into `/config/custom_components/` and restart Home
Assistant.

## Setup and options

Requirement: **LAN Control** is switched on for the light in the Govee Home app.

Go to **Settings → Devices & services → Add integration → Govee LAN Scenes**. Choose to search the network, or to enter
the IP address and the model number by hand.

> [!IMPORTANT]
> While the built-in integration *Govee lights local* is loaded, it holds UDP port 4002 and the search finds nothing.
> Use the manual entry then.

On first setup the scene catalogue of the model is downloaded once from Govee's public scene library. This needs
internet access once per model. After that everything runs locally.

- When adding a light you can optionally pick an existing `light` entity (for example the Matter one). The scene
  entities then appear on that light's device instead of a separate `Govee <model>` device. Unlink it later in the
  options and the entities get their own device back; entity ids and unique ids stay the same.
- In the options you can also choose **favorite scenes**. They are offered in a second select entity "Favorite scene"
  (in your order) next to the full "Scene" select. Without favorites that entity does not exist.
- The button **Reload scene catalog** downloads the catalogue of the model again, for example after Govee added
  scenes.

## Use in automations

There is no separate action. A scene is started with the built-in action `select.select_option` on the scene entity.

In the automation editor: add the action **Select: Select option**, pick the scene entity and choose the scene from
the list.

In YAML:

```yaml
action: select.select_option
target:
  entity_id: select.govee_h6022_scene
data:
  option: Sunrise
```

A scene does not necessarily switch the light on. To be safe, switch the light on first, for example through Matter.

## Confirmed models

This list comes from `CONFIRMED_MODELS` in `custom_components/govee_lan_scenes/core/rules.py`.

| Model | Status |
| --- | --- |
| H6022 | Scenes without parameter and scenes whose parameter starts with `0x41`: confirmed on hardware. Scenes whose parameter starts with `0x00`: rule taken from AlgoClaw, not confirmed. |
| H6841 | Scenes without parameter: confirmed on hardware. Scenes with a parameter: not confirmed. |
| All other models | Default rule (header `02` plus the full parameter, after govee2mqtt). Not confirmed. |

Do you own another model? Try a few scenes and open a GitHub issue with the model number, the scene name and what the
light did. That is how a model gets onto this list.

## Limits

- The light does not report which scene is running. The select entity shows the scene that was sent last.
- If the IP address of a light changes, the integration does not follow. Give the light a fixed address in your router, or remove
  the entry and add the light again.
- The network search does not work while *Govee lights local* holds port 4002 (see above).
- Music modes and DIY scenes are out of scope.

## Development

- The packet logic is pure Python under `custom_components/govee_lan_scenes/core/` and has tests:
  `py -m pytest tests/core`.
- Complete scene catalogues of the maintainer's models (H6022, H6841, H6870, H70D1) are in
  `tests/core/data/catalogs/` (data from Govee's public scene library; refresh with `tools/fetch_catalogs.py`).
  The tests run over all of their scenes.
- What is known about the protocol, and how sure: [docs/protocol.md](docs/protocol.md).
- Working notes, in German: [docs/PLAN.md](docs/PLAN.md) and [docs/STATUS.md](docs/STATUS.md).

## Related projects and credits

- [casi-3/ha-govee-local-scenes](https://github.com/casi-3/ha-govee-local-scenes) offers the same scenes as the effect
  list of a light entity and replaces the built-in *Govee lights local* integration. Use it if you want your lights
  controlled over the LAN API altogether.
- [wez/govee2mqtt](https://github.com/wez/govee2mqtt): the scene packet format follows its work.
- [AlgoClaw/Govee](https://github.com/AlgoClaw/Govee): model-specific packet rules.

This project is not affiliated with Govee.

## License

MIT, see [LICENSE](LICENSE).

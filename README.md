# Floe Building Library

Floe 的建筑素材地址表。目前列出 399 款模型及其预览。模型和图片留在 [Sweet Home 3D 原站](https://www.sweethome3d.com/free-3d-models/)。此仓库只维护取用地址、字节数、校验摘要和更新任务。Scopia 系列由 Space Mushrooms 与 Scopia Visual Interfaces Systems 等创作，采用 [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)。Blend Swap 系列选取 [CC0](https://creativecommons.org/publicdomain/zero/1.0/) 合集。每件的作者、名称、来源和许可随 Floe 的目录提供。

The model files and preview images stay on Sweet Home 3D. This repository stores only paths, sizes, hashes and refresh tooling. The Scopia and Blend Swap selections retain their respective attribution and license records in the app.

- [addresses.json](addresses.json) contains the reviewed paths and exact SHA-256 pins. Append each path and the extension .zip or .png to the original base https://www.sweethome3d.com/wp-content/themes/sweet-home-3d/theme/assets/models .
- [routes.json](routes.json) lists verified relocations relative to the original host. An empty routes object means the original paths apply. The catalog hash binds this file to its app index.
- The daily workflow checks 1 of 14 groups by UTC day. Manual full runs cover all entries. Each response is bounded and checked in memory. Downloaded bytes never enter Git or the workflow artifact. If a file has moved, only an identical file on the same origin can update a path. Changed bytes require review. Placed models remain in project storage.
- Local checks use Python 3 and the standard library. Run `python3 -B test_refresh.py`, then `python3 -B refresh.py --out out` for today's group. Supply `--full` to check every entry.

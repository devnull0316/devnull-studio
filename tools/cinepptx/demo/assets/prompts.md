# 生成画像のプロンプト

Codex の画像生成で作った（2026-12-03）。出力は 1672×941 前後の 16:9 で、`demo/prep_assets.py` が 1920×1080 にそろえる。
`raw/` が生成されたままの画像、`raw/` の外が下ごしらえした画像（ビルドで使うのはこちら）。

方向性: 「夜明けの大陸を、一本の線路が貫く」。夜明け前の雲海 → 平原の一本の線路 → 山の頂に最初の光とトンネル → 晴れた朝の大渓谷 → 引きの空撮。
色は彩度を落とした鋼色の青灰 → 冷たい朝の白い光 → 澄んだ緑と白い雲。紫・ネオン・ボケは使わない。

## 共通の文（各プロンプトの最後に付けた）

> Photorealistic cinematic matte painting of a fictional landscape, shot on large-format film with an anamorphic lens, subtle film grain, natural restrained color grade, deep atmospheric perspective, enormous sense of scale. 16:9 landscape. No purple, no magenta, no neon, no bokeh, no lens flare, no text, no logos, no people, no vehicles, no aircraft.

透過レイヤー（`*_near` など）は、直前に作った同じ組の主画像を参照画像として見せ、光と色をそろえてから、
「transparent background (PNG with alpha)」で生成した。

## オープニング（雲海の上、夜明け前）

- `op_far` — Aerial view from high altitude before dawn. A vast fictional continent: a sea of clouds below, distant jagged mountain range rising above the clouds. Desaturated slate blue-grey palette, only a very thin pale warm line of light on the far horizon.
- `op_mid`（透過） — Only a band of nearer billowing cloud tops filling the lower 40% of the frame, seen from above at predawn, in the same slate blue-grey light as the reference. Everything above the cloud band is fully transparent.
- `op_near`（透過） — Only torn wisps of cloud drifting close to the camera, gathered at the left and right edges and the bottom of the frame. Transparent background.

## 現在の自分（平原の一本の線路、夜明け前）

- `ima_master` — Aerial view from high altitude just below the clouds, before dawn. A vast dark plain stretches to a distant mountain range. A single straight railway line cuts across the plain from the bottom of the frame toward the mountains, slightly left of center. Far along the line, a tiny rural station with a few warm lights. Low mist lies in the hollows. Overcast sky with a faint, cold brightening near the horizon. Desaturated slate blue-grey palette; the station lights are the only warm color.
- `ima_near`（透過） — Only soft drifting low mist and thin cloud wisps in the foreground, concentrated at the bottom and at the left and right edges, lit in the same cold predawn way. Transparent background.

## 今、始めること（最初の光、トンネルへ）

- `hj_master` — Aerial view of a deep mountain valley at the moment of first light. The first pale sunlight just touches the snowy summits of a towering mountain wall, while the valley floor is still in cool blue shadow. A single railway line runs along the valley floor from the lower left and disappears into a dark arched tunnel portal at the foot of the sheer rock wall, right of center. Soft mist over a river. Cool blue shadows with pale warm (not pink) light on the peaks.
- `hj_near`（透過） — Only dark silhouettes of tall conifer trees and a rocky outcrop in the immediate foreground at the left and right edges, slightly out of focus, in cool shadowed light. Transparent background.

## トンネル（乗車の動画）

- `tunnel_in` — Inside a long old stone-lined railway tunnel, camera low between the two rails looking straight ahead. The walls recede to a small bright opening far ahead, glowing with white morning daylight. Dim warm wall lamps at regular intervals, wet stone glistening. Strong one-point perspective with a centered vanishing point.

## 30歳の私（晴れた朝の大渓谷）

- `vs_master` — Bright clear morning in a vast green river valley seen from high above. A long multi-arched stone viaduct carries a single railway line across the valley from the lower right toward distant blue mountains. A wide river winds below; forests and meadows; white cumulus clouds drifting at eye level; crisp clean air; deep blue sky. Natural daylight colors: fresh greens, white, clear blue. Not golden hour. Keep the left third of the frame calm (open sky and soft valley).
- `vs_near`（透過） — Only a few soft white cumulus cloud fragments drifting in the foreground near the top corners and along the bottom edge, lit by clear morning sun. Transparent background.

## まとめ（引きの空撮、昼）

- `mt_master` — Extremely high altitude daytime aerial looking toward a far horizon. Beneath scattered clouds that cast shadows lies a vast continent of forests, rivers and plains; a single thin railway line runs from the lower center all the way to the horizon. Calm and hopeful; bright but soft daylight; haze at the horizon; wide open sky in the upper half.
- `mt_near`（透過） — Only scattered soft cloud fragments close to the camera, at the edges and bottom of the frame, in bright soft daylight. Transparent background.

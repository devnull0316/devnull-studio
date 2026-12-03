# 生成画像のプロンプト

Codex の画像生成で作った（2026-12-03）。`demo/prep_assets.py` が 1920×1080 にそろえる。
`raw/` が生成されたままの画像、`raw/` の外が下ごしらえした画像（ビルドで使うのはこちら）。

方向性: 「夜の側から、昼の側へ」。架空の惑星を、本物の軌道写真のような質感で。
夜の側（街の灯りが点々）→ 昼と夜の境目に最初の光 → 月面すれすれを飛ぶ → 昼の側の惑星が昇る → 引いて全体。
色は、真っ黒な宇宙・硬い白い太陽光・地表の自然な色。大気は薄い線として描くだけ。
星雲・紫・ネオン・光の粒（ボケ）は使わない。

## 共通の文（各プロンプトの最後に付ける）

> Photorealistic, like a real photograph taken from orbit with a full-frame camera and a sharp lens: true black space, hard white sunlight, physically accurate thin atmosphere, natural restrained colors, crisp fine detail, enormous sense of scale. 16:9 landscape. The planet is fictional: Earth-like but with unfamiliar continents (not Earth). No nebula, no purple, no magenta, no neon, no bokeh, no lens flare, no text, no logos, no people, no spacecraft.

透過レイヤー（「透過」と書いたもの）は、背景を完全に透明にしたアルファ付き PNG。
同じ惑星を描くものは、先に作った `op_planet` を参照画像として見せ、地表の色と質感をそろえる。

## 星空（すべての場面の遠景）

- `stars_far` — Deep space background only. Sparse, realistic stars of slightly different brightness and natural star colors (white, pale yellow, faint orange), a very faint grey-white band of the galaxy crossing diagonally from lower left to upper right with dark dust lanes. Mostly true black. No planet, no nebula colors.

## オープニング（夜の側の縁、日の出の直前）

- `op_planet`（透過） — A huge fictional planet seen from orbit at night: its curved horizon arcs across the frame, the planet fills the lower 45% of the image. The night side is very dark with faint scattered warm city lights and faint clouds. A razor-thin layer of atmosphere glows along the limb, brightening to a small intense white-gold glow on the limb right of centre where the sun is about to rise. Everything above the atmosphere (space) is fully transparent.

## 現在の自分（夜の側を見下ろす）

- `ima_planet`（透過） — Looking obliquely down from low orbit on the night side of the same planet. The surface fills the frame up to a curved horizon about 20% from the top; above the thin atmospheric glow line everything is fully transparent. Dark land and ocean, faint moonlit clouds, small clusters of warm orange city lights along a coastline and a river, mostly far apart. Calm, quiet, a little lonely.

## 今、始めること（昼と夜の境目、最初の光）

- `hj_planet`（透過） — The same planet seen from orbit across the day–night terminator: the left half is still night with faint city lights, the right half is in fresh morning sunlight with long shadows from towering clouds and mountain ranges. The curved horizon is about 30% from the top, with the thin atmosphere brightly lit near the right where the sun has just risen. Space above the atmosphere fully transparent.
- `hj_moon`（透過） — A small, rough, grey cratered moon, half lit by hard sunlight from the right, dark side to the left, seen fairly close. Place it at the lower left, about 45% of the frame height. Fully transparent background.

## 月面（動画の前半）

- `moon_surface` — Very low camera skimming just above the grey cratered surface of a small moon, looking toward its sharply curved horizon about 38% from the top of the frame. Hard sunlight from the front right, long black shadows, fine regolith texture, small craters and boulders in the foreground. The sky above the horizon is pure solid black (no stars, nothing else) so it can be masked.

## 30歳の私（昼の側の惑星）

- `vs_planet`（透過） — The same planet in full daylight seen from near its moon: a vast sunlit planet rising, its centre at about 64% from the left of the frame and well below the bottom edge. The upper limb is a complete smooth arc that stays fully inside the frame: there must be black space above the planet's highest point and to the right of the planet, so the planet only touches the bottom edge of the image. The arc's highest point is about 18% from the top of the frame. Deep blue oceans, white swirling cloud systems, green and ochre continents, a thin bright blue atmosphere at the limb, lit by hard sunlight from the upper right. The left third of the frame is empty space. Space fully transparent.
  （1 回目は惑星が右上の角で切れていて、動画で昇る途中に切れ目が見えたので、上の縁が画面内に収まる構図で作り直した）

## まとめ（引いて全体）

- `mt_planet`（透過） — The same planet seen from far away as a nearly full disc (gibbous, lit from the left), about 40% of the frame height, centred slightly above the middle, with its small grey moon a little to the lower right. Fully transparent background around them.

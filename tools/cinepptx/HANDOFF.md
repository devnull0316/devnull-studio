# 引き継ぎメモ

## 現状（2026-12-03）
- ブランチ: `claude/peaceful-hypatia-4lfp6y`（push 先のリモートは devnull0316/devnull-studio）
- 題材を「架空の鉄道」から宇宙に替えた（電車は現実感がないと言われた）。方向性は「夜の側から、昼の側へ」：
  架空の惑星を軌道写真風に、夜の側 → 昼と夜の境目に最初の光 → 月面すれすれを飛ぶ → 昼の惑星が昇る → 引いて全体
- 冒頭も派手にした：直ったスライドが紙のように傾いて遠ざかり、星になって、惑星の縁から日の出、白い光、題名
- テーマ：私の未来予想図 〜30歳の笑顔のために〜。構成：退屈なスライドが自分で直る → 開幕 → 現在の自分 → 今、始めること → 動画 → 30歳の私 → まとめ
- 完成品: `dist/cinematic_demo.pptx`（23 枚、27.6 MB、画像 14 枚と MP4 1 本を埋め込み、外部参照なし）
- Web 版: claude.ai の Artifact「私の未来予想図 Web版」https://claude.ai/artifact/7VE62BgDTo4euEtqUYfyan （作者だけが見られる。共有は claude.ai の画面から）

## 作り方
```
python demo/prep_assets.py            # demo/assets/raw/ の生成画像 → レイヤー画像とフレア（作り直した時だけ）
python demo/flyby_video.py build      # 動画（月面飛行 → 日の出 → 惑星が昇る、12 秒）
python demo/flyby_video.py build --at 1,4.8,7   # 動画の途中のコマだけ書き出して確かめる → build/check/fly/
python demo/build_demo.py build       # build/cinematic_demo.pptx と build/web/
python demo/check_web.py build        # Web 版の各スライドの最終状態 → build/check/sheet.jpg
python demo/check_web.py build --run  # Web 版を最初から最後まで流し、各スライドに入った時刻を出す
```
- 生成画像の元とプロンプト: `demo/assets/raw/`、`demo/assets/prompts.md`（Codex の画像生成）
- 場面ごとの層と奥行き: `demo/scenery.py`（星空 400、惑星 30、月 7〜9）。`camera.py` の `World.add_layer` で置く
- 動画とスライドは同じ `World` / `Cam` / `layout()` から描くので、動画の最後の絵 = スライド 21
- Web 版の Artifact を出し直す時は `build/web/` の index.html・deck.json・media/ を publish_files で replace

## 確認済み / 未確認
- 確認済み: .pptx の構造、Web プレイヤーでの通し再生（23 枚とも止まらない、動画後 12.1 秒で自動で進む）、
  切り替わりの途中の連写（画像の端が見えない、動画 → スライド 21 の段差なし、22→23 の円が重なる）
- **未確認: PowerPoint 実機での再生**。開発 PC に PowerPoint が無い。README の「実機検証チェックリスト」の表の右の列を埋める
- 気になる点: 場所が変わる所は画像の透明度を Morph で補間させている。PowerPoint が補間しなければ一瞬で替わる。
  その場合は消える側の層を透明度 0 にせず、次のスライドから外す（`build_demo.py` の `shot(..., alpha=0)` の所）

## 注意
- 層の画像は上下左右に余白（左右 160 px、上下 90 px）しかない。カメラを引く・横に振る量はこの範囲に収める。
  越えると画像の四角い端が見える（一度それで直した。着いた先のカメラは `build_demo.py` の各 `Cam(...)`）
- 22→23（昼の惑星 → まとめの惑星）は、2 枚の画像の惑星の円を測って（`VS_DISC`、`MT_DISC`）同じ位置・大きさで替わるカメラを逆算している。
  画像を作り直したら円を測り直す
- 惑星の画像は縁が画面内に収まる構図で作る（右上で切れていて、昇る途中に切れ目が見えたので vs_planet を作り直した）
- 無限ループのアニメーション（層のゆっくりした漂い）は自動で進むスライドには置かない。「直前の動作の後」の時間計算からは除外済み（anim.py `_sub_len`）
- Web プレイヤーを隠れたブラウザ枠で見るとタイマーが間引かれて遅れる。確認はヘッドレス Chromium（check_web.py）で
- Artifact は 1 ファイル 32 MiB まで。動画の粒子（grain）と crf を上げすぎるとサイズが増える

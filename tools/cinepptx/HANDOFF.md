# 引き継ぎメモ

## 現状（2026-12-03）
- ブランチ: `claude/peaceful-hypatia-4lfp6y`（push 先のリモートは devnull0316/devnull-studio）
- 「安っぽい」との指摘を受けて、生成画像の 2.5D 演出に作り直した。
  方向性は「夜明けの大陸を、一本の線路が貫く」（夜明け前 → 最初の光 → 朝 → 昼 を話の流れに重ねる）
- テーマ：私の未来予想図 〜30歳の笑顔のために〜。構成：退屈なスライドが自分で直る → 開幕 → 現在の自分 → 今、始めること → 動画 → 30歳の私 → まとめ
- 完成品: `dist/cinematic_demo.pptx`（24 枚、約 30 MB、画像 18 枚と MP4 1 本を埋め込み、外部参照なし）

## 作り方
```
python demo/prep_assets.py           # demo/assets/raw/ の生成画像 → レイヤー画像（作り直した時だけ）
python demo/train_video.py build     # 動画（トンネル → 白く飛ぶ → 大渓谷、10 秒）
python demo/build_demo.py build      # build/cinematic_demo.pptx と build/web/
python demo/check_web.py build       # Web 版の各スライドの最終状態 → build/check/sheet.jpg
python demo/check_web.py build --run # Web 版を最初から最後まで流し、各スライドに入った時刻を出す
```
- 生成画像の元とプロンプト: `demo/assets/raw/`、`demo/assets/prompts.md`（Codex の画像生成）
- 場所ごとの層（遠景・中景・近景）と奥行き: `demo/scenery.py`。`camera.py` の `World.add_layer` で奥行き別に置く
- 動画とスライドは同じ `World` / `Cam` / `layout()` から描くので、動画の最後の絵 = 次のスライド

## 確認済み / 未確認
- 確認済み: .pptx の構造（XML 整形式、外部参照 0、埋め込み、advTm）、Web プレイヤーでの通し再生（24 枚とも止まらない、動画後に自動で進む）、
  切り替わりの途中の連写（黒帯が黒のまま、動画 → スライド 22 の段差なし）
- **未確認: PowerPoint 実機での再生**。開発 PC に PowerPoint が無い。README の「実機検証チェックリスト」の表の右の列を埋める
- 気になる点: 場所が変わる所の溶け方に画像の透明度を Morph で補間させている。PowerPoint が補間しなければ一瞬で替わる。
  その場合は消える側の層を透明度 0 にせず、次のスライドから外す（`build_demo.py` の `shot(..., alpha=0)` の所）

## 注意
- 無限ループのアニメーション（層のゆっくりした漂い）は自動で進むスライドには置かない。「直前の動作の後」の時間計算からは除外済み（anim.py `_sub_len`）
- Web プレイヤーを隠れたブラウザ枠で見るとタイマーが間引かれて遅れる。確認はヘッドレス Chromium（check_web.py）で

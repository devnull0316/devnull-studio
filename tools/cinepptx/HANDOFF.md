# 引き継ぎメモ（クラウド → デスクトップ）

## 現状
- ブランチ: `claude/peaceful-hypatia-4lfp6y`
- 生成: `python demo/train_video.py build` → `python demo/build_demo.py build`
  → `build/cinematic_demo.pptx` と `build/web/`（Web プレイヤー用データ）
- Web 版: `player/index.html` を `build/web/` に置いて配信すると再生できる。
  claude.ai の Artifact として公開済み（https://claude.ai/artifact/7VE62BgDTo4euEtqUYfyan）
- テーマ: 架空の鉄道「みらい線」。路線図カメラ（Morph）→ 乗車動画 → 30歳駅 → まとめ

## ユーザーの最新フィードバック
- 「安っぽい。もっと壮大でいい」
- Codex の画像生成を使ってよい（デスクトップ側の Codex を使う想定）
- それ以前の要望: AI っぽいデザインは避ける／内容は当たり障りなく、具体名・年齢は出さない（架空でもよい）

## 次にやること（案）
1. **キービジュアルを画像生成で作る**（Codex の画像生成）
   - 路線図の代わりに、架空の街と線路を見下ろす壮大な空撮（夕方〜朝焼けではなく、澄んだ昼か夜明け前の青）
   - 同じ構図で、レイヤーを分けた画像（遠景の山・中景の街・近景の雲）を作り、
     `World` に奥行き別の picture オブジェクトとして置く → Morph で本物の視差が出る
   - 駅ごとのシーン画像（ホーム、トンネルの出口、30歳駅の広い景色）
2. **乗車動画を画像ベースにする**: 生成画像を `train_video.py` で多層パララックス（2.5D）として動かし、
   ズームとブラーで疾走感を出す。最後のフレームは次スライドの背景と一致させる（今と同じ方式）
3. 文字のデザインは駅名標のモチーフを残しつつ、大きく、余白を多く
4. 生成画像は `demo/assets/` に置き、`build_demo.py` から読む。.pptx は 1 ファイル完結のまま

## 注意
- PowerPoint 実機（Windows / iPad アプリ）での再生はまだ未確認。README の「実機検証チェックリスト」参照
- 無限ループのアニメーションは「直前の動作の後」のタイミング計算から除外済み（anim.py `_sub_len`）

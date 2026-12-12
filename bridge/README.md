# cc-bridge — ChatGPT / Dot から Claude Code と会話する

```
ChatGPT / Dot ──(MCP or REST)──▶ cc-bridge Worker ──▶ GitHub Issue に「@claude …」
                                                        │
                    返信を読む ◀── Issue のコメント ◀── Claude Code GitHub Action(.github/workflows/claude.yml)
```

- 依頼するとこのリポジトリに Issue(ラベル `cc-bridge`)が立ち、Claude Code が返信・ブランチ作成まで行います。
- 会話はすべて GitHub に残るので、あとから GitHub 上で直接 `@claude` と返信して続けることもできます。
- 返信は非同期です(通常 1〜数分)。

## ツール

| MCP ツール | REST | 内容 |
|---|---|---|
| `ask_claude_code` | `POST /api/ask` | 新しい会話を始めて依頼する |
| `reply_to_claude_code` | `POST /api/reply` | 既存の会話に追加指示する |
| `get_claude_code_conversation` | `POST /api/conversation` | 会話と状態(done / working / queued / not_started)を読む。`wait_seconds`(最大45)で返信待ち |
| `list_claude_code_conversations` | `POST /api/conversations` | 会話一覧 |

`sender`(例: `"Dot"`)を渡すと、GitHub 上に「Dot から cc-bridge 経由で送信」と署名されます。

## セットアップ

### 1. GitHub 側(Claude Code を動かす)

1. Claude GitHub App をこのリポジトリにインストール: https://github.com/apps/claude
2. リポジトリの Settings → Secrets and variables → Actions に **どちらか一方** を登録
   - `CLAUDE_CODE_OAUTH_TOKEN`:Claude のサブスクで動かす場合。ローカルで `claude setup-token` を実行して取得
   - `ANTHROPIC_API_KEY`:API 従量課金で動かす場合
3. 動作確認:適当な Issue を作り、本文に `@claude こんにちは` と書いて返信が来ればOK

### 2. GitHub トークン(Worker が Issue を書くため)

GitHub → Settings → Developer settings → Fine-grained tokens で作成:

- Repository access: `devnull0316/devnull-studio` のみ
- Permissions: **Issues: Read and write** / **Actions: Read-only** / Metadata: Read-only

### 3. Worker をデプロイ

```bash
cd bridge
```

```bash
npx wrangler secret put GITHUB_TOKEN
```

```bash
openssl rand -hex 32
```

↑で出た文字列を合言葉にします:

```bash
npx wrangler secret put BRIDGE_SECRET
```

```bash
npx wrangler deploy
```

デプロイ後の URL(例 `https://cc-bridge.<あなたのサブドメイン>.workers.dev`)を控えます。
`/` を開いて `{"ok":true}` が出れば稼働中です。

### 4a. ChatGPT に繋ぐ(MCP コネクタ)

1. ChatGPT の 設定 → アプリとコネクタ → 高度な設定 → **開発者モード** をオン
2. 「作成」(新しいコネクタ)で
   - MCP サーバー URL: `https://cc-bridge.<サブドメイン>.workers.dev/mcp/<BRIDGE_SECRET>`
   - 認証: **なし**(合言葉が URL に入っているため)
3. チャットでそのコネクタを有効にして「Claude Code に〇〇を頼んで」と話しかける

※ ChatGPT の画面名称はバージョンで変わることがあります。URL に合言葉が含まれるので、この URL は他人に共有しないでください。

### 4b. Dot に繋ぐ

Dot の作り方に合わせて選んでください。

**カスタム GPT として作っている場合(Actions)**

1. GPT の編集 → アクション → 「URL からインポート」に `https://cc-bridge.<サブドメイン>.workers.dev/openapi.json`
2. 認証: API キー / **Bearer** / 値に `BRIDGE_SECRET`

**OpenAI API(Responses API)で作っている場合(リモート MCP)**

```js
const res = await openai.responses.create({
  model: "gpt-5",
  tools: [{
    type: "mcp",
    server_label: "claude_code",
    server_url: "https://cc-bridge.<サブドメイン>.workers.dev/mcp",
    headers: { Authorization: `Bearer ${process.env.BRIDGE_SECRET}` },
    require_approval: "never",
  }],
  input: "Claude Code に README の誤字を直すよう頼んで。sender は Dot で。",
});
```

**それ以外(自作ボット等)**:REST を直接叩けます。

```bash
curl -X POST https://cc-bridge.<サブドメイン>.workers.dev/api/ask -H "Authorization: Bearer $BRIDGE_SECRET" -H "Content-Type: application/json" -d '{"message":"READMEの誤字を直して","sender":"Dot"}'
```

## セキュリティ

- 合言葉(`BRIDGE_SECRET`)を知っている人は誰でも Claude Code に作業させられます(= API 利用料やサブスク枠を消費)。漏れたら `wrangler secret put BRIDGE_SECRET` で入れ替えてください。
- 16 文字未満の合言葉や未設定の場合は全リクエストを拒否します。
- Claude Code はブランチを作るだけで、main へのマージは人間が行います。
- Issue は公開リポジトリなら誰でも読めます。秘密情報を依頼文に書かないでください。

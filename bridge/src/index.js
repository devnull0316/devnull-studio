// cc-bridge — ChatGPT / Dot などの外部AIから Claude Code と会話するための橋渡し Worker
//
// 仕組み:
//   外部AI ──(MCP or REST)──▶ この Worker ──(GitHub API)──▶ Issue / コメントに「@claude …」を投稿
//   ──▶ .github/workflows/claude.yml(Claude Code GitHub Action)が起動して返信・ブランチ作成
//   ──▶ 外部AIが会話を読み出して返事を受け取る
//
// エンドポイント:
//   POST /mcp/<BRIDGE_SECRET>        MCP (Streamable HTTP, stateless JSON)。ChatGPT のカスタムコネクタ用
//   POST /mcp  + Authorization: Bearer <BRIDGE_SECRET>   同上(OpenAI Responses API など、ヘッダを付けられるクライアント用)
//   /api/*   + Authorization: Bearer <BRIDGE_SECRET>     REST。カスタムGPTの Actions 用
//   GET  /openapi.json                REST の OpenAPI スキーマ(認証不要)
//   GET  /                            ヘルスチェック
//
// 必要な環境変数(wrangler secret / vars):
//   BRIDGE_SECRET  外部AIに渡す合言葉(長いランダム文字列)
//   GITHUB_TOKEN   fine-grained PAT(対象リポジトリの Issues: Read & write / Actions: Read / Metadata: Read)
//   GITHUB_REPO    "owner/repo"(wrangler.jsonc の vars に記載)

const SERVER_NAME = 'cc-bridge';
const SERVER_VERSION = '1.0.0';
const SUPPORTED_PROTOCOLS = ['2025-06-18', '2025-03-26', '2024-11-05'];
const LABEL = 'cc-bridge';
const TRIGGER = '@claude';
const WORKFLOW_FILE = 'claude.yml';
const MAX_WAIT_SECONDS = 45;
const POLL_INTERVAL_MS = 5000;
const MAX_BODY_CHARS = 12000;

// ───────────────────────── GitHub ─────────────────────────

class GitHub {
  constructor(env) {
    if (!env.GITHUB_TOKEN) throw new UserError('サーバ設定エラー: GITHUB_TOKEN が未設定です');
    if (!/^[\w.-]+\/[\w.-]+$/.test(env.GITHUB_REPO || '')) {
      throw new UserError('サーバ設定エラー: GITHUB_REPO は "owner/repo" 形式で設定してください');
    }
    this.token = env.GITHUB_TOKEN;
    this.repo = env.GITHUB_REPO;
  }

  async req(method, path, body) {
    const res = await fetch(`https://api.github.com/repos/${this.repo}${path}`, {
      method,
      headers: {
        Authorization: `Bearer ${this.token}`,
        Accept: 'application/vnd.github+json',
        'X-GitHub-Api-Version': '2022-11-28',
        'User-Agent': SERVER_NAME,
        ...(body ? { 'Content-Type': 'application/json' } : {}),
      },
      body: body ? JSON.stringify(body) : undefined,
    });
    if (!res.ok) {
      const text = await res.text().catch(() => '');
      throw new UserError(`GitHub API ${method} ${path} が失敗しました (${res.status}): ${text.slice(0, 300)}`);
    }
    return res.status === 204 ? null : res.json();
  }

  createIssue(title, body) {
    return this.req('POST', '/issues', { title, body, labels: [LABEL] });
  }
  getIssue(n) {
    return this.req('GET', `/issues/${n}`);
  }
  async listComments(n) {
    const out = [];
    for (let page = 1; page <= 5; page++) {
      const batch = await this.req('GET', `/issues/${n}/comments?per_page=100&page=${page}`);
      out.push(...batch);
      if (batch.length < 100) break;
    }
    return out;
  }
  comment(n, body) {
    return this.req('POST', `/issues/${n}/comments`, { body });
  }
  listIssues(state) {
    return this.req('GET', `/issues?labels=${LABEL}&state=${state}&per_page=20&sort=updated`);
  }
  async activeRuns() {
    // ワークフローが無い/Actions権限が無い場合でも会話の読み出しは続けたいので失敗は握りつぶす
    try {
      const [q, p] = await Promise.all([
        this.req('GET', `/actions/workflows/${WORKFLOW_FILE}/runs?status=queued&per_page=20`),
        this.req('GET', `/actions/workflows/${WORKFLOW_FILE}/runs?status=in_progress&per_page=20`),
      ]);
      return [...(q.workflow_runs || []), ...(p.workflow_runs || [])];
    } catch {
      return null;
    }
  }
}

// ───────────────────────── 会話ロジック ─────────────────────────

class UserError extends Error {}

const isBot = (user) => !!user && (user.type === 'Bot' || /\[bot\]$/.test(user.login || ''));

function cleanBody(s) {
  return (s || '')
    .replace(/<img[^>]*>/gi, '') // claude-code-action のスピナー画像など
    .replace(/<!--[\s\S]*?-->/g, '')
    .trim();
}

function clip(s, n = MAX_BODY_CHARS) {
  return s.length > n ? `${s.slice(0, n)}\n…(以下 ${s.length - n} 文字省略。全文は GitHub で確認)` : s;
}

function signature(sender) {
  const name = String(sender || 'ChatGPT').replace(/[^\p{L}\p{N} ._-]/gu, '').slice(0, 40) || 'ChatGPT';
  return `\n\n<sub>— ${name} から cc-bridge 経由で送信</sub>`;
}

function requireText(v, field, max = 20000) {
  if (typeof v !== 'string' || !v.trim()) throw new UserError(`${field} を指定してください`);
  if (v.length > max) throw new UserError(`${field} が長すぎます(最大 ${max} 文字)`);
  return v.trim();
}

function requireIssueNumber(v) {
  const n = Number(v);
  if (!Number.isInteger(n) || n <= 0) throw new UserError('issue_number には正の整数を指定してください');
  return n;
}

// 最新の人間の発言以降に Claude(bot)の返信があるかで状態を判定する
function judgeStatus(issue, comments, runs) {
  const human = [{ at: issue.created_at }, ...comments.filter((c) => !isBot(c.user)).map((c) => ({ at: c.created_at }))];
  const lastHumanAt = human[human.length - 1].at;
  const botAfter = comments.filter((c) => isBot(c.user) && c.created_at >= lastHumanAt);
  const latestBot = botAfter[botAfter.length - 1];
  if (latestBot) {
    const b = latestBot.body || '';
    if (/Claude (finished|encountered an error)/i.test(b)) return 'done';
    if (/is working/i.test(b)) return 'working';
    return 'done';
  }
  if (runs === null) return 'unknown';
  if (runs.some((r) => r.created_at >= lastHumanAt)) return 'queued';
  return 'not_started';
}

const STATUS_HINT = {
  done: 'Claude Code の返信が届いています。',
  working: 'Claude Code が作業中です。少し待ってから再度読み出してください(wait_seconds を指定すると待機できます)。',
  queued: 'GitHub Actions のジョブが起動待ち/起動中です。少し待ってから再度読み出してください。',
  not_started: 'まだ Claude Code のジョブが見当たりません。数十秒待っても変わらなければ、ワークフロー(.github/workflows/claude.yml)やシークレット設定を確認してください。',
  unknown: 'まだ返信はありません。少し待ってから再度読み出してください。',
};

function formatConversation(issue, comments, status) {
  const lines = [
    `# Issue #${issue.number}: ${issue.title}`,
    `URL: ${issue.html_url}`,
    `状態: ${status} — ${STATUS_HINT[status]}`,
    '',
    `## [依頼] ${issue.user?.login} (${issue.created_at})`,
    clip(cleanBody(issue.body)),
  ];
  for (const c of comments) {
    const who = isBot(c.user) ? `Claude Code (${c.user.login})` : c.user?.login;
    lines.push('', `## ${who} (${c.created_at})`, clip(cleanBody(c.body)));
  }
  return lines.join('\n');
}

async function readConversation(gh, n, waitSeconds = 0) {
  const deadline = Date.now() + Math.min(Math.max(Number(waitSeconds) || 0, 0), MAX_WAIT_SECONDS) * 1000;
  for (;;) {
    const [issue, comments, runs] = await Promise.all([gh.getIssue(n), gh.listComments(n), gh.activeRuns()]);
    if (issue.pull_request) throw new UserError(`#${n} は Issue ではなく Pull Request です`);
    const status = judgeStatus(issue, comments, runs);
    if (status === 'done' || Date.now() + POLL_INTERVAL_MS > deadline) {
      return {
        text: formatConversation(issue, comments, status),
        data: {
          issue_number: issue.number,
          url: issue.html_url,
          title: issue.title,
          state: issue.state,
          status,
          messages: [
            { author: issue.user?.login, is_claude: false, created_at: issue.created_at, body: clip(cleanBody(issue.body)) },
            ...comments.map((c) => ({
              author: c.user?.login,
              is_claude: isBot(c.user),
              created_at: c.created_at,
              body: clip(cleanBody(c.body)),
            })),
          ],
        },
      };
    }
    await new Promise((r) => setTimeout(r, POLL_INTERVAL_MS));
  }
}

const actions = {
  async ask(gh, args) {
    const message = requireText(args.message, 'message');
    const title = (typeof args.title === 'string' && args.title.trim()) || message.split('\n')[0].slice(0, 70);
    const body = `${TRIGGER} ${message}${signature(args.sender)}`;
    const issue = await gh.createIssue(`[cc-bridge] ${title}`.slice(0, 200), body);
    return {
      text:
        `Claude Code に依頼しました: Issue #${issue.number}\n${issue.html_url}\n` +
        `返信には通常 1〜数分かかります。get_claude_code_conversation(issue_number=${issue.number}, wait_seconds=45)で結果を確認してください。`,
      data: { issue_number: issue.number, url: issue.html_url },
    };
  },

  async reply(gh, args) {
    const n = requireIssueNumber(args.issue_number);
    const message = requireText(args.message, 'message');
    const c = await gh.comment(n, `${TRIGGER} ${message}${signature(args.sender)}`);
    return {
      text: `Issue #${n} に追加の指示を送りました: ${c.html_url}\nget_claude_code_conversation で返信を確認してください。`,
      data: { issue_number: n, url: c.html_url },
    };
  },

  async get(gh, args) {
    return readConversation(gh, requireIssueNumber(args.issue_number), args.wait_seconds);
  },

  async list(gh, args) {
    const state = ['open', 'closed', 'all'].includes(args.state) ? args.state : 'open';
    const issues = (await gh.listIssues(state)).filter((i) => !i.pull_request);
    const items = issues.map((i) => ({
      issue_number: i.number,
      title: i.title,
      state: i.state,
      comments: i.comments,
      updated_at: i.updated_at,
      url: i.html_url,
    }));
    const text = items.length
      ? items.map((i) => `#${i.issue_number} [${i.state}] ${i.title}(コメント${i.comments}件, 更新 ${i.updated_at})`).join('\n')
      : '該当する会話はありません。';
    return { text, data: { conversations: items } };
  },
};

// ───────────────────────── MCP ─────────────────────────

const SENDER_PROP = {
  type: 'string',
  description: '送信者名(例: "ChatGPT", "Dot")。GitHub上の署名に使われます。省略時は "ChatGPT"。',
};

const TOOLS = [
  {
    name: 'ask_claude_code',
    action: 'ask',
    title: 'Claude Code に新しく依頼する',
    description:
      'Claude Code(リポジトリを直接読み書きできるコーディングエージェント)に新しい会話を始めて依頼を送ります。' +
      'コードの調査・修正・ブランチ作成などを頼めます。返信は非同期(通常1〜数分)なので、返り値の issue_number を使って get_claude_code_conversation で結果を取得してください。',
    inputSchema: {
      type: 'object',
      properties: {
        message: { type: 'string', description: 'Claude Code への依頼内容。具体的に書くほど良い結果になります。' },
        title: { type: 'string', description: '会話のタイトル(省略時は message の1行目)。' },
        sender: SENDER_PROP,
      },
      required: ['message'],
    },
    annotations: { readOnlyHint: false, destructiveHint: false, idempotentHint: false, openWorldHint: true },
  },
  {
    name: 'reply_to_claude_code',
    action: 'reply',
    title: 'Claude Code に返信・追加指示する',
    description: '既存の会話(issue_number)に追加の指示や質問を送ります。Claude Code は会話の流れを読んで続きを行います。',
    inputSchema: {
      type: 'object',
      properties: {
        issue_number: { type: 'integer', description: '会話の Issue 番号' },
        message: { type: 'string', description: '追加の指示・質問' },
        sender: SENDER_PROP,
      },
      required: ['issue_number', 'message'],
    },
    annotations: { readOnlyHint: false, destructiveHint: false, idempotentHint: false, openWorldHint: true },
  },
  {
    name: 'get_claude_code_conversation',
    action: 'get',
    title: 'Claude Code との会話を読む',
    description:
      '会話の全履歴と状態(done / working / queued / not_started)を返します。' +
      `wait_seconds(最大${MAX_WAIT_SECONDS})を指定すると、その間 Claude Code の返信を待ってから返します。状態が done でなければ、もう一度呼んでください。`,
    inputSchema: {
      type: 'object',
      properties: {
        issue_number: { type: 'integer', description: '会話の Issue 番号' },
        wait_seconds: { type: 'integer', minimum: 0, maximum: MAX_WAIT_SECONDS, description: '返信を待つ最大秒数(既定 0)' },
      },
      required: ['issue_number'],
    },
    annotations: { readOnlyHint: true, openWorldHint: true },
  },
  {
    name: 'list_claude_code_conversations',
    action: 'list',
    title: 'Claude Code との会話一覧',
    description: 'cc-bridge 経由で始めた会話の一覧を返します(最新20件)。',
    inputSchema: {
      type: 'object',
      properties: { state: { type: 'string', enum: ['open', 'closed', 'all'], description: '既定 open' } },
    },
    annotations: { readOnlyHint: true, openWorldHint: true },
  },
];

const INSTRUCTIONS =
  'このサーバは Claude Code(GitHub リポジトリ上で動くコーディングエージェント)との会話窓口です。' +
  'ask_claude_code で依頼 → get_claude_code_conversation(wait_seconds=45)で返信を待つ → 必要なら reply_to_claude_code で続きを指示、の流れで使ってください。' +
  '返信は非同期です。状態が done になるまで get_claude_code_conversation を繰り返し呼んでください。';

const rpcResult = (id, result) => ({ jsonrpc: '2.0', id, result });
const rpcError = (id, code, message) => ({ jsonrpc: '2.0', id: id ?? null, error: { code, message } });

async function handleRpc(msg, env) {
  if (!msg || msg.jsonrpc !== '2.0' || typeof msg.method !== 'string') {
    return rpcError(msg?.id, -32600, 'Invalid Request');
  }
  const isNotification = msg.id === undefined || msg.id === null;
  const { id, method, params = {} } = msg;

  if (isNotification) return null; // notifications/initialized など。応答不要

  switch (method) {
    case 'initialize': {
      const requested = params.protocolVersion;
      return rpcResult(id, {
        protocolVersion: SUPPORTED_PROTOCOLS.includes(requested) ? requested : SUPPORTED_PROTOCOLS[0],
        capabilities: { tools: { listChanged: false } },
        serverInfo: { name: SERVER_NAME, title: 'Claude Code Bridge', version: SERVER_VERSION },
        instructions: INSTRUCTIONS,
      });
    }
    case 'ping':
      return rpcResult(id, {});
    case 'tools/list':
      return rpcResult(id, { tools: TOOLS.map(({ action, ...t }) => t) });
    case 'tools/call': {
      const tool = TOOLS.find((t) => t.name === params.name);
      if (!tool) return rpcError(id, -32602, `Unknown tool: ${params.name}`);
      try {
        const out = await actions[tool.action](new GitHub(env), params.arguments || {});
        return rpcResult(id, { content: [{ type: 'text', text: out.text }], structuredContent: out.data, isError: false });
      } catch (e) {
        const text = e instanceof UserError ? e.message : `内部エラー: ${e?.message || e}`;
        return rpcResult(id, { content: [{ type: 'text', text }], isError: true });
      }
    }
    case 'resources/list':
      return rpcResult(id, { resources: [] });
    case 'prompts/list':
      return rpcResult(id, { prompts: [] });
    default:
      return rpcError(id, -32601, `Method not found: ${method}`);
  }
}

async function handleMcp(request, env) {
  if (request.method !== 'POST') {
    // このサーバはステートレスでサーバ発のSSEストリームを提供しない
    return new Response('Method Not Allowed', { status: 405, headers: { Allow: 'POST' } });
  }
  let payload;
  try {
    payload = await request.json();
  } catch {
    return json(rpcError(null, -32700, 'Parse error'), 400);
  }
  if (Array.isArray(payload)) {
    const out = (await Promise.all(payload.map((m) => handleRpc(m, env)))).filter(Boolean);
    return out.length ? json(out) : new Response(null, { status: 202 });
  }
  const out = await handleRpc(payload, env);
  return out ? json(out) : new Response(null, { status: 202 });
}

// ───────────────────────── REST (カスタムGPT Actions 用) ─────────────────────────

async function handleApi(request, env, path) {
  const routes = {
    'POST /api/ask': 'ask',
    'POST /api/reply': 'reply',
    'POST /api/conversation': 'get',
    'POST /api/conversations': 'list',
  };
  const action = routes[`${request.method} ${path}`];
  if (!action) return json({ error: 'Not Found' }, 404);
  let args = {};
  try {
    args = await request.json();
  } catch {
    /* 空ボディは {} として扱う */
  }
  try {
    const out = await actions[action](new GitHub(env), args || {});
    return json({ message: out.text, ...out.data });
  } catch (e) {
    const status = e instanceof UserError ? 400 : 500;
    return json({ error: e instanceof UserError ? e.message : `内部エラー: ${e?.message || e}` }, status);
  }
}

function openApiSpec(origin) {
  const body = (props, required) => ({
    required: true,
    content: { 'application/json': { schema: { type: 'object', properties: props, required } } },
  });
  const ok = { 200: { description: 'OK', content: { 'application/json': { schema: { type: 'object' } } } } };
  const props = Object.fromEntries(TOOLS.map((t) => [t.action, t.inputSchema.properties]));
  return {
    openapi: '3.1.0',
    info: { title: 'Claude Code Bridge', version: SERVER_VERSION, description: INSTRUCTIONS },
    servers: [{ url: origin }],
    components: { securitySchemes: { bearer: { type: 'http', scheme: 'bearer' } } },
    security: [{ bearer: [] }],
    paths: {
      '/api/ask': { post: { operationId: 'askClaudeCode', summary: TOOLS[0].description, requestBody: body(props.ask, ['message']), responses: ok } },
      '/api/reply': { post: { operationId: 'replyToClaudeCode', summary: TOOLS[1].description, requestBody: body(props.reply, ['issue_number', 'message']), responses: ok } },
      '/api/conversation': { post: { operationId: 'getClaudeCodeConversation', summary: TOOLS[2].description, requestBody: body(props.get, ['issue_number']), responses: ok } },
      '/api/conversations': { post: { operationId: 'listClaudeCodeConversations', summary: TOOLS[3].description, requestBody: body(props.list, []), responses: ok } },
    },
  };
}

// ───────────────────────── 入口 ─────────────────────────

function json(obj, status = 200) {
  return new Response(JSON.stringify(obj), {
    status,
    headers: { 'Content-Type': 'application/json; charset=utf-8', 'Access-Control-Allow-Origin': '*' },
  });
}

// タイミング攻撃を避けた比較
function safeEqual(a, b) {
  const enc = new TextEncoder();
  const x = enc.encode(String(a));
  const y = enc.encode(String(b));
  let diff = x.length ^ y.length;
  for (let i = 0; i < Math.max(x.length, y.length); i++) diff |= (x[i] ?? 0) ^ (y[i] ?? 0);
  return diff === 0;
}

function authorized(request, env, pathSecret) {
  const secret = env.BRIDGE_SECRET;
  if (!secret || secret.length < 16) return false; // 未設定・弱すぎる合言葉では常に拒否
  if (pathSecret !== undefined) return safeEqual(pathSecret, secret);
  const m = /^Bearer\s+(.+)$/i.exec(request.headers.get('Authorization') || '');
  return !!m && safeEqual(m[1].trim(), secret);
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const path = url.pathname.replace(/\/+$/, '') || '/';

    if (request.method === 'OPTIONS') {
      return new Response(null, {
        status: 204,
        headers: {
          'Access-Control-Allow-Origin': '*',
          'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
          'Access-Control-Allow-Headers': 'Authorization, Content-Type, Mcp-Session-Id, Mcp-Protocol-Version',
        },
      });
    }
    if (path === '/') return json({ name: SERVER_NAME, version: SERVER_VERSION, ok: true });
    if (path === '/openapi.json') return json(openApiSpec(url.origin));

    const mcp = /^\/mcp(?:\/([^/]+))?$/.exec(path);
    if (mcp) {
      if (!authorized(request, env, mcp[1] === undefined ? undefined : decodeURIComponent(mcp[1]))) {
        return json({ error: 'Unauthorized' }, 401);
      }
      return handleMcp(request, env);
    }
    if (path.startsWith('/api/')) {
      if (!authorized(request, env)) return json({ error: 'Unauthorized' }, 401);
      return handleApi(request, env, path);
    }
    return json({ error: 'Not Found' }, 404);
  },
};

// テスト用
export { judgeStatus, handleRpc, TOOLS };

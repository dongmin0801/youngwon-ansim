// node --test frontend/tests  (Node 18+)
const test = require("node:test");
const assert = require("node:assert");
const { createApi, esc } = require("../api.js");

function fakeFetch(handler) {
  const calls = [];
  const f = async (url, opts = {}) => {
    calls.push({ url, opts });
    const { status = 200, body = {} } = handler(url, opts);
    return { ok: status < 400, status, json: async () => body };
  };
  f.calls = calls;
  return f;
}

test("recommend posts concerns and free text as JSON", async () => {
  const f = fakeFetch(() => ({ body: { mode: "normal" } }));
  const api = createApi("http://x", f);
  await api.recommend("sid", ["identity"], "링크 눌렀어요", "KB국민은행");
  assert.equal(f.calls[0].url, "http://x/api/recommend");
  assert.equal(f.calls[0].opts.method, "POST");
  assert.deepEqual(JSON.parse(f.calls[0].opts.body), {
    session_id: "sid", concern_ids: ["identity"], free_text: "링크 눌렀어요", bank: "KB국민은행",
  });
});

test("guide encodes the bank name in the query", async () => {
  const f = fakeFetch(() => ({ body: {} }));
  await createApi("http://x", f).guide("loan_block", "KB국민은행");
  assert.equal(f.calls[0].url, "http://x/api/services/loan_block/guide?bank=" + encodeURIComponent("KB국민은행"));
});

test("checkAnswer sends booleans", async () => {
  const f = fakeFetch(() => ({ body: { found: false } }));
  await createApi("http://x", f).checkAnswer("sid", "account_lookup", { unknown_account: false });
  assert.deepEqual(JSON.parse(f.calls[0].opts.body).answers, { unknown_account: false });
});

test("error responses throw with the server's Korean message", async () => {
  const f = fakeFetch(() => ({ status: 400, body: { detail: "사진이 너무 커요." } }));
  await assert.rejects(createApi("http://x", f).summary("sid"), /사진이 너무 커요/);
});

test("network failure throws a friendly message", async () => {
  const api = createApi("http://x", async () => { throw new TypeError("Failed to fetch"); });
  await assert.rejects(api.concerns(), /서버에 연결할 수 없어요/);
});

test("esc escapes all HTML-significant characters including single quotes", () => {
  assert.equal(esc(`<a href='x'>"&"</a>`), "&lt;a href=&#39;x&#39;&gt;&quot;&amp;&quot;&lt;/a&gt;");
  assert.equal(esc(null), "");
});

test("upload helpers send multipart form data", async () => {
  const f = fakeFetch(() => ({ body: {} }));
  const api = createApi("http://x", f);
  const blob = new Blob(["x"], { type: "image/png" });
  await api.screenshot("sid", "loan_block", "KB국민은행", blob, "kb_step3.png");
  const form = f.calls[0].opts.body;
  assert.ok(form instanceof FormData);
  assert.equal(form.get("bank"), "KB국민은행");
  assert.equal(form.get("file").name, "kb_step3.png");
});

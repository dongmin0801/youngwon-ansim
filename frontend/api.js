/* 안심길잡이 백엔드 API 호출 모음.
 * 브라우저에서는 window.AnsimAPI, Node 테스트에서는 require("./api.js")로 쓴다.
 * 서버 주소: 페이지 주소에 ?api=http://... 를 붙이거나, 기본값 http://localhost:8000 */
(function (root) {
  const esc = (s) =>
    String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

  function createApi(base, fetchImpl) {
    const f = fetchImpl || ((...a) => fetch(...a));

    async function call(path, opts = {}) {
      let res;
      try {
        res = await f(base + path, opts);
      } catch (e) {
        throw new Error("서버에 연결할 수 없어요. 백엔드가 켜져 있는지 확인해 주세요.");
      }
      let body = {};
      try { body = await res.json(); } catch (e) { /* 빈 응답 */ }
      if (!res.ok) {
        const d = body && body.detail;
        throw new Error(typeof d === "string" ? d : "요청을 처리하지 못했어요. 잠시 후 다시 시도해 주세요.");
      }
      return body;
    }
    const json = (method, path, data) =>
      call(path, { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) });
    const upload = (path, fields, file, filename) => {
      const form = new FormData();
      Object.entries(fields).forEach(([k, v]) => form.append(k, v));
      form.append("file", file, filename || file.name || "upload.png");
      return call(path, { method: "POST", body: form });
    };

    return {
      session: () => json("POST", "/api/session", {}),
      concerns: () => call("/api/concerns"),
      recommend: (sid, concernIds, freeText, bank) =>
        json("POST", "/api/recommend", { session_id: sid, concern_ids: concernIds, free_text: freeText || null, bank: bank || null }),
      services: () => call("/api/services"),
      service: (id) => call(`/api/services/${encodeURIComponent(id)}`),
      guide: (id, bank) => call(`/api/services/${encodeURIComponent(id)}/guide?bank=${encodeURIComponent(bank)}`),
      checkInfo: (id) => call(`/api/check/${encodeURIComponent(id)}`),
      checkAnswer: (sid, id, answers) => json("POST", "/api/check/answer", { session_id: sid, service_id: id, answers }),
      interpret: (sid, id, file, filename) => upload("/api/check/interpret", { session_id: sid, service_id: id }, file, filename),
      screenshot: (sid, id, bank, file, filename) =>
        upload("/api/screenshot", { session_id: sid, service_id: id, bank }, file, filename),
      chat: (sid, message, serviceId) =>
        json("POST", "/api/chat", { session_id: sid, message, service_id: serviceId || null }),
      progress: (sid, id, status) => json("PATCH", "/api/progress", { session_id: sid, service_id: id, status }),
      summary: (sid) => call(`/api/summary?session_id=${encodeURIComponent(sid)}`),
      emergency: () => call("/api/emergency"),
    };
  }

  const exported = { createApi, esc };
  if (typeof module !== "undefined" && module.exports) module.exports = exported;
  else root.AnsimAPI = exported;
})(typeof window !== "undefined" ? window : globalThis);

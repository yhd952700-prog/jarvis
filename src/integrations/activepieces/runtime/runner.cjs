"use strict";
/* JARVIS Activepieces POC runner: executes the official
 * @activepieces/piece-http send_request action (locked 0.13.8).
 * Input: one JSON object on stdin {method,url,headers,queryParams,body}.
 * Output: one JSON line on stdout {ok,piece,pieceVersion,result|error}.
 * Auth is hard-wired to NONE: no cloud-oauth2 piece, no credentials,
 * no telemetry endpoints are loaded by this bundle. */
const fs = require("fs");
const path = require("path");

function emit(obj) { process.stdout.write(JSON.stringify(obj) + "\n"); }

async function main() {
  const pkgPath = path.join(__dirname, "node_modules", "@activepieces",
    "piece-http", "package.json");
  const pkg = JSON.parse(fs.readFileSync(pkgPath, "utf8"));
  if (pkg.name !== "@activepieces/piece-http" || pkg.version !== "0.13.8") {
    emit({ ok: false, error: "piece version lock violated: " +
      pkg.name + "@" + pkg.version });
    process.exit(2);
  }
  const input = JSON.parse(fs.readFileSync(0, "utf8"));
  const { http } = require("@activepieces/piece-http");
  const action = http.actions().send_request;
  if (!action || typeof action.run !== "function") {
    emit({ ok: false, error: "send_request action missing" });
    process.exit(2);
  }
  const hasBody = input.body !== undefined && input.body !== null;
  const result = await action.run({
    propsValue: {
      method: input.method,
      url: input.url,
      headers: input.headers || {},
      queryParams: input.queryParams || {},
      authType: "NONE",
      authFields: {},
      body_type: hasBody ? "json" : "none",
      body: hasBody ? { data: input.body } : {},
      response_is_binary: false,
      use_proxy: false,
      proxy_settings: {},
      timeout: input.timeoutSeconds || 10,
      followRedirects: false,
      failureMode: "continue_all",
    },
  });
  emit({ ok: true, piece: pkg.name, pieceVersion: pkg.version, result });
}

main().catch((err) => {
  emit({ ok: false, error: String((err && err.message) || err) });
  process.exit(1);
});

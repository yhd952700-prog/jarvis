// 2. Proof generation & validation
export async function createDPoPProof({ privateKey, publicKey, htm, htu, nonce, accessToken, authCode, jti }) // -> signed JWT string
export async function verifyDPoPProof(dpopProofJwt) // -> { isValid: boolean, header, payload, error }
export function sanitizeHTU(htu) // -> URL stripped of query and hash: const u = new URL(htu); return `${u.origin}${u.pathname}`;

// 3. Cryptographic & encoding utilities
export function base64UrlEncode(buffer) // -> Uint8Array/ArrayBuffer to base64url string without '=' padding
export function base64UrlDecode(str) // -> base64url string to Uint8Array/Buffer
export function stringToBase64Url(str) // -> UTF-8 string to base64url
export function base64UrlToString(str) // -> base64url to UTF-8 string
export function generateRandomString(byteLength = 32) // -> cryptographic random base64url string
export async function calculateATH(accessToken) // -> base64url(sha256(accessToken)) per RFC 9449 Sec 6.1
export async function calculateAuthCodeJti(code) // -> base64url(sha256(code))
export async function generatePKCE() // -> { codeVerifier (>=43 chars), codeChallenge, codeChallengeMethod: 'S256' }
```

## 3. Token Endpoint & Resource Request Workflow

When integrating with Google's OAuth 2.0 platform:

1.  **Token Endpoint Requests (`oauth2.googleapis.com/token`):**
    -   Attach the DPoP Proof JWT in the `DPoP` HTTP header:
        `` `DPoP: ${proofJwt}` `` when making `POST` requests for code exchange
        (`grant_type=authorization_code`) and token refresh
        (`grant_type=refresh_token`).
2.  **Resource API Requests:**
    -   Google's token endpoint returns `"token_type": "Bearer"`. Downstream
        requests to Google APIs (e.g. Calendar, Drive, Gmail) use standard
        `` `Authorization: Bearer ${accessToken}` `` headers without DPoP
        headers.
3.  **Single-Retry Nonce Challenge Loop & Workflow Isolation:**
    -   If Google's token endpoint returns HTTP `400 Bad Request` with
        `error: "use_dpop_nonce"` and a `"DPoP-Nonce"` response header:
        -   **Workflow Isolation:** Google's authorization server enforces
            workflow isolation between authorization code exchange and token
            refresh, returning an HTTP `400 use_dpop_nonce` challenge to
            establish a fresh nonce namespace. This is standard RFC-compliant
            protocol behavior, not a server failure.
        -   Cache the fresh nonce in client state (`this.dpopNonce`).
        -   Immediately synthesize a new DPoP Proof JWT incorporating the
            updated `nonce` claim and a fresh `jti`.
        -   Replay the failed token request **exactly once**. If the retried
            request fails, terminate immediately with an error to prevent
            infinite recursion.

## 4. Concise Agent Egress Protocol

When prompted to synthesize or output code deliverables under this skill,
prioritize returning clean, directly importable code blocks without redundant
conversational preambles or repetitive filler. For conceptual or architectural
inquiries, provide standard direct answers.

## 5. References & Supporting Documentation

### Developer Documentation (Google for Developers)
-   [DPoP Adoption Guide](https://developers.google.com/identity/protocols/oauth2/resources/dpop-adoption) —
    Official Google Identity guide for implementing DPoP across authorization
    code exchange and token refresh.
-   [Using OAuth 2.0 for Web Server Applications](https://developers.google.com/identity/protocols/oauth2/web-server#offline) —
    Offline access, refresh tokens, and server-side authorization flows.
-   [OAuth 2.0 Best Practices: Sender-Constrain Tokens](https://developers.google.com/identity/protocols/oauth2/resources/best-practices#sender-constrain-tokens) —
    Recommendations for token storage, rotation, and sender-constraining.

### Developer Knowledge MCP Server
-   Agents equipped with Model Context Protocol (`MCP`) can query real-time
    Google Developer documentation using the
    [Google Developer Knowledge MCP Server](https://developers.google.com/knowledge/mcp)
    `developer_knowledge:search_documents` and
    `developer_knowledge:get_documents`.

### Standards & RFC Specifications
-   [RFC 9449: OAuth 2.0 Demonstrating Proof-of-Possession (DPoP)](https://datatracker.ietf.org/doc/html/rfc9449)
-   [RFC 7519: JSON Web Token (JWT)](https://datatracker.ietf.org/doc/html/rfc7519)
-   [RFC 7636: Proof Key for Code Exchange by OAuth Public Clients (PKCE)](https://datatracker.ietf.org/doc/html/rfc7636)

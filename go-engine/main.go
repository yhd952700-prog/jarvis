// JARVIS Go engine: stateless judgement sidecar (Hughes 2026-12-19:
// add every engine that can be added from mature open source).
//
// Go standard library only (BSD-3-Clause). Single ledger stays in
// Python/SQLite: this process writes no state, stores nothing, and
// rejects state-write methods, cross-Space envelopes, and any
// plaintext credential field (credentials travel by vault reference
// only, never into an engine process).
package main

import (
	"bufio"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"runtime"
	"strings"
)

const protocolVersion = 1

type request struct {
	ID      json.RawMessage            `json:"id"`
	Method  string                     `json:"method"`
	SpaceID string                     `json:"space_id"`
	Params  map[string]json.RawMessage `json:"params"`
}

type response struct {
	ID     json.RawMessage `json:"id"`
	Result any             `json:"result,omitempty"`
	Error  string          `json:"error,omitempty"`
}

var credentialKeys = []string{"credential", "password", "token", "secret", "api_key", "apikey", "private_key"}

func hasCredentialField(raw json.RawMessage) bool {
	var v any
	if json.Unmarshal(raw, &v) != nil {
		return true // unparseable params fail closed
	}
	return scanValue(v)
}

func scanValue(v any) bool {
	switch t := v.(type) {
	case map[string]any:
		for k, sub := range t {
			lk := strings.ToLower(k)
			for _, bad := range credentialKeys {
				if strings.Contains(lk, bad) {
					return true
				}
			}
			if scanValue(sub) {
				return true
			}
		}
	case []any:
		for _, sub := range t {
			if scanValue(sub) {
				return true
			}
		}
	}
	return false
}

func fileSHA256(params map[string]json.RawMessage) (any, error) {
	var path string
	if err := json.Unmarshal(params["path"], &path); err != nil || path == "" {
		return nil, fmt.Errorf("path required")
	}
	if !filepath.IsAbs(path) {
		return nil, fmt.Errorf("path must be absolute")
	}
	f, err := os.Open(path)
	if err != nil {
		return nil, err
	}
	defer f.Close()
	h := sha256.New()
	n, err := io.Copy(h, f)
	if err != nil {
		return nil, err
	}
	return map[string]any{"sha256": hex.EncodeToString(h.Sum(nil)), "bytes": n}, nil
}

func handle(req request) response {
	fail := func(msg string) response { return response{ID: req.ID, Error: msg} }
	if req.SpaceID == "" {
		return fail("space_id envelope required")
	}
	for key, raw := range req.Params {
		if hasCredentialField(raw) || scanValue(map[string]any{key: nil}) {
			return fail("plaintext credential field rejected: vault reference only")
		}
	}
	if raw, ok := req.Params["space_id"]; ok {
		var inner string
		if json.Unmarshal(raw, &inner) != nil || inner != req.SpaceID {
			return fail("cross-space envelope rejected")
		}
	}
	switch req.Method {
	case "engine.hello":
		return response{ID: req.ID, Result: map[string]any{
			"engine": "go", "go_version": runtime.Version(),
			"protocol": protocolVersion,
			"methods":  []string{"engine.hello", "file.sha256"},
		}}
	case "file.sha256":
		result, err := fileSHA256(req.Params)
		if err != nil {
			return fail(err.Error())
		}
		return response{ID: req.ID, Result: result}
	default:
		// Unknown and state-write methods alike: this engine is a
		// stateless judgement surface, never a second ledger.
		return fail("method not available on go engine: " + req.Method)
	}
}

func main() {
	scanner := bufio.NewScanner(os.Stdin)
	scanner.Buffer(make([]byte, 0, 64*1024), 4*1024*1024)
	enc := json.NewEncoder(os.Stdout)
	for scanner.Scan() {
		line := scanner.Bytes()
		if len(line) == 0 {
			continue
		}
		var req request
		if err := json.Unmarshal(line, &req); err != nil {
			_ = enc.Encode(response{Error: "invalid request"})
			continue
		}
		_ = enc.Encode(handle(req))
	}
}

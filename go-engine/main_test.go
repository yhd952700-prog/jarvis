package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"os"
	"path/filepath"
	"testing"
)

func req(method, space string, params map[string]any) request {
	raw := map[string]json.RawMessage{}
	for k, v := range params {
		b, _ := json.Marshal(v)
		raw[k] = b
	}
	return request{ID: json.RawMessage("1"), Method: method, SpaceID: space, Params: raw}
}

func TestFileSHA256(t *testing.T) {
	p := filepath.Join(t.TempDir(), "f.bin")
	data := []byte("jarvis-go-engine")
	if err := os.WriteFile(p, data, 0o600); err != nil {
		t.Fatal(err)
	}
	resp := handle(req("file.sha256", "system", map[string]any{"path": p}))
	if resp.Error != "" {
		t.Fatal(resp.Error)
	}
	want := sha256.Sum256(data)
	got := resp.Result.(map[string]any)["sha256"]
	if got != hex.EncodeToString(want[:]) {
		t.Fatalf("got %v want %s", got, hex.EncodeToString(want[:]))
	}
}

func TestGuards(t *testing.T) {
	cases := []request{
		req("file.sha256", "", map[string]any{"path": "/tmp/x"}),
		req("file.sha256", "a", map[string]any{"path": "/tmp/x", "space_id": "b"}),
		req("file.sha256", "a", map[string]any{"path": "/tmp/x", "api_key": "plain"}),
		req("state.write", "a", map[string]any{}),
		req("file.sha256", "a", map[string]any{"path": "relative"}),
	}
	for i, c := range cases {
		if handle(c).Error == "" {
			t.Fatalf("case %d must fail closed", i)
		}
	}
}

import glob,os,re
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def test_no_real_missing_doc_refs():
    fixture={"b.md","x.md","guide.md","big.md","notes.md","user-notes.md"}
    bad=[]
    for f in glob.glob(os.path.join(ROOT,"tests/test_*.py")):
        for m in re.findall(r"docs/([A-Za-z0-9_.\-]+\.md)",open(f,errors="ignore").read()):
            if m not in fixture and not os.path.exists(os.path.join(ROOT,"docs",m)): bad.append((f,m))
    assert bad==[]
def test_unreferenced_dated_docs_classified():
    audits={"ACTION-CHECK-20261226.md","ADAPTER-CHECK-20261226.md","ALL-REASONABLE-AUDIT-20261226.md","ANCHOR-CHECK-20261226.md","ASSET-CHECK-20261226.md","AUDIT-CHECK-B-20261226.md","BATCH-CHECK-20261226.md","BOT-CHAT-RIGHT-AUDIT-20261226.md","BUDGET-CHECK-20261226.md","BULK-CHECK-20261226.md","CATALOG-CHECK-20261226.md","CATALOG-CHECK-B-20261226.md","CONNECTED-AUDIT-20261226.md","CORS-CHECK-20261226.md","COST-CHECK-20261226.md","CREATE-BOT-ADVANCED-AUDIT-20261226.md","DELIVERABLE-CHECK-20261226.md","DOC-CHECK-20261226.md","ENTERPRISE-CHECK-20261226.md","ENUM-CHECK-20261226.md","EVIDENCE-CHECK-20261226.md","EXECUTOR-CHECK-20261226.md","FAILOVER-CHECK-20261226.md","FILTER-CHECK-B-20261226.md","GDRIVE-CHECK-20261226.md","GUARD-CHECK-20261226.md","ICON-CHECK-20261226.md","IDENTITY-CHECK-20261226.md","IMAGE-REF-CHECK-20261226.md","INDEX-CHECK-20261226.md","INTEGRATION-CHECK-20261226.md","LEDGER-CHECK-B-20261226.md","LEGALHOLD-CHECK-20261226.md","LICENSE-CHECK-20261226.md","LOCALMODEL-CHECK-20261226.md","MEMBER-CHECK-B-20261226.md","OFFLINE-CHECK-20261226.md","ORIGIN-CHECK-20261226.md","OWNER-CHECK-B-20261226.md","PAIRING-CHECK-20261226.md","PLANNER-CHECK-20261226.md","PLUGIN-CHECK-20261226.md","POLICY-CHECK-20261226.md","PRINCIPAL-CHECK-20261226.md","PROVIDER-CHECK-20261226.md","QUERY-CHECK-B-20261226.md","RBAC-CHECK-20261226.md","REMOTE-CHECK-B-20261226.md","RESEARCH-CHECK-20261226.md","RETENTION-CHECK-20261226.md","RULE-CHECK-20261226.md","SANDBOX-CHECK-20261226.md","SCENARIO-CHECK-20261226.md","SCHEMA-CHECK-20261226.md","STALE-CLAIMS-20261226.md","SYNC-CHECK-20261226.md","TOKEN-CHECK-B-20261226.md","TOOL-CHECK-20261226.md","USAGE-LEDGER-CHECK-20261226.md","VALIDATOR-CHECK-20261226.md","VECTOR-CHECK-20261226.md","VOCABULARY-CHECK-20261226.md"}
    tests="".join(open(f,errors="ignore").read() for f in glob.glob(os.path.join(ROOT,"tests/test_*.py")))
    for p in glob.glob(os.path.join(ROOT,"docs/*20261226.md")):
        d=os.path.basename(p)
        if d in tests: continue
        assert d.startswith(("NO-VISUAL-CHANGE-","visual-baseline-")) or d in audits, d

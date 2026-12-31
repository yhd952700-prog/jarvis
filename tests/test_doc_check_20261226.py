import glob, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _docs():
    return glob.glob(os.path.join(ROOT, "docs/**/*.md"), recursive=True)


def test_no_local_file_links_in_docs():
    bad = []
    for d in _docs():
        txt = open(d, encoding="utf-8", errors="ignore").read()
        for target in re.findall(r"\]\((file:[^)#\s]+)", txt):
            bad.append((os.path.relpath(d, ROOT), target))
    assert bad == []


def test_relative_doc_links_resolve():
    bad = []
    for d in _docs():
        txt = open(d, encoding="utf-8", errors="ignore").read()
        # drop inline code spans: `[text](url)` examples are not links
        txt = re.sub(r"`[^`]*`", "", txt)
        for target in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", txt):
            if target.startswith(("http", "mailto:", "sandbox:", "#", "data:", "file:")):
                continue
            p = os.path.normpath(os.path.join(os.path.dirname(d), target))
            if not os.path.exists(p):
                bad.append((os.path.relpath(d, ROOT), target))
    assert bad == []

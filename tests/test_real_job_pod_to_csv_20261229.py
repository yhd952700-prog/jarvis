import csv, hashlib
from src.documents.pod_job import export_pod_csv

POD = """=pod

=head1 SecretTitleXYZ

SecretParaXYZ L<SecretLinkXYZ|https://secret.example/x> B<SecretBoldXYZ> C<SecretCodeXYZ>

=head2 SecretHeadXYZ

=over 4

=item * SecretItemXYZ

=item * second

=back

=begin html

<p>SecretHtmlXYZ</p>

=end html

=for comment SecretCommentXYZ

=head3 SecretSubXYZ

=cut
"""
PLAIN = "=head1 OnlyHeadXYZ\n\nHello\n"

def test_pod_csv_counts_no_value_leak(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.pod").write_text(POD, encoding="utf-8")
    (src / "b.pod").write_text(PLAIN, encoding="utf-8")
    (src / "bad.pod").write_text("<html></html>", encoding="utf-8")
    (src / "x.txt").write_text("skip", encoding="utf-8")
    out = tmp_path / "out" / "pod.csv"
    m = export_pod_csv(src, out)
    assert m["converted"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    assert m["entries_count"] == 2
    rows = {r["source"]: r for r in csv.DictReader(out.open(encoding="utf-8"))}
    assert rows["a.pod"]["head1_count"] == "1"
    assert rows["a.pod"]["head2_count"] == "1"
    assert rows["a.pod"]["head3plus_count"] == "1"
    assert rows["a.pod"]["item_count"] == "2"
    assert rows["a.pod"]["over_count"] == "1"
    assert rows["a.pod"]["begin_count"] == "1"
    assert rows["a.pod"]["for_count"] == "1"
    assert rows["a.pod"]["link_count"] == "1"
    assert rows["a.pod"]["bold_count"] == "1"
    assert rows["a.pod"]["code_count"] == "1"
    assert rows["a.pod"]["has_pod"] == "1"
    assert rows["a.pod"]["has_cut"] == "1"
    assert rows["b.pod"]["head2_count"] == "0"
    blob = out.read_text(encoding="utf-8") + (out.parent / "manifest.json").read_text(encoding="utf-8")
    for s in ("SecretTitleXYZ", "SecretParaXYZ", "SecretLinkXYZ",
              "secret.example", "SecretBoldXYZ", "SecretCodeXYZ",
              "SecretHeadXYZ", "SecretItemXYZ", "SecretHtmlXYZ",
              "SecretCommentXYZ", "SecretSubXYZ"):
        assert s not in blob
    assert m["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_pod_refuses_out_in_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_pod_csv(src, src / "o.csv"); assert False
    except ValueError:
        pass

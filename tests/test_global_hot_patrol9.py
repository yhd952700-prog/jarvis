"""minio single-exit guard, Hughes 2026-12-30 patrol9."""
from src.common.minio_endpoint import minio_endpoint_check


def test_minio_endpoint_check_parses_endpoints():
    out = minio_endpoint_check(
        "https://s3.example.com:9000/my-bucket, "
        "http://127.0.0.1:9000\nplay.min.io")
    assert out is not None
    assert out["provider"] == "minio"
    assert out["endpoint_count"] == 3
    assert out["secure_count"] == 2
    assert out["bucket_count"] == 1
    assert out["endpoints"][0] == {
        "host": "s3.example.com", "port": 9000,
        "secure": True, "bucket": "my-bucket"}


def test_minio_endpoint_check_rejects_bad_input():
    assert minio_endpoint_check("") is None
    assert minio_endpoint_check("user:pass@s3.example.com") is None
    assert minio_endpoint_check(
        "https://s3.example.com/Bad_Bucket!") is None
    assert minio_endpoint_check("s3.example.com:99999") is None
    assert minio_endpoint_check("s3.example.com,s3.example.com") is None
    assert minio_endpoint_check(None) is None

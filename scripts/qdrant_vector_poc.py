"""Face 12 POC: official qdrant-client whole package, embedded.

Hughes whole-set order: upstream official usage only --
QdrantClient(path=...) local mode, create_collection with
VectorParams, upsert PointStruct payloads, query_points with a
Filter must FieldCondition on space_id (payload filtering is part
of search, not a post-filter), delete, then close and reopen the
same path to prove embedded persistence. No server, no network,
no credentials. Exit 0 only if the cross-Space point never leaks
into the filtered result and survives reopen correctly.
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.common.qdrant_status import PINNED_VERSION  # noqa: E402

COLLECTION = "jarvis_face12_poc"


def _query(client, models):
    return client.query_points(
        collection_name=COLLECTION,
        query=[1.0, 0.0, 0.0, 0.0],
        query_filter=models.Filter(must=[
            models.FieldCondition(
                key="space_id",
                match=models.MatchValue(value="space-a")),
        ]),
        limit=5,
        with_payload=True,
    ).points


def main() -> int:
    from importlib.metadata import version as pkg_version
    if pkg_version("qdrant-client") != PINNED_VERSION:
        print("FAIL qdrant-client version", pkg_version("qdrant-client"))
        return 1
    from qdrant_client import QdrantClient, models

    with tempfile.TemporaryDirectory() as tmp:
        client = QdrantClient(path=str(Path(tmp) / "qdrant"))
        client.create_collection(
            collection_name=COLLECTION,
            vectors_config=models.VectorParams(
                size=4, distance=models.Distance.COSINE),
        )
        client.upsert(
            collection_name=COLLECTION,
            wait=True,
            points=[
                models.PointStruct(
                    id=1, vector=[1.0, 0.0, 0.0, 0.0],
                    payload={"space_id": "space-a", "kind": "note"}),
                models.PointStruct(
                    id=2, vector=[1.0, 0.0, 0.0, 0.0],
                    payload={"space_id": "space-b", "kind": "note"}),
                models.PointStruct(
                    id=3, vector=[0.0, 1.0, 0.0, 0.0],
                    payload={"space_id": "space-a", "kind": "note"}),
            ],
        )
        hits = _query(client, models)
        ids = [hit.id for hit in hits]
        print("filtered_ids=", ids)
        if ids != [1, 3]:
            print("FAIL space filter leaked or lost points")
            return 1
        if hits[0].payload.get("space_id") != "space-a":
            print("FAIL payload missing")
            return 1
        client.delete(
            collection_name=COLLECTION,
            wait=True,
            points_selector=models.PointIdsList(points=[3]),
        )
        client.close()

        reopened = QdrantClient(path=str(Path(tmp) / "qdrant"))
        hits = _query(reopened, models)
        ids = [hit.id for hit in hits]
        print("after_reopen_ids=", ids)
        reopened.close()
        if ids != [1]:
            print("FAIL embedded persistence")
            return 1
    print("PASS qdrant embedded official client space-filtered search")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

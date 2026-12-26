"""经营/创作/音乐簇 HTTP 面（2026-12-24）：候选首批 8 项网关入口。

合同到期提醒、供应商比价、社媒排期、批量修图、SEO 文章、歌单、
版权素材（曲目 license_note + 音频元数据只读解析）、编曲
（MIDI 解析/移调）。判定与存储唯一权威在既有库层
（src/ai/contract_expiry、supplier_compare、social_queue、
image_batch、seo_check 与 src/music/playlists、metadata、midi），
本面只做 Space 门、输入形状与字节编解码适配，不复制判定、
不双写。未建四项（短视频/直播/作曲/混音）无路由，不冒充。

Space 隔离 fail-closed：每端点必带 space_id，服务端验成员
（space_guard.require_space_context 单权威，非成员/假 Space
中性 404）；写端点另须写角色。跨 Space 对象按不存在 404。
诚实字段恒守：order_placed/auto_renewed/sent_externally/
published/saved/ranking_claim/copyright_cleared/
generated_composition 恒 False——不下单、不自动续约、社媒只
生成审批载荷无 publish 入口、修图只回字节不落盘、SEO 不冒充
排名、版权只记录备注不判定清白、移调不冒充作曲。
挂载时由 main.py 加人类主权闸门。
"""
from __future__ import annotations

import base64
import binascii
import os
import tempfile
from dataclasses import asdict
from pathlib import Path
from typing import Any, List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel, Field, field_validator

from ..ai import (contract_expiry, image_batch, seo_check, social_queue,
                  supplier_compare)
from ..company_space import SPACE_WRITE_ROLES
from ..music.metadata import parse_audio_metadata
from ..music.midi import MidiError, parse_midi, transpose_midi
from ..music.playlists import PlaylistStore
from .account_context import (AccountContext, require_account_principal,
                              require_write_account_principal)
from .idempotency import idempotent_response
from .space_guard import require_space_context
from src.common.base64_codec import b64_decode

router = APIRouter(prefix="/v1/biz", tags=["biz"])

_LIB_ERRORS = (contract_expiry.ContractExpiryError,
               supplier_compare.SupplierCompareError,
               social_queue.SocialQueueError,
               image_batch.ImageBatchError,
               seo_check.SeoError, MidiError)

_MAX_B64 = 16_000_000


def _call(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except _LIB_ERRORS as exc:
        # 库层「不存在或不属于本 Space」与不存在同形中性 404
        if "不存在" in str(exc):
            raise HTTPException(404, detail=str(exc)) from exc
        raise HTTPException(status_code=422, detail=str(exc)) from exc


def _read_gate(ctx: AccountContext, space_id: str) -> str:
    require_space_context(ctx, space_id)
    return space_id


def _write_gate(ctx: AccountContext, space_id: str) -> str:
    require_space_context(ctx, space_id, SPACE_WRITE_ROLES)
    return space_id


def _decode_b64(text: str) -> bytes:
    try:
        return b64_decode(text or "")
    except (binascii.Error, ValueError) as exc:
        raise HTTPException(422, detail="data_b64 不是合法 base64") \
            from exc


class SpaceIn(BaseModel):
    space_id: str = Field(min_length=1, max_length=128)


# ---------------------------------------------------------- 合同到期提醒

class ContractIn(BaseModel):
    space_id: str = Field(min_length=1, max_length=128)
    title: str = Field(min_length=1, max_length=200)
    counterparty: str = Field(default="", max_length=200)
    expires_on: str = Field(min_length=1, max_length=32)
    lead_days: int = Field(default=30, ge=0, le=3650)


class ContractRenewIn(SpaceIn):
    expires_on: str = Field(min_length=1, max_length=32)


def _contract_view(contract):
    return {"contract": contract, "auto_renewed": False,
            "sent_externally": False}


@router.get("/contracts")
def list_contracts(space_id: str = Query(min_length=1, max_length=128),
                   ctx: AccountContext = Depends(
                       require_account_principal)):
    space = _read_gate(ctx, space_id)
    rows = _call(contract_expiry.list_contracts, space_id=space)
    return {"contracts": rows, "count": len(rows),
            "auto_renewed": False, "sent_externally": False}


@router.post("/contracts", status_code=201)
def register_contract(body: ContractIn,
                      ctx: AccountContext = Depends(
                          require_write_account_principal),
                      idempotency_key: Optional[str] = Header(
                          None, alias="Idempotency-Key")):
    """登记合同（Idempotency-Key 同键同体只建一份，回放原合同）。"""
    space = _write_gate(ctx, body.space_id)

    def _do():
        contract = _call(contract_expiry.register_contract, space_id=space,
                         title=body.title, counterparty=body.counterparty,
                         expires_on=body.expires_on,
                         lead_days=body.lead_days)
        return _contract_view(contract)

    return idempotent_response(
        ctx.principal, idempotency_key, "POST", "/v1/biz/contracts",
        body.model_dump(mode="json"), 201, _do)


@router.get("/contracts/due")
def due_contracts(space_id: str = Query(min_length=1, max_length=128),
                  today: Optional[str] = Query(default=None,
                                               max_length=32),
                  ctx: AccountContext = Depends(
                      require_account_principal)):
    """到期窗内合同只读清单；提醒呈现归巡检 poll，本面不外发。"""
    space = _read_gate(ctx, space_id)
    rows = _call(contract_expiry.due_contracts, space_id=space,
                 today=today)
    return {"contracts": rows, "count": len(rows),
            "auto_renewed": False, "sent_externally": False}


@router.get("/contracts/{contract_id}")
def get_contract(contract_id: str,
                 space_id: str = Query(min_length=1, max_length=128),
                 ctx: AccountContext = Depends(
                     require_account_principal)):
    space = _read_gate(ctx, space_id)
    contract = _call(contract_expiry.get_contract, contract_id,
                     space_id=space)
    if contract is None:
        raise HTTPException(404, detail="合同不存在或不在本 Space")
    return _contract_view(contract)


@router.post("/contracts/{contract_id}/renew")
def renew_contract(contract_id: str, body: ContractRenewIn,
                   ctx: AccountContext = Depends(
                       require_write_account_principal)):
    """续约只更新台账到期日；不代签、不外发。"""
    space = _write_gate(ctx, body.space_id)
    contract = _call(contract_expiry.renew_contract, contract_id,
                     space_id=space, expires_on=body.expires_on)
    return _contract_view(contract)


# ------------------------------------------------------------ 供应商比价

class OfferIn(BaseModel):
    space_id: str = Field(min_length=1, max_length=128)
    sku: str = Field(min_length=1, max_length=200)
    supplier: str = Field(min_length=1, max_length=200)
    unit_cost: str = Field(min_length=1, max_length=32)
    moq: int = Field(default=1, ge=1, le=10_000_000)
    freight_per_unit: str = Field(default="0", max_length=32)
    lead_days: int = Field(default=0, ge=0, le=3650)
    currency: str = Field(default="USD", max_length=3)


class CompareIn(BaseModel):
    space_id: str = Field(min_length=1, max_length=128)
    sku: str = Field(min_length=1, max_length=200)
    qty: int = Field(gt=0, le=100_000_000)


@router.post("/supplier-offers", status_code=201)
def record_offer(body: OfferIn,
                 ctx: AccountContext = Depends(
                     require_write_account_principal),
                 idempotency_key: Optional[str] = Header(
                     None, alias="Idempotency-Key")):
    """记录报价（Idempotency-Key 同键同体只记一份，回放原报价）。"""
    space = _write_gate(ctx, body.space_id)

    def _do():
        offer = _call(supplier_compare.record_offer, space_id=space,
                      sku=body.sku, supplier=body.supplier,
                      unit_cost=body.unit_cost, moq=body.moq,
                      freight_per_unit=body.freight_per_unit,
                      lead_days=body.lead_days, currency=body.currency)
        return {"offer": offer, "order_placed": False}

    return idempotent_response(
        ctx.principal, idempotency_key, "POST", "/v1/biz/supplier-offers",
        body.model_dump(mode="json"), 201, _do)


@router.get("/supplier-offers")
def list_offers(space_id: str = Query(min_length=1, max_length=128),
                sku: Optional[str] = Query(default=None, max_length=200),
                ctx: AccountContext = Depends(
                    require_account_principal)):
    space = _read_gate(ctx, space_id)
    rows = _call(supplier_compare.list_offers, space_id=space, sku=sku)
    return {"offers": rows, "count": len(rows), "order_placed": False}


@router.post("/supplier-compare")
def supplier_compare_endpoint(body: CompareIn,
                              ctx: AccountContext = Depends(
                                  require_account_principal)):
    """只算到岸排名不下单；order_placed 恒 False（库层明示）。"""
    space = _read_gate(ctx, body.space_id)
    return _call(supplier_compare.compare, space_id=space, sku=body.sku,
                 qty=body.qty)


# -------------------------------------------------------------- 社媒排期

class SocialDraftIn(BaseModel):
    space_id: str = Field(min_length=1, max_length=128)
    platform: str = Field(min_length=1, max_length=32)
    text: str = Field(min_length=1, max_length=5000)
    scheduled_at: str = Field(min_length=1, max_length=64)


@router.post("/social-drafts", status_code=201)
def add_social_draft(body: SocialDraftIn,
                     ctx: AccountContext = Depends(
                         require_write_account_principal),
                     idempotency_key: Optional[str] = Header(
                         None, alias="Idempotency-Key")):
    """建社媒草稿（Idempotency-Key 同键同体只建一份，回放原草稿）。"""
    space = _write_gate(ctx, body.space_id)

    def _do():
        draft = _call(social_queue.add_draft, space_id=space,
                      platform=body.platform, text=body.text,
                      scheduled_at=body.scheduled_at)
        return {"draft": draft, "published": False}

    return idempotent_response(
        ctx.principal, idempotency_key, "POST", "/v1/biz/social-drafts",
        body.model_dump(mode="json"), 201, _do)


@router.get("/social-drafts")
def list_social_drafts(space_id: str = Query(min_length=1,
                                             max_length=128),
                       ctx: AccountContext = Depends(
                           require_account_principal)):
    space = _read_gate(ctx, space_id)
    rows = _call(social_queue.list_drafts, space_id=space)
    return {"drafts": rows, "count": len(rows), "published": False}


@router.get("/social-drafts/due")
def due_social_drafts(space_id: str = Query(min_length=1,
                                            max_length=128),
                      now: str = Query(min_length=1, max_length=64),
                      ctx: AccountContext = Depends(
                          require_account_principal)):
    """到期只列待审批清单；不发布、不改状态。"""
    space = _read_gate(ctx, space_id)
    rows = _call(social_queue.due_drafts, space_id=space, now=now)
    return {"drafts": rows, "count": len(rows), "published": False,
            "requires_approval": True}


@router.post("/social-drafts/{draft_id}/request-publish")
def request_social_publish(draft_id: str, body: SpaceIn,
                           ctx: AccountContext = Depends(
                               require_write_account_principal)):
    """只生成审批载荷并置 pending_approval；本面无 publish 入口。"""
    space = _write_gate(ctx, body.space_id)
    payload = _call(social_queue.request_publish, space_id=space,
                    draft_id=draft_id)
    payload["published"] = False
    return payload


@router.post("/social-drafts/{draft_id}/cancel")
def cancel_social_draft(draft_id: str, body: SpaceIn,
                        ctx: AccountContext = Depends(
                            require_write_account_principal)):
    space = _write_gate(ctx, body.space_id)
    drafts = _call(social_queue.list_drafts, space_id=space)
    if not any(d.get("id") == draft_id for d in drafts):
        raise HTTPException(404, detail="草稿不存在或不在本 Space")
    if not _call(social_queue.cancel_draft, draft_id, space_id=space):
        raise HTTPException(422, detail="草稿状态不可取消")
    return {"cancelled": True, "id": draft_id, "published": False}


# -------------------------------------------------------------- 批量修图

class ImageItemIn(BaseModel):
    name: str = Field(default="image", max_length=200)
    data_b64: str = Field(default="", max_length=_MAX_B64)


class ImageBatchIn(BaseModel):
    space_id: str = Field(min_length=1, max_length=128)
    images: List[ImageItemIn] = Field(default_factory=list,
                                      max_length=100)
    target_format: str = Field(min_length=1, max_length=16)
    max_width: Optional[int] = Field(default=None, gt=0, le=100_000)
    max_height: Optional[int] = Field(default=None, gt=0, le=100_000)
    quality: int = Field(default=85, ge=1, le=100)


@router.post("/image-batch/convert")
def convert_image_batch(body: ImageBatchIn,
                        ctx: AccountContext = Depends(
                            require_account_principal)):
    """字节进字节出只回结果不落盘；坏图逐项 fail-closed。"""
    space = _read_gate(ctx, body.space_id)
    images = []
    for item in body.images:
        try:
            data = b64_decode(item.data_b64 or "")
        except (binascii.Error, ValueError):
            data = b""  # 坏编码按坏图逐项报错，不拖垮整批
        images.append({"name": item.name, "data": data})
    out = _call(image_batch.convert_batch, space_id=space,
                images=images, target_format=body.target_format,
                max_width=body.max_width, max_height=body.max_height,
                quality=body.quality)
    results = []
    for row in out["results"]:
        results.append({
            "name": row["name"], "format": row["format"],
            "width": row["width"], "height": row["height"],
            "data_b64": (base64.b64encode(row["data"]).decode()
                         if row["data"] else None),
            "error": row["error"]})
    return {"results": results, "ok": out["ok"],
            "failed": out["failed"], "saved": False}


# --------------------------------------------------------------- SEO 文章

class SeoAnalyzeIn(BaseModel):
    space_id: str = Field(min_length=1, max_length=128)
    title: str = Field(default="", max_length=500)
    body: str = Field(min_length=1, max_length=200_000)
    keywords: List[str] = Field(default_factory=list, max_length=20)
    meta_description: str = Field(default="", max_length=1000)


@router.post("/seo/analyze")
def seo_analyze(body: SeoAnalyzeIn,
                ctx: AccountContext = Depends(
                    require_write_account_principal)):
    """本地结构检查并按 Space 落报告；不冒充搜索引擎排名。"""
    space = _write_gate(ctx, body.space_id)
    report = _call(seo_check.analyze, space_id=space, title=body.title,
                   body=body.body, keywords=body.keywords,
                   meta_description=body.meta_description)
    return {"report": report, "ranking_claim": False,
            "note": "分数只是结构完整度参考，不代表搜索引擎排名。"}


@router.get("/seo/reports")
def seo_reports(space_id: str = Query(min_length=1, max_length=128),
                ctx: AccountContext = Depends(
                    require_account_principal)):
    space = _read_gate(ctx, space_id)
    rows = _call(seo_check.list_reports, space_id=space)
    return {"reports": rows, "count": len(rows),
            "ranking_claim": False}


# ---------------------------------------------------------- 歌单/版权素材

def _playlist_store() -> PlaylistStore:
    from ..common.data_paths import workspace_store_path

    return PlaylistStore(Path(workspace_store_path(
        "music-playlists.sqlite3",
        env_var="JARVIS_MUSIC_PLAYLISTS_DB")))


class PlaylistIn(BaseModel):
    space_id: str = Field(min_length=1, max_length=128)
    name: str = Field(min_length=1, max_length=200)


class TrackIn(BaseModel):
    space_id: str = Field(min_length=1, max_length=128)
    title: str = Field(min_length=1, max_length=500)
    artist: str = Field(default="", max_length=500)
    album: str = Field(default="", max_length=500)
    duration_seconds: Optional[float] = Field(default=None, ge=0)
    source_path: str = Field(default="", max_length=2000)
    license_note: str = Field(default="", max_length=1000)


def _playlist_or_404(store, space, playlist_id):
    playlist = store.get_playlist(space, playlist_id)
    if playlist is None:
        raise HTTPException(404, detail="歌单不存在或不在本 Space")
    return playlist


@router.post("/playlists", status_code=201)
def create_playlist(body: PlaylistIn,
                    ctx: AccountContext = Depends(
                        require_write_account_principal),
                    idempotency_key: Optional[str] = Header(
                        None, alias="Idempotency-Key")):
    """建歌单（Idempotency-Key 同键同体只建一份，回放原歌单）。"""
    space = _write_gate(ctx, body.space_id)

    def _do():
        try:
            playlist = _playlist_store().create_playlist(space, body.name)
        except ValueError as exc:
            raise HTTPException(422, detail=str(exc)) from exc
        return {"playlist": asdict(playlist)}

    return idempotent_response(
        ctx.principal, idempotency_key, "POST", "/v1/biz/playlists",
        body.model_dump(mode="json"), 201, _do)


@router.get("/playlists")
def list_playlists(space_id: str = Query(min_length=1, max_length=128),
                   ctx: AccountContext = Depends(
                       require_account_principal)):
    space = _read_gate(ctx, space_id)
    rows = _playlist_store().list_playlists(space)
    return {"playlists": [asdict(p) for p in rows],
            "count": len(rows)}


@router.get("/playlists/{playlist_id}")
def get_playlist(playlist_id: str,
                 space_id: str = Query(min_length=1, max_length=128),
                 ctx: AccountContext = Depends(
                     require_account_principal)):
    space = _read_gate(ctx, space_id)
    store = _playlist_store()
    playlist = _playlist_or_404(store, space, playlist_id)
    tracks = store.list_tracks(space, playlist_id)
    return {"playlist": asdict(playlist),
            "tracks": [asdict(t) for t in tracks],
            "copyright_cleared": False}


@router.delete("/playlists/{playlist_id}")
def delete_playlist(playlist_id: str,
                    space_id: str = Query(min_length=1, max_length=128),
                    ctx: AccountContext = Depends(
                        require_write_account_principal)):
    space = _write_gate(ctx, space_id)
    if not _playlist_store().delete_playlist(space, playlist_id):
        raise HTTPException(404, detail="歌单不存在或不在本 Space")
    return {"deleted": True, "id": playlist_id}


@router.post("/playlists/{playlist_id}/tracks", status_code=201)
def add_track(playlist_id: str, body: TrackIn,
              ctx: AccountContext = Depends(
                  require_write_account_principal),
              idempotency_key: Optional[str] = Header(
                  None, alias="Idempotency-Key")):
    """加曲目（Idempotency-Key 同键同体只加一首）；license_note 只记录不判定清白。"""
    space = _write_gate(ctx, body.space_id)
    store = _playlist_store()
    _playlist_or_404(store, space, playlist_id)

    def _do():
        try:
            track = store.add_track(
                space, playlist_id, title=body.title, artist=body.artist,
                album=body.album, duration_seconds=body.duration_seconds,
                source_path=body.source_path,
                license_note=body.license_note)
        except (ValueError, KeyError) as exc:
            raise HTTPException(422, detail=str(exc)) from exc
        return {"track": asdict(track), "copyright_cleared": False}

    return idempotent_response(
        ctx.principal, idempotency_key, "POST",
        f"/v1/biz/playlists/{playlist_id}/tracks",
        body.model_dump(mode="json"), 201, _do)


@router.get("/playlists/{playlist_id}/tracks")
def list_tracks(playlist_id: str,
                space_id: str = Query(min_length=1, max_length=128),
                ctx: AccountContext = Depends(
                    require_account_principal)):
    space = _read_gate(ctx, space_id)
    store = _playlist_store()
    _playlist_or_404(store, space, playlist_id)
    tracks = store.list_tracks(space, playlist_id)
    return {"tracks": [asdict(t) for t in tracks],
            "count": len(tracks), "copyright_cleared": False}


class AudioMetadataIn(BaseModel):
    space_id: str = Field(min_length=1, max_length=128)
    filename: str = Field(min_length=1, max_length=500)
    data_b64: str = Field(min_length=1, max_length=_MAX_B64)
    license_note: str = Field(default="", max_length=1000)


@router.post("/audio-metadata/parse")
def parse_audio_metadata_endpoint(body: AudioMetadataIn,
                                  ctx: AccountContext = Depends(
                                      require_account_principal)):
    """音频元数据只读解析（WAV/MP3）；不落盘、不判定版权清白。"""
    _read_gate(ctx, body.space_id)
    suffix = Path(body.filename).suffix.lower()
    if suffix not in (".wav", ".mp3"):
        raise HTTPException(422, detail="只支持 WAV/MP3 元数据解析")
    data = _decode_b64(body.data_b64)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(
                suffix=suffix, delete=False) as fh:
            fh.write(data)
            tmp = fh.name
        meta = parse_audio_metadata(tmp)
    except ValueError as exc:
        raise HTTPException(
            422, detail="音频元数据解析失败（格式不支持或文件损坏）") \
            from exc
    finally:
        if tmp:
            try:
                os.unlink(tmp)
            except OSError:
                pass
    return {"metadata": asdict(meta),
            "license_note": body.license_note,
            "copyright_cleared": False, "saved": False}


# ------------------------------------------------------------------ 编曲

class MidiIn(BaseModel):
    space_id: str = Field(min_length=1, max_length=128)
    data_b64: str = Field(min_length=1, max_length=_MAX_B64)


class MidiTransposeIn(MidiIn):
    semitones: int = Field(ge=-127, le=127)

    @field_validator("semitones", mode="before")
    @classmethod
    def _semitones_not_bool(cls, value):
        # Pitch-sweep 2026-12-26: JSON true/false is never a
        # pitch shift; pydantic lax int would read it as 1/0.
        from src.common.pitch_value import semitones_or_none

        if isinstance(value, bool) or (
                isinstance(value, int)
                and semitones_or_none(value) is None):
            raise ValueError("semitones must be an int in -127..127")
        return value


def _midi_view(info) -> dict[str, Any]:
    notes = [asdict(n) for n in info.notes[:1000]]
    return {"format": info.format, "track_count": info.track_count,
            "ticks_per_quarter": info.ticks_per_quarter,
            "duration_seconds": info.duration_seconds,
            "note_count": info.note_count,
            "pitch_min": info.pitch_min, "pitch_max": info.pitch_max,
            "pitch_histogram": {str(k): v for k, v in
                                info.pitch_histogram.items()},
            "notes": notes,
            "notes_truncated": len(info.notes) > len(notes),
            "generated_composition": False}


@router.post("/midi/parse")
def midi_parse(body: MidiIn,
               ctx: AccountContext = Depends(
                   require_account_principal)):
    """SMF 只读解析统计；垃圾数据 422 fail-closed。"""
    _read_gate(ctx, body.space_id)
    info = _call(parse_midi, _decode_b64(body.data_b64))
    return _midi_view(info)


@router.post("/midi/transpose")
def midi_transpose(body: MidiTransposeIn,
                   ctx: AccountContext = Depends(
                       require_account_principal)):
    """移调既有 MIDI 并回字节；不冒充生成式作曲。"""
    _read_gate(ctx, body.space_id)
    shifted = _call(transpose_midi, _decode_b64(body.data_b64),
                    body.semitones)
    view = _midi_view(_call(parse_midi, shifted))
    view["data_b64"] = base64.b64encode(shifted).decode()
    view["semitones"] = body.semitones
    return view

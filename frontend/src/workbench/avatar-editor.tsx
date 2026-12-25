// Avatar image editor: pick -> crop / pan / zoom -> round preview ->
// compressed square file, shared by mascot-family and custom avatars.
// Crop interaction is react-easy-crop 6.2.5 (MIT, Valentin Hervieu),
// the mature cropper core; its stylesheet rules live in the single
// ui2 stylesheet (disableAutomaticStylesInjection), never injected
// at runtime. This component only produces a File: uploading stays
// on the host adapter single channel (JarvisAdapter.uploadBotAvatar
// -> POST /v1/workbench/bots/{id}/avatar, Space/owner gated server
// side). No direct request, no second upload path.
import React, { useEffect, useRef, useState } from "react";
import Cropper from "react-easy-crop";

export interface CropPixels { x: number; y: number; width: number; height: number }

/** Output edge: cap at 512 (avatar display size), never upscale a
 *  small crop, floor at 64 so tiny crops stay usable. */
export function avatarOutputSize(pixels: CropPixels): number {
  const edge = Math.round(Math.min(pixels.width, pixels.height));
  return Math.max(64, Math.min(512, edge || 512));
}

export const AVATAR_SOURCE_MAX_BYTES = 20 * 1024 * 1024;
export const AVATAR_SOURCE_TYPES = ["image/png", "image/jpeg", "image/webp"];

async function drawCrop(src: string, pixels: CropPixels, edge: number):
  Promise<HTMLCanvasElement> {
  const img = new Image();
  await new Promise<void>((resolve, reject) => {
    img.onload = () => resolve();
    img.onerror = () => reject(new Error("图片读取失败，换一张试试"));
    img.src = src;
  });
  const canvas = document.createElement("canvas");
  canvas.width = edge; canvas.height = edge;
  const ctx = canvas.getContext("2d");
  if (!ctx) throw new Error("当前浏览器不支持图片裁剪");
  ctx.fillStyle = "#ffffff";
  ctx.fillRect(0, 0, edge, edge);
  ctx.drawImage(img, pixels.x, pixels.y, pixels.width, pixels.height,
    0, 0, edge, edge);
  return canvas;
}

async function cropToFile(src: string, pixels: CropPixels): Promise<File> {
  const edge = avatarOutputSize(pixels);
  const canvas = await drawCrop(src, pixels, edge);
  // Compress: WebP q0.85 first (512px avatar lands far under the
  // backend 2MB cap); browsers without WebP encode fall back to
  // JPEG q0.88 on the white matte drawn above.
  const blob = await new Promise<Blob | null>((resolve) =>
    canvas.toBlob(resolve, "image/webp", 0.85));
  if (blob && blob.type === "image/webp") {
    return new File([blob], "avatar.webp", { type: "image/webp" });
  }
  const jpeg = await new Promise<Blob | null>((resolve) =>
    canvas.toBlob(resolve, "image/jpeg", 0.88));
  if (!jpeg) throw new Error("图片压缩失败，换一张试试");
  return new File([jpeg], "avatar.jpg", { type: "image/jpeg" });
}

export function AvatarEditor({ file, onCancel, onConfirm }: {
  file: File;
  onCancel(): void;
  onConfirm(cropped: File): Promise<void>;
}) {
  const [src, setSrc] = useState("");
  const [crop, setCrop] = useState({ x: 0, y: 0 });
  const [zoom, setZoom] = useState(1);
  const [pixels, setPixels] = useState<CropPixels | null>(null);
  const [preview, setPreview] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const alive = useRef(true);

  useEffect(() => {
    alive.current = true;
    const url = URL.createObjectURL(file);
    setSrc(url);
    return () => { alive.current = false; URL.revokeObjectURL(url); };
  }, [file]);

  // Round preview thumbnail: exactly the cropped square, masked
  // round by CSS, refreshed as the crop settles.
  useEffect(() => {
    if (!src || !pixels) return;
    let cancelled = false;
    drawCrop(src, pixels, 128)
      .then((canvas) => {
        if (!cancelled && alive.current) {
          setPreview(canvas.toDataURL("image/webp", 0.8));
        }
      })
      .catch(() => { /* preview is advisory; confirm re-draws */ });
    return () => { cancelled = true; };
  }, [src, pixels]);

  async function confirm() {
    if (busy || !src || !pixels) return;
    setBusy(true); setErr("");
    try {
      const cropped = await cropToFile(src, pixels);
      await onConfirm(cropped);
    } catch (e: any) {
      if (alive.current) {
        setErr(String(e?.message ?? e));
        setBusy(false);
      }
    }
  }

  return (
    <div className="jc-avatar-editor" role="group" aria-label="编辑头像图片">
      <div className="jc-avatar-editor-head">
        <b>裁剪头像</b>
        <span>拖动平移，滚轮或滑杆缩放，圆形内就是最终头像</span>
      </div>
      <div className="jc-avatar-stage">
        {src ? (
          <Cropper
            image={src}
            crop={crop}
            zoom={zoom}
            aspect={1}
            cropShape="round"
            showGrid={false}
            minZoom={1}
            maxZoom={3}
            disableAutomaticStylesInjection
            onCropChange={setCrop}
            onZoomChange={setZoom}
            onCropComplete={(_area, areaPixels) => setPixels(areaPixels)}
            cropperProps={{ "aria-label": "头像裁剪区，可拖动平移" }}
          />
        ) : null}
      </div>
      <div className="jc-avatar-controls">
        {preview ? (
          <img className="jc-avatar-preview" src={preview}
            alt="圆形头像预览" width={56} height={56} />
        ) : (
          <span className="jc-avatar-preview jc-avatar-preview-empty"
            aria-hidden="true" />
        )}
        <label className="jc-avatar-zoom">
          缩放
          <input type="range" min={1} max={3} step={0.01} value={zoom}
            aria-label="头像缩放"
            onChange={(e) => setZoom(Number(e.target.value))} />
        </label>
        <button type="button" className="chip" disabled={busy}
          onClick={() => { setCrop({ x: 0, y: 0 }); setZoom(1); }}>
          重置
        </button>
      </div>
      {err ? <div className="jc-modal-err" role="alert">{err}</div> : null}
      <div className="jc-avatar-actions">
        <button type="button" className="btn-g" disabled={busy}
          onClick={onCancel}>取消</button>
        <button type="button" className="btn-p" disabled={busy || !pixels}
          onClick={confirm}>
          {busy ? "上传中…" : "使用这张头像"}
        </button>
      </div>
    </div>
  );
}

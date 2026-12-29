# 真活第二十一件：图片去隐私元数据（2026-12-29）
入口 `python -m src.cli images strip-metadata --src <文件夹> --out <输出文件夹>`。
文件夹图片交付去元数据副本：EXIF（含 GPS/相机/作者）与 PNG 文本/ICC 不传编码器，只留像素；先按方向标签转正像素再剥标签，不转歪。jpg 保 JPEG，其余 PNG；重名 _2；坏图记 failed 不崩不造假；非图 skipped；输出在源内拒绝；上限 500；manifest.json 逐文件源/产物 sha256、had_exif、尺寸。
成熟代码：Pillow（HPND，pyproject+NOTICE 已声明）ImageOps.exif_transpose + 编码直接用，零复制零新依赖，不自研编解码。前端入口仍欠随工作台线。贸易只是其中要干的活，不单列核心。

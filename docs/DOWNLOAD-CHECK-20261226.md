# DOWNLOAD-CHECK 20261226

新唯一权威 `src/common/download_value.py`（文件名封顶委托
filename_value）；filename/http/url 已覆盖面未重做，探针先实证。

## 真缺陷与修复
1. **cleanup 假值删目录**：`temporary="false"` 真值读，rmtree 整个
   父目录（探针 victim 目录被删）。现只认真 True 且父目录名
   `jarvis-upgrade-download-*`、非 symlink 才删。
2. **预存文件被覆盖/删除**：target_dir 同名预存文件失败时被 unlink、
   成功时被 replace；`.part` symlink 被跟随写穿到目录外。现预存
   target/part（含 symlink）拒绝，part 以 O_EXCL|0600 创建。
3. **形状垃圾崩面**：size/max_bytes 串 TypeError、bool 照收、
   location 容器/None AttributeError、signature_algorithm/公钥容器
   崩、target_dir 容器崩、timeout NaN/负数照收。现入口全判定，
   ManifestError/SignatureError 诚实拒绝，不动文件。
4. **sha256 大写误拒/容器骑行**：现 64 位 hex 判定并小写归一。
5. **超长落盘名**：300+ 字符名/版本未封顶写盘 OSError。现 255
   字节封顶保扩展名，坏 version 不 repr 骑行。
6. **Content-Length/status**：负数/垃圾 CL 照收、status bool；
   现 CL 须纯数字、声明与实收不等报下载中断，status 判定。

## 验证
守卫先红 5 后绿 5 passed；filename+download 守卫 11 passed
（--noconftest 高载如实标注，终态以 CI 为准）。既有
test_upgrade_download_verify 5 红为本机缺 Go 引擎二进制
（GoEngineUnavailable，环境红，非本批引入），7 passed。
ruff F,E9 净（修后复核）。

## 残留
存量坏行不回写（删数据待 Hughes 批）；本地源 symlink 指向目录外
归 sources 包含判定；真远端下载/真签名终态以 CI 与真机为准。

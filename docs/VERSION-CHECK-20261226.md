# 版本核查登记 (2026-12-26)

基线 integration `92b7207315fe`。不升版、不发版；只核一致性与钉版漂移。

## 产品版 2.0.2（唯一真源 `src/version.py` APP_VERSION）
一致面：pyproject、frontend package/lock、installer iss/nsi、openapi info.version
（既有 `tests/test_version_consistency.py` 管）；本轮补管此前未管三面并核一致：
uv.lock 根包 jarvis-ai-os、README 源码版本。健康/About/桌面 UA 等运行面均读
APP_VERSION，不写死。

## 运行时钉版
- Python 3.12：`.python-version`、pyproject `>=3.12,<3.13`、Dockerfile
  python:3.12-slim、全 workflow python-version 一致（本轮守卫钉住）。
- Node 24.24.0：根与 sidecar `.nvmrc`、sidecar engines `>=24.24.0 <25`、
  随包运行时钉版一致；**真缺陷已修**：ci.yml frontend-gates 曾用
  `node-version: '22'` 构建 islands（与钉版面不一致、基线在异版 Node 下
  生成），改 `'24.24.0'`。frontend engines `>=18` 为下限声明，非钉版。

## 独立版本面（分类非缺陷，不与产品版混同）
SDK 各 1.0.0（JS/Ruby/C#/Java 等）、libs/jarvis-core 0.1.0、sidecar 1.0.0、
activepieces runtime 0.1.0、openclaw vendor 0.0.0/private、Jarvis-O
jarvis-x 3.0.0（十源包层独立面）、eap 示例 1.0.0。升版各自走各自面。

## 守卫
`tests/test_version_check_20261226.py` 先红 1（Node 22）后绿 3，
`--noconftest` 主机高载如实标注，终态以 CI 为准。

未验：CI 终态、Windows 真机、正式包（版本仍 2.0.2 未升，Release 未批）。

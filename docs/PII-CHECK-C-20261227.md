# PII-CHECK-C 2026-12-27 个人信息核查续批登记

判定仍归唯一权威 `src/common/redaction.py`（REDACTION_VERSION
17→18，升版触发旧日志重扫）；知识摄入面 `src/knowledge/pii.py`
归一复用 `redaction.normalize_pii_text`、标注 span 复用
`find_labelled_pii_spans`，不另写一份。pii 20261226/20261227、
redaction a–c、leak a–c 已判定面不重做。探针假值、临时目录。

## 真缺陷与修复（探针先实证）
1. **规避形态全漏且零宽还原明文**：阿拉伯-印度/天城文等异形
   Unicode 数字电话、全角 `john＠example．com`、零宽插入
   `138<ZWSP>00138000` 日志/知识两面原样；且脱敏后段剥零宽，
   把规避号码还原成明文落盘、自检仍报干净。现 PII 层先归一
   （零宽剥离、Nd 数字/全角符号折半角）再判定；span 面带偏移
   映射，原文偏移不变。
2. **分隔符残留**：`138_0013_8000`、`138/0013/8000`、身份证/
   银行卡 `_`/`/` 分组两面原样。现分隔符同判（身份证/银行卡
   仍校验位/Luhn 门）。
3. **标注笔误值照漏**：标注使值确定，但 `银行卡号：` Luhn
   不过、`身份证号：` 校验位笔误、15 位旧身份证、`bank
   account:`/`账号：` 长数字、`手机号是` 短号、SSN 连写
   `social security 123456789`、`微信号是`、经纬度分开标注、
   邮编/postcode、IMEI/IMSI/ICCID、英文车牌（含 `plate:`）、
   标注 MAC、支付宝账号此前全漏。现逐类收紧形状掩码，
   知识面同 span；`plate tectonics`/`qq music` 不误伤。
4. **英文姓名/生日/地址**：`Name: John Smith`、`Full name:`、
   `姓名：John Smith`、`DOB: Jan 2, 1990`/`2 January 1990`、
   美式街道地址、`john at example dot com` 日志面原样（知识面
   姓名/地址已有）。现同判。
5. **驼峰字段名骑行**：`phoneNumber/emailAddress/homeAddress/
   passportNo/fullName/customerName/firstName/cellphone/contact/
   联系方式/收件人/邮编` 结构化原样（词元只按非字母数字拆，
   驼峰不拆）；`86` 前缀数值手机号原样。现驼峰/缩写边界拆词元
   （凭据键同口径，`apiKey` 同修），`fileName/modelName` 不误伤；
   数值电话认 `86/0086` 前缀。

## 验证
守卫 `tests/test_pii_check_c_20261227.py` 先红 5 后绿 5；
窄回归守卫+pii 两批+redaction-c+leak-c+knowledge pii+common
redaction 共 66 passed（`--noconftest` 高载标注，终态以 CI
为准）；ruff F,E9、premerge 见 journal。tests 零删除。

## 残留
存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。无标注 15 位旧身份证/裸 IP（诊断
口径）/无标注 MAC 不判；同形异字标签规避未纳入。
CI 终态/全量 conftest/常驻旧树/Windows 真机/真账号未验。

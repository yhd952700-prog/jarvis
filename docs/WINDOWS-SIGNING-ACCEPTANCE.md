# Windows 签名验收方案（内部验证版自签名）

政策（2026-12-15 Hughes 令）：普通安装不自动/静默导入 Trusted Root；
测试证书只能由独立工具在显示主体/用途/有效期/SHA-256 指纹并经用户明确
确认后导入当前用户存储；安装与移除单独操作；卸载只移除工具自己装入的
证书，此前已存在的同一证书不删；私钥不进安装包/仓库；DigiCert 时间戳
保留，签名是打包最后一步，签后改字节必须重签并重算 SHA256。

证书（公钥）：CN=LIUHAO GLOBAL, O=Liuhao International Trading Limited；
SHA-256 指纹 `5A8C1CE34253150FA633BF567FAF720DE1B6BD51C6F51D0921E38A2C613DF399`；
SHA-1 指纹 `6C5F2A20C6DA405AA631E3B1CA1A62BE613E7C16`；CA:TRUE，
KeyUsage 含 digitalSignature/keyCertSign/cRLSign，EKU Code Signing，
有效期至 2036-12-11。正式发布须换正规代码签名证书（待 Hughes 批准支出）。

## 真机验收清单（干净 Windows，未手动信任过该证书）

1. 哈希：`Get-FileHash .\Jarvis-Setup-1.0.0.exe -Algorithm SHA256` 与发布记录一致。
2. 签名状态（导入信任前，预期非 Valid/未知发布者）：
   `Get-AuthenticodeSignature .\Jarvis-Setup-1.0.0.exe | Format-List Status,StatusMessage,SignerCertificate,TimeStamperCertificate`
3. signtool：`signtool verify /pa /v .\Jarvis-Setup-1.0.0.exe`
   记录证书链终止于自签名根、时间戳证书为 DigiCert、签名时间在证书有效期内。
4. 干净安装：双击安装（SmartScreen 提示属预期），装完查
   `Cert:\CurrentUser\Root` 与 `Cert:\CurrentUser\TrustedPublisher`
   均无该指纹——证明安装未静默导入。
5. 工具导入：运行「测试证书工具（安装信任）」，核对显示的主体/用途/
   有效期/SHA-256 与上表一致，输入 YES 后两存储出现该指纹；
   再跑 Get-AuthenticodeSignature 预期 Status=Valid。
6. 工具移除：运行「测试证书工具（移除信任）」确认后两存储指纹消失，
   签名状态回到未信任。
7. 预存保护：先手动把证书导入 Root（模拟此前已存在），再跑工具 Install
   （应只补 TrustedPublisher 并记 preExisting），随后卸载 JARVIS：
   Root 中证书必须仍在，TrustedPublisher 中工具装入的必须消失。
8. 卸载清理：无预存场景下工具导入后卸载 JARVIS，两存储指纹均消失，
   `%LOCALAPPDATA%\Jarvis\signing-trust-state.json` 被清理。
9. 私钥检查：安装目录与仓库无 .pfx/.key/私钥文件；工具对含私钥文件拒绝。
10. 时间戳：TimeStamperCertificate 非空且为 DigiCert；签后文件字节
    未再修改（SHA256 与签名后记录一致）。

未完成真机 1–10 前，不得宣布正式签名验收通过；当前为内部验证版。

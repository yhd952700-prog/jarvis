# 发布锁44项真修（2026-12-29，Hughes批2）

认账三问：①真修真盖章层，判定0；半成品标欠账——合本地
未推公开、CI未验，不算还账。②无外部成熟代码可替，
stamp-lock既有工具真跑，零新依赖。③守卫先红3后绿，
stamp PASS seq=3 changed=30。

- 44->42项：改名1（installer/liuhao.iss->jarvis.iss，
  target/source同步，旧锁定副本删）、退役2
  （packaging/build_console.py、console_provenance.py
  条目及锁定副本删）。
- 只有锁副本10归档留底不删：source自引用
  release-lock/release-gate/...，副本原样保留，
  manifest哈希按副本重算（3项旧manifest哈希与副本
  本就不符，如实changed）。
- 26漂移按现行代码重盖章：锁定副本与源码一致，
  LiuHao旧品牌清零（brand_guard列旧名作禁令除外）、旧accounts backup/export/recovery-local调用清零（守卫断言；现行register/rotate保留）。ps1锁定副本CRLF为换行口径内容同。
- FILES schema改jarvis.release-lock.files/1。
- proof8/9/10配套改批后断言（42/缺失0/漂移0）。

未验：CI终态、全量conftest、Windows真机、Hughes目检、
公开同步（ci-watch单例）。

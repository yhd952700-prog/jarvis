# natsort 真装真跑（线6巡逻改正版，2026-12-29）
认账三问：成熟代码直接用？是，natsort MIT 未改上游 wheel。真接通证据？隔离 venv 真装 8.4.0 真跑：file1/file2/file10、报告2/报告10 自然序；单出口 src/common/natural_sort.py natural_sorted，守卫 tests/test_natsort_realrun_guard.py 先红后绿。判定冒充？否，本批无判定：这是真接通（库层），日常入口接线未验。
NOTICE/SBOM：NOTICE.md 在册，pyproject 直接依赖 natsort>=8.4.0，锁/requirements/SBOM 再生归合并协调员。
未验：CI终态、全量conftest、Windows真机、Hughes目检、日常入口。
贸易只是其中要干的活不单列核心。

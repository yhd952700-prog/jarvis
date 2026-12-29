# CI红第三根 容器健康/Console curl 2026-12-29
根因: 网关138 router同步注册后才绑定, import wall235s(user57s load12/1.5核, 冷启动线实测), Build Verification 180s unhealthy + Console Readability 90s等/v1/health curl exit7同源。
修复: scripts/verify_image_build.py容器env + ci.yml console-readability job env开启JARVIS_LAZY_ROUTES=1(冷启动线实现: health先注册其余后台, 默认关)。不加长180/90超时, 不删探针, /v1/ready仍门控。
守卫: tests/test_ci_container_health_lazy_routes.py 2 passed --noconftest; HEAD两面grep LAZY=0为红证据。
未验: 冷启动线合入后CI真跑终态(公开同步归ci-watch小批), 容器真boot本地未跑(docker/配额), Windows真机。

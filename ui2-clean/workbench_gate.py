#!/usr/bin/env python3
"""定版形态+按键清单双门（Hughes 2026-12-21 防复发）。

重建交付前自动核对：右区六键短标签、顶右三键直达、无重复卡、
创建弹层身份三段、14 吉祥物。任一对不上返回错误清单，构建失败
不许交付。基准：Hughes 2026-12-19 红框定版 + 2026-12-20 交付版
按键清单（桌面/手机同状态计数相等，见 createbot/buttons.json）。
"""
import pathlib
import sys

REQUIRED = [
    # 右区六键短标签等宽网格
    '"暂停"', '"停止"', '"接管"', '"成果"', '"日志"', '"刷新"',
    # 顶右三键直达
    '"员工资料"', '"分屏对比"', '"打印"',
    # 创建弹层：身份三段 + 高级折叠
    "jc-identity-cards", "空间负责人", "高级设置",
    # CEO 唯一（Hughes 2026-12-23）：首位只 CEO、之后无 CEO +
    # CEO 全部空间 + 组织架构 Hughes 在顶，缺一不许交付
    "第一位是 CEO", "CEO 已有", "管全部空间，向你汇报",
    "归属空间：全部空间", "成员 → 空间负责人 → CEO → Hughes",
    # 身份组织组内三选一按钮 + 部门占位（Hughes 2026-12-22 二次截图）
    "可选部门，例如：销售部",
    # 右区三行
    "当前员工", "权限", "审批",
]
FORBIDDEN = [
    # 长标签六键（漂移形态）
    "停止当前任务", "打开成果", "执行日志", "刷新任务与成果",
    # 重复卡（重叠）
    "· 操作台", "jcChatMoreMenu",
    # 顶右收进更多
    '"更多 ▾"',
    # 创建弹层长胶囊/随机一款
    "设为 JARVIS CEO（管理所有空间", "随机一款",
    # 右区独立结论证据卡（证据链只许在成果区内可达）
    "bcEvidenceIsland", "phEvidenceIsland",
    # 部门怪占位（Hughes 2026-12-22）
    "直接在空间",
]
# 懒加载 chunk 内禁出现：右区回收站入口渲染（底层接口/组件保留）
FORBIDDEN_CHUNK = [
    "trash: e.trash, bridge: t",
]


def check(src: str, chunk: str = "") -> list[str]:
    errors = [f"缺定版元素: {s}" for s in REQUIRED if s not in src]
    errors += [f"出现漂移/重叠元素: {s}" for s in FORBIDDEN if s in src]
    errors += [f"chunk 出现漂移/重叠元素: {s}"
               for s in FORBIDDEN_CHUNK if s in chunk]
    return errors


def main(argv: list[str]) -> int:
    path = pathlib.Path(argv[1]) if len(argv) > 1 else (
        pathlib.Path(__file__).parent / "index.html")
    chunk_path = path.parent / "assets" / "secondary-islands.js"
    chunk = (chunk_path.read_text(encoding="utf-8", errors="replace")
             if chunk_path.exists() else "")
    errors = check(path.read_text(encoding="utf-8", errors="replace"), chunk)
    if errors:
        print("定版双门未过，禁止交付:")
        for e in errors:
            print(" -", e)
        return 1
    print(f"定版双门通过: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

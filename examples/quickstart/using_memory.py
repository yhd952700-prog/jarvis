"""
使用记忆系统 - Jarvis AI OS 快速入门示例

本示例演示 Jarvis AI OS 的记忆系统基础用法：
1. 工作记忆（Working Memory）- 短期注意力缓冲区
2. 情景记忆（Episodic Memory）- 经验序列的记录与回放
3. 如何添加、检索和搜索记忆

注：知识图谱面不在 ai.memory 另建——实体/关系/时序事实的唯一权威是
kernels/memory 的 MemoryKernel.store_fact/recall_facts（Space 作用域
fail-closed）；原手写 SemanticMemoryNetwork 已于 2026-12-19 删除。

运行方式：
    python examples/quickstart/using_memory.py
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))  # src.* 绝对导入

from ai.memory import (
    # 工作记忆
    WorkingMemory,
    WorkingMemoryItem,
    MemoryPriority,
    # 情景记忆
    EpisodicMemory,
    EpisodeOutcome,
)


# ======================================================================
# 第一部分：工作记忆（Working Memory）
# ======================================================================

def demo_working_memory():
    """
    演示工作记忆的基本用法。

    工作记忆就像"心理草稿本"，容量有限（默认 7 项），
    项目会随时间衰减，高优先级的项目会保留更久。

    类比人类记忆：
    - 工作记忆 ≈ 你现在正在想的事情
    - 容量限制 ≈ "7 ± 2" 法则（Miller's law）
    - 优先级 ≈ 注意力集中程度
    """
    print("=" * 60)
    print("  第一部分：工作记忆（Working Memory）")
    print("=" * 60)
    print()

    # ---- 创建工作记忆实例 ----
    # capacity 参数控制容量，默认 7
    wm = WorkingMemory(capacity=7)
    print(f"[1/5] 创建工作记忆，容量: {wm.capacity} 项")

    # ---- 添加记忆项 ----
    # 不同优先级的项目在工作记忆中保留的时间不同
    print("\n[2/5] 添加记忆项...")

    # 关键任务 - CRITICAL 优先级，不会被轻易清除
    wm.add(
        content="完成用户需求文档",
        item_type="goal",
        priority=MemoryPriority.CRITICAL,
        source="user",
        tags=["goal", "urgent"],
    )

    # 重要上下文 - HIGH 优先级
    wm.add(
        content="项目截止日期：本周五",
        item_type="fact",
        priority=MemoryPriority.HIGH,
        source="system",
        tags=["deadline", "project"],
    )

    # 普通信息 - MEDIUM 优先级
    wm.add(
        content="用户喜欢简洁的设计风格",
        item_type="fact",
        priority=MemoryPriority.MEDIUM,
        source="user_profile",
        tags=["preference", "design"],
    )

    # 临时信息 - LOW 优先级，可能会被挤出
    wm.add(
        content="上次会议提到了性能优化",
        item_type="thought",
        priority=MemoryPriority.LOW,
        source="meeting_notes",
        tags=["meeting", "performance"],
    )

    # 转瞬即逝的信息 - FLEETING 优先级
    wm.add(
        content="用户喝了一杯咖啡",
        item_type="sensory",
        priority=MemoryPriority.FLEETING,
        source="observation",
        tags=["trivial"],
    )

    print(f"       当前记忆项数: {wm.item_count} / {wm.capacity}")

    # ---- 读取记忆项 ----
    # 按类型获取
    print("\n[3/5] 读取记忆项...")
    goals = wm.get_by_type("goal")
    for item in goals:
        print(f"       目标: {item.content} (优先级: {item.priority.value})")

    # 按标签搜索
    project_items = wm.get_by_tag("project")
    print(f"\n       含 'project' 标签的项: {len(project_items)} 个")

    # ---- 访问记忆（会更新 last_accessed）----
    # 每次访问都会"刷新"记忆，延缓衰减
    print("\n[4/5] 访问记忆项（刷新激活度）...")
    all_items = wm.active_items()
    for item in all_items[:3]:
        accessed = wm.get(item.id)
        if accessed:
            print(f"       访问: {accessed.content[:30]}... "
                  f"(激活度: {accessed.activation:.2f})")

    # ---- 模拟时间衰减 ----
    # 工作记忆中的项目会随时间衰减激活度
    print("\n[5/5] 模拟时间衰减后...")
    wm.decay()  # 手动触发衰减

    remaining = wm.active_items()
    print(f"       剩余记忆项: {len(remaining)} 个")
    for item in remaining:
        print(f"         - {item.content[:30]}... "
              f"(激活度: {item.activation:.2f}, 优先级: {item.priority.value})")

    print()
    return wm


# ======================================================================
# 第二部分：情景记忆（Episodic Memory）
# ======================================================================

def demo_episodic_memory():
    """
    演示情景记忆的基本用法。

    情景记忆存储"经验序列"（一次任务的目标、事件、结果与教训），
    之后可按相似目标检索、回放学习。
    """
    print("=" * 60)
    print("  第二部分：情景记忆（Episodic Memory）")
    print("=" * 60)
    print()

    mem = EpisodicMemory()
    print("[1/4] 创建情景记忆")

    print("\n[2/4] 记录一次经验...")
    episode = mem.start_episode("评估 Python 做 Web 后端", tags=["python", "web"])
    mem.add_event(episode.id, "action", "核查 Django/Flask 生态与部署方式")
    mem.add_event(episode.id, "result", "框架成熟、社区支持好")
    mem.finish_episode(
        episode.id,
        EpisodeOutcome.SUCCESS,
        lessons=["Python 适合 Web 后端快速开发与原型验证"],
    )
    print(f"       已记录 {mem.episode_count} 个情景")

    print("\n[3/4] 按相似目标检索...")
    for similar in mem.find_similar("Python Web"):
        print(f"       - {similar.goal}（结果: {similar.outcome.value}）")

    print("\n[4/4] 提取教训...")
    for lesson, _importance in mem.get_all_lessons():
        print(f"       - {lesson}")

    print()
    return mem


# ======================================================================
# 第三部分：记忆系统的实际应用场景
# ======================================================================

def demo_memory_in_practice():
    """
    演示如何在实际场景中使用记忆系统。

    一个典型的 Agent 工作流：
    1. 接收任务，放入工作记忆
    2. 从情景记忆检索相似经验
    3. 推理过程中更新工作记忆
    4. 将重要结果记入情景记忆
    """
    print("=" * 60)
    print("  第三部分：实际应用场景")
    print("=" * 60)
    print()

    wm = WorkingMemory(capacity=10)
    episodic = EpisodicMemory()
    past = episodic.start_episode("评估 Python 做 Web 后端", tags=["python", "web"])
    episodic.finish_episode(
        past.id,
        EpisodeOutcome.SUCCESS,
        lessons=["Django/Flask 生态成熟，开发效率高"],
    )

    print("场景：用户询问关于 Python Web 开发的问题")
    print()

    print("[1/4] 用户问题进入工作记忆")
    wm.add(
        content="Python 适合做 Web 后端开发吗？",
        item_type="task",
        priority=MemoryPriority.CRITICAL,
        source="user",
        tags=["question", "python", "web"],
    )

    print("\n[2/4] 从情景记忆检索相似经验...")
    for similar in episodic.find_similar("Python Web"):
        for lesson in similar.lessons:
            wm.add(
                content=lesson,
                item_type="fact",
                priority=MemoryPriority.MEDIUM,
                source="episodic_memory",
                tags=["lesson"],
            )
    print(f"       工作记忆中现在有 {wm.item_count} 项")

    print("\n[3/4] 推理过程中更新工作记忆...")
    wm.add(
        content="Python 有成熟的 Web 框架（Django, Flask）",
        item_type="thought",
        priority=MemoryPriority.HIGH,
        source="reasoning",
        tags=["conclusion", "framework"],
    )

    print("\n[4/4] 生成答案，记入情景记忆...")
    answer = ("是的，Python 非常适合 Web 后端开发。"
              "它拥有成熟的生态系统，包括 Django、Flask 等流行框架，"
              "开发效率高，社区支持好。")
    print(f"       答案: {answer}")
    episode = episodic.start_episode("回答 Python Web 后端问题", tags=["python", "web"])
    episodic.add_event(episode.id, "result", answer)
    episodic.finish_episode(episode.id, EpisodeOutcome.SUCCESS, lessons=[answer])
    print(f"       新经验已记入情景记忆 (ID: {episode.id})")

    print()
    print("=" * 60)
    print("  记忆系统总结")
    print("=" * 60)
    print("""
  工作记忆 (Working Memory)   - 短期、容量有限、用于活跃思考
  情景记忆 (Episodic Memory)  - 经验序列、结果与教训、可回放检索
  知识图谱 (Knowledge Graph)  - kernels/memory MemoryKernel 唯一权威

  典型流程：
    输入 → 工作记忆 → 检索情景记忆 → 推理 → 输出
                        ↓
                   重要结果记入情景记忆
""")


def main():
    """运行所有记忆系统示例。"""
    print("\n" + "█" * 60)
    print("  Jarvis AI OS - 记忆系统快速入门")
    print("█" * 60)
    print()

    try:
        # 第一部分：工作记忆
        demo_working_memory()

        # 第二部分：情景记忆
        demo_episodic_memory()

        # 第三部分：实际应用
        demo_memory_in_practice()

        print("✅ 记忆系统示例运行完成！")
        print("   接下来可以查看 multi_agent_team.py 了解多智能体协作。")

    except Exception as e:
        print(f"\n❌ 运行出错: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

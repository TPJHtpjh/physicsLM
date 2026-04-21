"""
PhysicsLM 日常语言→专业解释翻译模块

用户故事: US-1.2 - 跨学科研究者用日常语言描述现象获取专业解释

功能:
  1. 日常语言→量子力学术语映射
  2. 现象→物理概念关联
  3. 双层解释：通俗描述 + 专业表述
  4. 概念桥接：从用户熟悉领域引入量子概念

技术方案:
  - 基于规则的术语映射表
  - 现象-概念关联图
  - 与US-1.1知识图谱联动
"""

import re
from dataclasses import dataclass
from typing import Optional


# ============================================================
# 日常语言→专业术语映射
# ============================================================

DAILY_TO_PROFESSIONAL = {
    # 叠加与概率
    "同时存在两个状态": {"concept": "量子叠加", "explanation": "量子系统可以同时处于多个本征态的叠加，|ψ⟩=α|0⟩+β|1⟩"},
    "处于多个位置": {"concept": "波函数叠加", "explanation": "粒子没有确定位置，其波函数是各位置态的叠加"},
    "不确定在哪里": {"concept": "位置不确定性", "explanation": "Δx·Δp≥ℏ/2，位置和动量不能同时确定"},
    "概率性的": {"concept": "玻恩概率诠释", "explanation": "|ψ(x)|²给出在位置x处找到粒子的概率密度"},

    # 纠缠
    "远距离关联": {"concept": "量子纠缠", "explanation": "纠缠粒子间的关联不依赖距离，违反贝尔不等式"},
    "心灵感应": {"concept": "量子非局域性", "explanation": "EPR佯谬——量子力学中的非局域关联，但不可传递信息"},
    "瞬间影响": {"concept": "量子非局域关联", "explanation": "测量一个纠缠粒子立即确定另一个的状态（但不可超光速通信）"},

    # 测量
    "看一眼就变了": {"concept": "波函数坍缩", "explanation": "测量使波函数从叠加态坍缩到某一本征态"},
    "观测改变结果": {"concept": "观测者效应", "explanation": "测量过程不可避免地干扰量子系统"},
    "不测量就不知道": {"concept": "量子不确定性", "explanation": "未被测量的量子系统不具有确定的经典性质"},

    # 隧穿
    "穿墙而过": {"concept": "量子隧穿", "explanation": "粒子可以穿过经典力学禁止的势垒区域"},
    "越狱": {"concept": "势垒隧穿", "explanation": "粒子以指数衰减的概率穿越有限宽度的势垒"},

    # 能级
    "跳跃": {"concept": "量子跃迁", "explanation": "电子在离散能级间的非连续跃迁，吸收或释放光子"},
    "台阶式": {"concept": "能量量子化", "explanation": "束缚态粒子的能量只能取离散值E_n"},
    "不能连续变化": {"concept": "量子化", "explanation": "某些物理量只能取离散值，不能连续变化"},

    # 自旋
    "内在旋转": {"concept": "自旋", "explanation": "粒子的内禀角动量，与空间旋转无关，是纯粹的量子性质"},
    "像陀螺": {"concept": "角动量", "explanation": "量子角动量类似经典旋转，但只能取离散值√(l(l+1))ℏ"},

    # 波粒二象性
    "既是波又是粒子": {"concept": "波粒二象性", "explanation": "量子客体同时具有波动性和粒子性，取决于观测方式"},
    "像水波": {"concept": "物质波", "explanation": "德布罗意假设：λ=h/p，任何粒子都有波动性"},
    "干涉条纹": {"concept": "量子干涉", "explanation": "双缝实验中概率幅的叠加产生干涉图样"},
}


# ============================================================
# 现象→概念关联
# ============================================================

PHENOMENON_MAPPING = {
    "双缝实验": {
        "concepts": ["波粒二象性", "量子叠加", "量子干涉", "测量坍缩"],
        "daily_description": "一个粒子同时通过两条缝",
        "professional_explanation": "单个粒子的波函数同时通过双缝，产生概率幅干涉；测量路径则干涉消失",
    },
    "薛定谔的猫": {
        "concepts": ["量子叠加", "波函数坍缩", "量子退相干"],
        "daily_description": "猫既死又活",
        "professional_explanation": "宏观猫与微观量子态纠缠形成叠加态|死⟩+|活⟩，退相干使叠加消失",
    },
    "量子计算机": {
        "concepts": ["量子叠加", "量子纠缠", "量子门"],
        "daily_description": "同时计算所有可能",
        "professional_explanation": "量子比特|0⟩和|1⟩的叠加使量子计算机并行处理2ⁿ个态",
    },
    "太阳发光": {
        "concepts": ["量子隧穿", "聚变反应", "势垒穿透"],
        "daily_description": "太阳中心的质子能量不够却发生了聚变",
        "professional_explanation": "质子通过量子隧穿穿过库仑势垒，使聚变在较低温度下也能发生",
    },
    "原子光谱": {
        "concepts": ["能量量子化", "量子跃迁", "玻尔模型"],
        "daily_description": "原子只发出特定颜色的光",
        "professional_explanation": "电子在离散能级间跃迁，发射光子能量ΔE=E₂-E₁=hν",
    },
}


@dataclass
class TranslationResult:
    """翻译结果"""
    original_text: str          # 用户原始输入
    matched_concept: str        # 匹配的专业概念
    professional_term: str      # 专业术语
    daily_explanation: str      # 通俗解释
    professional_explanation: str  # 专业表述
    bridging_analogy: str       # 桥接类比（从用户领域引入）
    related_phenomena: list     # 相关现象
    confidence: float = 0.0     # 匹配置信度


class DailyLanguageTranslator:
    """日常语言→量子力学专业解释翻译器"""

    def translate(self, user_input: str) -> TranslationResult:
        """
        将日常语言翻译为量子力学专业解释

        Args:
            user_input: 用户用日常语言描述的现象或问题

        Returns:
            TranslationResult: 翻译结果
        """
        # 1. 尝试日常语言关键词匹配
        best_match = None
        best_score = 0

        for daily_phrase, info in DAILY_TO_PROFESSIONAL.items():
            # 计算匹配分数
            if daily_phrase in user_input:
                score = len(daily_phrase) / len(user_input) + 0.5  # 长短语优先
                if score > best_score:
                    best_score = score
                    best_match = info
            elif self._partial_match(daily_phrase, user_input):
                score = 0.3
                if score > best_score:
                    best_score = score
                    best_match = info

        # 2. 尝试现象关键词匹配
        phenomenon = None
        for phen_name, phen_info in PHENOMENON_MAPPING.items():
            if phen_name in user_input or any(c in user_input for c in phen_info["concepts"]):
                phenomenon = phen_name
                if not best_match:
                    best_match = {
                        "concept": phen_info["concepts"][0],
                        "explanation": phen_info["professional_explanation"],
                    }
                    best_score = 0.4
                break

        # 3. 构建结果
        if best_match:
            daily_exp = self._generate_daily_explanation(best_match["concept"])
            analogy = self._generate_bridging_analogy(best_match["concept"])
            related = self._find_related_phenomena(best_match["concept"])

            return TranslationResult(
                original_text=user_input,
                matched_concept=best_match["concept"],
                professional_term=best_match["concept"],
                daily_explanation=daily_exp,
                professional_explanation=best_match["explanation"],
                bridging_analogy=analogy,
                related_phenomena=related,
                confidence=min(best_score + 0.3, 1.0),
            )

        # 未匹配
        return TranslationResult(
            original_text=user_input,
            matched_concept="未识别",
            professional_term="未识别",
            daily_explanation="请尝试用更具体的语言描述你观察到的现象，比如'粒子同时处于多个位置'或'穿墙而过'。",
            professional_explanation="",
            bridging_analogy="",
            related_phenomena=[],
            confidence=0.1,
        )

    def _partial_match(self, phrase: str, text: str) -> bool:
        """部分匹配：短语中的关键字符是否出现在文本中"""
        chars = set(phrase)
        text_chars = set(text)
        overlap = len(chars & text_chars) / max(len(chars), 1)
        return overlap > 0.6

    def _generate_daily_explanation(self, concept: str) -> str:
        """生成通俗解释"""
        analogies = {
            "量子叠加": "想象一枚旋转中的硬币——在落地之前，它既不是正面也不是反面，而是两者的叠加。量子叠加态就像这枚旋转的硬币，只有'观察'（测量）时才会确定结果。",
            "量子纠缠": "想象一对魔法骰子——无论相距多远，掷出其中一个时，另一个必然显示对应的面。量子纠缠就是这样一种超越距离的关联。",
            "波函数坍缩": "就像旋转的硬币被拍到桌面——从叠加态'啪'地变成确定的一面。测量使量子态从多种可能坍缩为一种现实。",
            "量子隧穿": "经典世界中你不可能穿过一堵墙，但在量子世界中，粒子有一定概率'穿墙而过'——就像你有一定概率出现在墙的另一边。",
            "量子不确定性": "就像拍照时不能同时完美捕捉运动和位置——快门快则位置清晰但运动模糊，快门慢则相反。量子力学中位置和动量也类似地不可兼得。",
            "能量量子化": "楼梯vs斜坡——经典世界的能量像斜坡可以取任意值，量子世界的能量像楼梯只能站在特定台阶上。",
            "自旋": "自旋不是真正的旋转！它是粒子的一种内禀属性，就像电子天生带有的一种'标签'，没有经典对应。",
            "波粒二象性": "就像圆柱体——从侧面看是矩形（粒子性），从上面看是圆形（波动性）。同一客体的不同侧面，取决于你如何观察。",
            "量子干涉": "两束水波相遇——波峰叠波峰则增强，波峰叠波谷则抵消。量子概率幅也会这样相互干涉。",
            "量子跃迁": "电子不会'经过'中间能量值——就像走楼梯时直接从第1级跳到第3级，而不是滑过去。跃迁过程是瞬时的。",
        }
        return analogies.get(concept, f"量子力学中的{concept}——微观世界独有的奇特现象。")

    def _generate_bridging_analogy(self, concept: str) -> str:
        """从用户可能熟悉的领域生成桥接类比"""
        domain_analogies = {
            "量子叠加": "💻 计算机类比：经典比特只能是0或1，量子比特可以是α|0⟩+β|1⟩的叠加——同时编码0和1",
            "量子纠缠": "🔗 密码学类比：纠缠粒子对可用于量子密钥分发（QKD），任何窃听都会破坏纠缠态被立即发现",
            "量子隧穿": "🔒 安全类比：经典粒子被墙挡住，量子粒子有概率'穿透'——这就是闪存和扫描隧道显微镜的原理",
            "量子不确定性": "📊 统计学类比：就像标准差和均值不能同时无限精确——互补量之间存在此消彼长的关系",
            "能量量子化": "🎵 音乐类比：弦乐器只能发出特定频率的泛音（驻波条件），量子系统也是'驻波'决定离散能级",
        }
        return domain_analogies.get(concept, "")

    def _find_related_phenomena(self, concept: str) -> list[str]:
        """查找与概念相关的日常现象"""
        related = []
        for phen_name, phen_info in PHENOMENON_MAPPING.items():
            if concept in phen_info["concepts"]:
                related.append(phen_name)
        return related

    def format_result(self, result: TranslationResult) -> str:
        """格式化翻译结果为Markdown"""
        lines = []

        lines.append(f"### 🔄 日常语言→专业解释\n")
        lines.append(f"**你的描述**：{result.original_text}\n")

        if result.matched_concept != "未识别":
            lines.append(f"**对应概念**：{result.professional_term}\n")
            lines.append(f"**💡 通俗理解**：{result.daily_explanation}\n")
            lines.append(f"**📐 专业表述**：{result.professional_explanation}\n")

            if result.bridging_analogy:
                lines.append(f"**🌉 领域桥接**：{result.bridging_analogy}\n")

            if result.related_phenomena:
                lines.append(f"**🔍 相关现象**：{', '.join(result.related_phenomena)}\n")
        else:
            lines.append(result.daily_explanation)

        return "\n".join(lines)


def main():
    """命令行测试"""
    translator = DailyLanguageTranslator()

    test_inputs = [
        "为什么粒子能同时处于多个位置？",
        "量子纠缠是不是就像心灵感应？",
        "电子怎么会穿墙而过？",
        "薛定谔的猫是什么意思？",
        "原子光谱为什么是分立的？",
    ]

    for inp in test_inputs:
        result = translator.translate(inp)
        output = translator.format_result(result)
        print(output)
        print("=" * 60)


if __name__ == "__main__":
    main()

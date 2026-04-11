"""
PhysicsLM 量子力学知识问答模块

用户故事: US-1.1 - 物理学生输入量子力学概念问题获得准确的文字解释

功能:
  1. 量子力学概念知识问答
  2. 分层解释（科普/进阶/专业）
  3. 相关概念推荐
  4. 对话历史管理

技术方案:
  - 基于微调后的小型语言模型（Qwen2-7B LoRA）
  - 使用 transformers 推理引擎
  - 支持多轮对话上下文
  - 提示词工程约束输出质量
"""

import json
import re
from pathlib import Path
from dataclasses import dataclass
from typing import Optional


# ============================================================
# 提示词模板
# ============================================================

SYSTEM_PROMPT = """你是一个精通量子力学的物理小模型 PhysicsLM。你的任务是准确、清晰地回答量子力学相关问题。

请遵循以下规则：
1. 所有概念解释必须物理上准确，不得编造不存在的理论或公式
2. 数学公式使用 LaTeX 格式输出，行内公式用 $...$，独立公式用 $$...$$
3. 回答结构清晰，先给出核心定义，再展开详细解释
4. 如果问题超出量子力学范畴，明确告知用户
5. 对于不确定的内容，标注"需进一步验证"而非猜测"""

LEVEL_TEMPLATES = {
    "introductory": """请以通俗易懂的方式回答，面向没有物理背景的读者：
- 使用类比和日常例子帮助理解
- 避免复杂的数学推导
- 重点解释物理直觉和核心思想""",

    "intermediate": """请以大学物理本科生的理解水平回答：
- 包含必要的数学表达和公式
- 解释公式的物理含义
- 连接不同概念之间的关联""",

    "advanced": """请以研究生/科研工作者的专业水平回答：
- 使用严谨的数学语言和Dirac符号
- 包含推导过程和证明思路
- 指出适用条件、近似假设和前沿研究方向""",
}

FOLLOW_UP_PROMPT = """基于上述回答，你可能还想了解：
- {related1}
- {related2}
你可以继续追问以深入理解。"""


# ============================================================
# 量子力学知识图谱（简化版）
# ============================================================

KNOWLEDGE_GRAPH = {
    "波函数": {
        "definition": "描述量子系统状态的复值函数 ψ(x,t)",
        "related": ["薛定谔方程", "概率幅", "量子态", "归一化"],
        "formulas": ["$|\\psi(x,t)|^2$ 表示概率密度", "$\\int |\\psi|^2 dx = 1$"],
    },
    "薛定谔方程": {
        "definition": "描述量子系统时间演化的基本方程",
        "related": ["波函数", "哈密顿算符", "定态", "含时微扰"],
        "formulas": ["$i\\hbar\\frac{\\partial}{\\partial t}|\\psi\\rangle = \\hat{H}|\\psi\\rangle$"],
    },
    "哈密顿算符": {
        "definition": "对应系统总能量的厄米算符",
        "related": ["薛定谔方程", "本征值", "势能", "动能算符"],
        "formulas": ["$\\hat{H} = -\\frac{\\hbar^2}{2m}\\nabla^2 + V(\\mathbf{r})$"],
    },
    "自旋": {
        "definition": "粒子的内禀角动量，无经典对应",
        "related": ["角动量", "泡利矩阵", "斯特恩-盖拉赫实验", "自旋统计定理"],
        "formulas": ["$[\\hat{S}_i, \\hat{S}_j] = i\\hbar\\epsilon_{ijk}\\hat{S}_k$"],
    },
    "量子态叠加": {
        "definition": "量子系统可以同时处于多个本征态的线性叠加",
        "related": ["波函数", "测量坍缩", "相干性", "量子计算"],
        "formulas": ["$|\\psi\\rangle = \\alpha|0\\rangle + \\beta|1\\rangle$"],
    },
    "量子纠缠": {
        "definition": "两个或多个粒子之间的非经典关联",
        "related": ["贝尔不等式", "EPR佯谬", "量子信息", "张量积"],
        "formulas": ["$|\\Psi\\rangle = \\frac{1}{\\sqrt{2}}(|00\\rangle + |11\\rangle)$"],
    },
    "测不准原理": {
        "definition": "一对共轭可观测量不能同时具有确定值",
        "related": ["对易关系", "波函数", "算符", "量子测量"],
        "formulas": ["$\\Delta x \\cdot \\Delta p \\geq \\frac{\\hbar}{2}$"],
    },
    "算符": {
        "definition": "作用在希尔伯特空间上的线性映射，对应物理可观测量",
        "related": ["本征值方程", "对易关系", "哈密顿算符", "厄米算符"],
        "formulas": ["$\\hat{A}|\\psi\\rangle = a|\\psi\\rangle$"],
    },
    "微扰理论": {
        "definition": "处理哈密顿量含小项的近似方法",
        "related": ["哈密顿算符", "能级修正", "波函数修正", "简并微扰"],
        "formulas": ["$E_n \\approx E_n^{(0)} + \\langle n^{(0)}|\\hat{H}'|n^{(0)}\\rangle$"],
    },
    "势阱": {
        "definition": "粒子被限制在有限空间区域内运动的势场",
        "related": ["波函数", "边界条件", "能级量子化", "谐振子"],
        "formulas": ["$E_n = \\frac{n^2\\pi^2\\hbar^2}{2mL^2}$ (无限深势阱)"],
    },
    "谐振子": {
        "definition": "最基本的一维量子力学精确可解模型",
        "related": ["势阱", "升降算符", "零点能", "产生湮灭算符"],
        "formulas": ["$E_n = (n+\\frac{1}{2})\\hbar\\omega$"],
    },
    "角动量": {
        "definition": "描述旋转对称性的量子力学可观测量",
        "related": ["自旋", "轨道角动量", "球谐函数", " Clebsch-Gordan系数"],
        "formulas": ["$\\hat{L}^2|l,m\\rangle = l(l+1)\\hbar^2|l,m\\rangle$"],
    },
}


@dataclass
class Message:
    """对话消息"""
    role: str     # system / user / assistant
    content: str


@dataclass
class QAResponse:
    """问答响应"""
    answer: str                   # 模型回答
    level: str                    # 解释层级
    related_concepts: list        # 相关概念
    formulas: list                # 涉及的公式
    confidence: float = 0.0       # 回答置信度
    model_name: str = ""          # 使用的模型


class PhysicsQAModel:
    """量子力学知识问答模型"""

    def __init__(self, model_path: Optional[str] = None, device: str = "auto"):
        self.model = None
        self.tokenizer = None
        self.model_path = model_path
        self.device = device
        self.conversation_history: list[Message] = []

    def load_model(self, model_path: Optional[str] = None):
        """加载微调后的模型"""
        from transformers import AutoModelForCausalLM, AutoTokenizer
        import torch

        path = model_path or self.model_path
        if not path:
            raise ValueError("请指定模型路径")

        print(f"[PhysicsQA] 正在加载模型: {path}")

        self.tokenizer = AutoTokenizer.from_pretrained(
            path, trust_remote_code=True
        )
        self.model = AutoModelForCausalLM.from_pretrained(
            path,
            device_map=self.device,
            torch_dtype=torch.float16,
            trust_remote_code=True,
        )
        self.model.eval()
        print(f"[PhysicsQA] 模型加载完成，设备: {self.model.device}")

    def _build_messages(self, question: str, level: str = "intermediate") -> list[dict]:
        """构建对话消息列表"""
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
        ]

        # 添加历史对话
        for msg in self.conversation_history[-6:]:  # 保留最近3轮
            messages.append({"role": msg.role, "content": msg.content})

        # 构建用户消息（含解释层级）
        level_instruction = LEVEL_TEMPLATES.get(level, "")
        user_content = f"{level_instruction}\n\n问题：{question}" if level_instruction else question
        messages.append({"role": "user", "content": user_content})

        return messages

    def ask(self, question: str, level: str = "intermediate",
            max_new_tokens: int = 1024, temperature: float = 0.7) -> QAResponse:
        """
        向模型提问

        Args:
            question: 量子力学问题
            level: 解释层级 (introductory/intermediate/advanced)
            max_new_tokens: 最大生成token数
            temperature: 生成温度

        Returns:
            QAResponse: 问答响应
        """
        if self.model is None:
            # 无模型时，基于知识图谱给出基础回答
            return self._knowledge_graph_answer(question, level)

        messages = self._build_messages(question, level)
        text = self.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )

        import torch
        inputs = self.tokenizer(text, return_tensors="pt").to(self.model.device)

        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                temperature=temperature,
                top_p=0.9,
                do_sample=True,
                repetition_penalty=1.1,
            )

        response_ids = outputs[0][inputs["input_ids"].shape[1]:]
        answer = self.tokenizer.decode(response_ids, skip_special_tokens=True)

        # 更新对话历史
        self.conversation_history.append(Message(role="user", content=question))
        self.conversation_history.append(Message(role="assistant", content=answer))

        # 提取相关概念
        related = self._find_related_concepts(question + answer)

        return QAResponse(
            answer=answer,
            level=level,
            related_concepts=related,
            formulas=self._extract_formulas(answer),
            confidence=0.8,  # TODO: 基于模型输出计算
            model_name=self.model_path or "knowledge_graph",
        )

    def _knowledge_graph_answer(self, question: str, level: str) -> QAResponse:
        """基于知识图谱的基础问答（无模型时的后备方案）"""
        matched_concepts = []
        question_lower = question.lower()

        for concept, info in KNOWLEDGE_GRAPH.items():
            if concept in question or any(
                keyword in question for keyword in concept
            ):
                matched_concepts.append((concept, info))

        if not matched_concepts:
            # 尝试模糊匹配
            for concept, info in KNOWLEDGE_GRAPH.items():
                for related in info["related"]:
                    if related in question:
                        matched_concepts.append((concept, info))
                        break

        if matched_concepts:
            concept, info = matched_concepts[0]
            answer = f"**{concept}**：{info['definition']}\n\n"
            answer += "**关键公式**：\n"
            for f in info["formulas"]:
                answer += f"  - {f}\n"
            answer += f"\n**相关概念**：{', '.join(info['related'])}"

            return QAResponse(
                answer=answer,
                level=level,
                related_concepts=info["related"],
                formulas=info["formulas"],
                confidence=0.6,
                model_name="knowledge_graph_fallback",
            )

        return QAResponse(
            answer="抱歉，我无法在知识图谱中找到与您问题匹配的概念。请尝试使用更具体的量子力学术语提问。",
            level=level,
            related_concepts=[],
            formulas=[],
            confidence=0.1,
            model_name="knowledge_graph_fallback",
        )

    def _find_related_concepts(self, text: str) -> list[str]:
        """从文本中识别相关量子力学概念"""
        found = []
        for concept in KNOWLEDGE_GRAPH:
            if concept in text:
                found.append(concept)
        return found[:5]  # 最多返回5个

    def _extract_formulas(self, text: str) -> list[str]:
        """从回答中提取LaTeX公式"""
        formulas = []
        # 提取 $$...$$ 公式
        display = re.findall(r'\$\$(.+?)\$\$', text, re.DOTALL)
        formulas.extend(display)
        # 提取 $...$ 公式
        inline = re.findall(r'(?<!\$)\$(?!\$)(.+?)(?<!\$)\$(?!\$)', text)
        formulas.extend(inline)
        return formulas

    def reset_conversation(self):
        """重置对话历史"""
        self.conversation_history = []


def main():
    """命令行交互式问答"""
    import argparse

    parser = argparse.ArgumentParser(description="PhysicsLM 量子力学知识问答")
    parser.add_argument("--model", default=None, help="微调模型路径")
    parser.add_argument("--device", default="auto", help="推理设备")
    parser.add_argument("--level", default="intermediate",
                        choices=["introductory", "intermediate", "advanced"],
                        help="解释层级")

    args = parser.parse_args()

    qa = PhysicsQAModel(model_path=args.model, device=args.device)

    if args.model:
        qa.load_model()

    print("=== PhysicsLM 量子力学知识问答 ===")
    print(f"解释层级: {args.level}")
    print("输入 'quit' 退出, 'reset' 重置对话, 'level <级别>' 切换层级\n")

    level = args.level
    while True:
        try:
            question = input("👤 ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见！")
            break

        if not question:
            continue
        if question.lower() == "quit":
            print("再见！")
            break
        if question.lower() == "reset":
            qa.reset_conversation()
            print("对话已重置\n")
            continue
        if question.lower().startswith("level "):
            level = question.split()[1]
            print(f"切换到 {level} 层级\n")
            continue

        response = qa.ask(question, level=level)

        print(f"\n🤖 {response.answer}")
        if response.related_concepts:
            print(f"\n📎 相关概念: {', '.join(response.related_concepts)}")
        print(f"📊 置信度: {response.confidence:.0%}\n")


if __name__ == "__main__":
    main()

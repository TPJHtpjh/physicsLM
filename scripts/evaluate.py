"""
PhysicsLM 模型评测脚本

功能:
  1. 加载评测数据集
  2. 运行模型推理
  3. 自动评分与统计
  4. 生成评测报告

评测维度:
  - 概念准确性：回答是否物理正确
  - 公式正确性：LaTeX公式是否正确
  - 完整性：回答是否涵盖关键要点
"""

import json
import re
from pathlib import Path
from dataclasses import dataclass
from typing import Optional


@dataclass
class EvalSample:
    """一条评测样本"""
    question: str
    reference: str           # 参考答案
    category: str            # 类别: concept/calculation/derivation
    difficulty: str          # 难度
    key_points: list         # 关键要点（评分用）


@dataclass
class EvalResult:
    """一条评测结果"""
    question: str
    model_answer: str
    reference: str
    accuracy_score: float    # 准确性 [0, 1]
    formula_score: float     # 公式正确性 [0, 1]
    completeness_score: float  # 完整性 [0, 1]
    overall_score: float     # 综合得分 [0, 1]


# 评测基准数据集
EVAL_SAMPLES = [
    EvalSample(
        question="什么是波函数？它的物理含义是什么？",
        reference="波函数ψ(x,t)是描述量子系统状态的复值函数，其模平方|ψ(x,t)|²表示在位置x处找到粒子的概率密度。波函数满足归一化条件∫|ψ|²dx=1。",
        category="concept",
        difficulty="easy",
        key_points=["波函数", "复值函数", "概率密度", "|ψ|²", "归一化"],
    ),
    EvalSample(
        question="薛定谔方程的一般形式是什么？",
        reference="含时薛定谔方程：iℏ∂ψ/∂t = Ĥψ，其中Ĥ是哈密顿算符。定态薛定谔方程：Ĥψ = Eψ。",
        category="concept",
        difficulty="medium",
        key_points=["iℏ", "含时", "哈密顿算符", "定态", "Ĥψ = Eψ"],
    ),
    EvalSample(
        question="计算一维无限深势阱的能级。",
        reference="E_n = n²π²ℏ²/(2mL²)，n=1,2,3,...，本征函数ψ_n(x) = √(2/L)sin(nπx/L)。",
        category="calculation",
        difficulty="medium",
        key_points=["E_n", "n²", "π²ℏ²", "2mL²", "本征函数"],
    ),
    EvalSample(
        question="什么是量子纠缠？举例说明。",
        reference="量子纠缠是指两个或多个粒子之间的非经典关联，对一个粒子的测量会瞬间影响另一个粒子的状态。典型例子是Bell态：|Ψ⟩=(|00⟩+|11⟩)/√2。",
        category="concept",
        difficulty="medium",
        key_points=["非经典关联", "测量", "Bell态", "瞬时", "不可分离"],
    ),
    EvalSample(
        question="位置和动量算符的对易关系是什么？",
        reference="[x̂, p̂] = iℏ，这是海森堡测不准原理的数学根源，由此可推出ΔxΔp≥ℏ/2。",
        category="calculation",
        difficulty="easy",
        key_points=["[x̂, p̂]", "iℏ", "测不准原理", "ΔxΔp"],
    ),
]


class PhysicsEvaluator:
    """物理模型评测器"""

    def __init__(self, model_path: Optional[str] = None):
        self.model_path = model_path

    def evaluate_sample(self, sample: EvalSample, model_answer: str) -> EvalResult:
        """评测单条样本"""
        # 关键要点覆盖率
        completeness = self._score_completeness(model_answer, sample.key_points)

        # 公式正确性（检测LaTeX公式是否与参考一致）
        formula = self._score_formulas(model_answer, sample.reference)

        # 准确性（简化：基于关键词匹配 + 否定词检测）
        accuracy = self._score_accuracy(model_answer, sample.reference)

        overall = 0.4 * accuracy + 0.3 * formula + 0.3 * completeness

        return EvalResult(
            question=sample.question,
            model_answer=model_answer,
            reference=sample.reference,
            accuracy_score=round(accuracy, 3),
            formula_score=round(formula, 3),
            completeness_score=round(completeness, 3),
            overall_score=round(overall, 3),
        )

    def _score_completeness(self, answer: str, key_points: list) -> float:
        """评分：关键要点覆盖度"""
        if not key_points:
            return 1.0

        covered = sum(1 for kp in key_points if kp in answer)
        return covered / len(key_points)

    def _score_formulas(self, answer: str, reference: str) -> float:
        """评分：公式正确性"""
        # 提取答案中的公式
        answer_formulas = set(re.findall(r'\$([^\$]+)\$', answer))
        ref_formulas = set(re.findall(r'\$([^\$]+)\$', reference))

        if not ref_formulas:
            return 1.0  # 无公式要求
        if not answer_formulas:
            return 0.0  # 应有公式但未输出

        overlap = len(answer_formulas & ref_formulas)
        return overlap / len(ref_formulas)

    def _score_accuracy(self, answer: str, reference: str) -> float:
        """评分：准确性（基于n-gram重叠的简化方法）"""
        # 提取核心术语
        answer_terms = set(re.findall(r'[\u4e00-\u9fff]+|[a-zA-Z]+', answer))
        ref_terms = set(re.findall(r'[\u4e00-\u9fff]+|[a-zA-Z]+', reference))

        if not ref_terms:
            return 1.0
        if not answer_terms:
            return 0.0

        overlap = len(answer_terms & ref_terms)
        return min(overlap / len(ref_terms), 1.0)

    def run_evaluation(self, samples: list[EvalSample] = None) -> dict:
        """运行完整评测"""
        samples = samples or EVAL_SAMPLES
        results = []

        for sample in samples:
            # TODO: 实际运行模型推理
            # 此处用知识图谱后备方案
            from src.qa.physics_qa import PhysicsQAModel
            qa = PhysicsQAModel()
            response = qa.ask(sample.question)

            result = self.evaluate_sample(sample, response.answer)
            results.append(result)

        # 汇总统计
        if not results:
            return {}

        avg_accuracy = sum(r.accuracy_score for r in results) / len(results)
        avg_formula = sum(r.formula_score for r in results) / len(results)
        avg_completeness = sum(r.completeness_score for r in results) / len(results)
        avg_overall = sum(r.overall_score for r in results) / len(results)

        report = {
            "total_samples": len(results),
            "avg_accuracy": round(avg_accuracy, 3),
            "avg_formula_score": round(avg_formula, 3),
            "avg_completeness": round(avg_completeness, 3),
            "avg_overall": round(avg_overall, 3),
            "results": [
                {
                    "question": r.question[:50] + "...",
                    "overall": r.overall_score,
                    "accuracy": r.accuracy_score,
                    "formula": r.formula_score,
                    "completeness": r.completeness_score,
                }
                for r in results
            ],
        }

        return report


def main():
    """命令行入口"""
    evaluator = PhysicsEvaluator()
    report = evaluator.run_evaluation()

    print("=== PhysicsLM 评测报告 ===\n")
    print(f"总样本数: {report['total_samples']}")
    print(f"平均准确性: {report['avg_accuracy']:.1%}")
    print(f"平均公式得分: {report['avg_formula_score']:.1%}")
    print(f"平均完整度: {report['avg_completeness']:.1%}")
    print(f"综合得分: {report['avg_overall']:.1%}")

    print("\n--- 逐题详情 ---")
    for r in report["results"]:
        print(f"  {r['question']}")
        print(f"    综合: {r['overall']:.1%} | 准确: {r['accuracy']:.1%} | "
              f"公式: {r['formula']:.1%} | 完整: {r['completeness']:.1%}")


if __name__ == "__main__":
    main()

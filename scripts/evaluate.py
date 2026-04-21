"""
PhysicsLM 自动评测脚本（Sprint 2 改进版）

用户故事: US-3.3 - 开发者使用项目提供的评测数据集和自动评测脚本验证模型效果

功能:
  1. PhysicsBench 评测数据集（概念+计算+日常语言）
  2. 多维度自动评分（准确性/完整性/格式/置信度）
  3. 评测报告生成（Markdown格式）
  4. Sprint 1→Sprint 2 对比追踪
"""

import json
import re
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Optional
from datetime import datetime


# ============================================================
# PhysicsBench 评测数据集（Sprint 2 扩展版）
# ============================================================

EVAL_DATASET = {
    # ---- 概念问答 (US-1.1) ----
    "concept": [
        {
            "id": "C01", "question": "什么是波函数？",
            "reference_keywords": ["波函数", "复值函数", "概率密度", "ψ", "归一化"],
            "reference_formulas": ["|ψ|²"],
            "category": "concept_basic",
        },
        {
            "id": "C02", "question": "薛定谔方程描述了什么？",
            "reference_keywords": ["时间演化", "哈密顿算符", "Ĥ", "本征值"],
            "reference_formulas": ["iℏ", "∂/∂t"],
            "category": "concept_basic",
        },
        {
            "id": "C03", "question": "什么是测不准原理？",
            "reference_keywords": ["共轭可观测量", "不确定度", "Δx", "Δp", "ℏ/2"],
            "reference_formulas": ["Δx·Δp"],
            "category": "concept_basic",
        },
        {
            "id": "C04", "question": "解释量子纠缠",
            "reference_keywords": ["非经典关联", "贝尔不等式", "EPR", "不可分离"],
            "reference_formulas": ["|Ψ⟩", "1/√2"],
            "category": "concept_intermediate",
        },
    ],

    # ---- 计算推导 (US-2.1) ----
    "computation": [
        {
            "id": "M01", "question": "求解一维无限深势阱的能级和波函数",
            "expected_type": "infinite_well",
            "reference_keywords": ["E_n", "n²", "π²ℏ²", "2mL²", "ψ_n", "sin"],
            "reference_formulas": ["n²π²ℏ²/(2mL²)", "√(2/L)sin(nπx/L)"],
            "must_have_steps": ["薛定谔方程", "边界条件", "归一化"],
            "category": "calculation_basic",
        },
        {
            "id": "M02", "question": "计算一维谐振子的能量本征值",
            "expected_type": "harmonic_oscillator",
            "reference_keywords": ["E_n", "(n+1/2)", "ℏω", "升降算符"],
            "reference_formulas": ["(n+½)ℏω"],
            "must_have_steps": ["哈密顿量", "升降算符", "本征值"],
            "category": "calculation_basic",
        },
        {
            "id": "M03", "question": "用微扰论计算能级的一阶修正",
            "expected_type": "perturbation",
            "reference_keywords": ["H'", "一阶修正", "⟨n|H'|n⟩", "期望值"],
            "reference_formulas": ["⟨n⁽⁰⁾|Ĥ'|n⁽⁰⁾⟩"],
            "must_have_steps": ["分解哈密顿量", "一阶修正公式"],
            "category": "calculation_intermediate",
        },
    ],

    # ---- 日常语言翻译 (US-1.2) ----
    "daily_language": [
        {
            "id": "D01", "question": "为什么粒子能穿墙而过？",
            "expected_concept": "量子隧穿",
            "reference_keywords": ["隧穿", "势垒", "概率", "穿透"],
            "category": "daily_basic",
        },
        {
            "id": "D02", "question": "量子纠缠是不是就像心灵感应？",
            "expected_concept": "量子纠缠",
            "reference_keywords": ["纠缠", "非局域", "关联", "贝尔不等式"],
            "category": "daily_basic",
        },
        {
            "id": "D03", "question": "原子为什么只发特定颜色的光？",
            "expected_concept": "能量量子化",
            "reference_keywords": ["量子化", "能级", "跃迁", "离散"],
            "category": "daily_basic",
        },
    ],
}


@dataclass
class EvalEntry:
    """一条评测结果"""
    sample_id: str
    question: str
    model_output: str
    scores: dict          # {"accuracy": float, "completeness": float, "format": float}
    overall: float
    passed: bool


class PhysicsBench:
    """PhysicsBench 评测引擎"""

    def __init__(self):
        self.results: list[EvalEntry] = []

    def evaluate_concept(self, sample: dict, model_output: str) -> EvalEntry:
        """评测概念问答"""
        ref_keywords = sample.get("reference_keywords", [])
        ref_formulas = sample.get("reference_formulas", [])

        # 关键词覆盖度
        keyword_hits = sum(1 for kw in ref_keywords if kw in model_output)
        accuracy = keyword_hits / len(ref_keywords) if ref_keywords else 0

        # 公式正确性
        formula_hits = sum(1 for f in ref_formulas if f in model_output)
        formula_score = formula_hits / len(ref_formulas) if ref_formulas else 1.0

        # 格式检查（是否有LaTeX）
        has_latex = bool(re.search(r'\$.*\$', model_output))
        format_score = 1.0 if has_latex else 0.5

        # 综合得分
        overall = 0.4 * accuracy + 0.3 * formula_score + 0.3 * format_score

        return EvalEntry(
            sample_id=sample["id"],
            question=sample["question"],
            model_output=model_output[:200],
            scores={"accuracy": round(accuracy, 3), "formula": round(formula_score, 3),
                    "format": round(format_score, 3)},
            overall=round(overall, 3),
            passed=overall >= 0.6,
        )

    def evaluate_computation(self, sample: dict, model_output: str) -> EvalEntry:
        """评测计算推导"""
        ref_keywords = sample.get("reference_keywords", [])
        must_have_steps = sample.get("must_have_steps", [])

        # 关键词覆盖度
        keyword_hits = sum(1 for kw in ref_keywords if kw in model_output)
        accuracy = keyword_hits / len(ref_keywords) if ref_keywords else 0

        # 步骤完整性
        step_hits = sum(1 for step in must_have_steps if step in model_output)
        completeness = step_hits / len(must_have_steps) if must_have_steps else 1.0

        # 格式：是否有分步骤结构
        has_steps = bool(re.search(r'(步骤|Step|Step|\d+\.)', model_output, re.IGNORECASE))
        format_score = 1.0 if has_steps else 0.5

        overall = 0.4 * accuracy + 0.4 * completeness + 0.2 * format_score

        return EvalEntry(
            sample_id=sample["id"],
            question=sample["question"],
            model_output=model_output[:200],
            scores={"accuracy": round(accuracy, 3), "completeness": round(completeness, 3),
                    "format": round(format_score, 3)},
            overall=round(overall, 3),
            passed=overall >= 0.6,
        )

    def evaluate_daily_language(self, sample: dict, model_output: str) -> EvalEntry:
        """评测日常语言翻译"""
        expected_concept = sample.get("expected_concept", "")
        ref_keywords = sample.get("reference_keywords", [])

        # 概念匹配
        concept_match = expected_concept in model_output
        accuracy = 1.0 if concept_match else 0.0

        # 关键词覆盖
        keyword_hits = sum(1 for kw in ref_keywords if kw in model_output)
        completeness = keyword_hits / len(ref_keywords) if ref_keywords else 0

        # 是否有双层解释（通俗+专业）
        has_daily = any(w in model_output for w in ["想象", "就像", "类比", "好比"])
        has_pro = any(w in model_output for w in ["本征", "算符", "矩阵", "态矢", "ℏ"])
        format_score = 1.0 if (has_daily and has_pro) else (0.5 if (has_daily or has_pro) else 0.0)

        overall = 0.4 * accuracy + 0.3 * completeness + 0.3 * format_score

        return EvalEntry(
            sample_id=sample["id"],
            question=sample["question"],
            model_output=model_output[:200],
            scores={"accuracy": round(accuracy, 3), "completeness": round(completeness, 3),
                    "format": round(format_score, 3)},
            overall=round(overall, 3),
            passed=overall >= 0.6,
        )

    def run_full_evaluation(self) -> dict:
        """运行完整评测"""
        all_results = []

        # 概念问答评测
        for sample in EVAL_DATASET["concept"]:
            from src.qa.physics_qa import PhysicsQAModel
            qa = PhysicsQAModel()
            response = qa.ask(sample["question"])
            result = self.evaluate_concept(sample, response.answer)
            all_results.append(result)

        # 计算推导评测
        for sample in EVAL_DATASET["computation"]:
            from src.computation.solver import ComputationEngine
            engine = ComputationEngine()
            derivation = engine.solve(sample["question"])
            output = engine.format_derivation(derivation)
            result = self.evaluate_computation(sample, output)
            all_results.append(result)

        # 日常语言评测
        for sample in EVAL_DATASET["daily_language"]:
            from src.qa.daily_translator import DailyLanguageTranslator
            translator = DailyLanguageTranslator()
            translation = translator.translate(sample["question"])
            output = translator.format_result(translation)
            result = self.evaluate_daily_language(sample, output)
            all_results.append(result)

        self.results = all_results

        # 汇总统计
        total = len(all_results)
        passed = sum(1 for r in all_results if r.passed)
        avg_overall = sum(r.overall for r in all_results) / total if total else 0

        # 按类别统计
        by_category = {}
        for r in all_results:
            cat = r.sample_id[0]  # C/M/D
            if cat not in by_category:
                by_category[cat] = {"count": 0, "passed": 0, "total_score": 0}
            by_category[cat]["count"] += 1
            by_category[cat]["passed"] += int(r.passed)
            by_category[cat]["total_score"] += r.overall

        report = {
            "timestamp": datetime.now().isoformat(),
            "total_samples": total,
            "passed": passed,
            "pass_rate": round(passed / total, 3) if total else 0,
            "avg_overall": round(avg_overall, 3),
            "by_category": {
                k: {
                    "name": {"C": "概念问答", "M": "计算推导", "D": "日常语言"}.get(k, k),
                    "count": v["count"],
                    "pass_rate": round(v["passed"] / v["count"], 3),
                    "avg_score": round(v["total_score"] / v["count"], 3),
                }
                for k, v in by_category.items()
            },
            "details": [
                {
                    "id": r.sample_id,
                    "question": r.question[:40],
                    "scores": r.scores,
                    "overall": r.overall,
                    "passed": r.passed,
                }
                for r in all_results
            ],
        }

        return report

    def format_report(self, report: dict) -> str:
        """格式化评测报告"""
        lines = [
            "# PhysicsBench 评测报告",
            f"\n> 评测时间: {report['timestamp']}",
            f"> 样本数: {report['total_samples']} | 通过: {report['passed']} | 通过率: {report['pass_rate']:.1%}",
            f"> 平均得分: {report['avg_overall']:.1%}\n",
        ]

        lines.append("## 分类别统计\n")
        lines.append("| 类别 | 样本数 | 通过率 | 平均分 |")
        lines.append("|------|--------|--------|--------|")
        for cat, info in report["by_category"].items():
            lines.append(f"| {info['name']} | {info['count']} | {info['pass_rate']:.1%} | {info['avg_score']:.1%} |")

        lines.append("\n## 逐题详情\n")
        lines.append("| ID | 问题 | 准确性 | 完整性 | 格式 | 综合 | 通过 |")
        lines.append("|----|------|--------|--------|------|------|------|")
        for d in report["details"]:
            scores = d["scores"]
            score_strs = [f"{v:.1%}" for v in scores.values()]
            lines.append(f"| {d['id']} | {d['question']}... | {' | '.join(score_strs)} | {d['overall']:.1%} | {'✅' if d['passed'] else '❌'} |")

        return "\n".join(lines)


def main():
    """命令行入口"""
    bench = PhysicsBench()
    report = bench.run_full_evaluation()
    print(bench.format_report(report))

    # 保存JSON
    output_path = Path("data/processed/eval_report.json")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"\n报告已保存至: {output_path}")


if __name__ == "__main__":
    main()

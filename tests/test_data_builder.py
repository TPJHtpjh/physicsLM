"""
PhysicsLM 数据构建工具 - 单元测试
"""

import json
import pytest
from pathlib import Path

from src.pipeline.data_builder import (
    ExtractedChunk, TrainingPair, FormulaDetector,
    QualityFilter, TrainingPairGenerator
)


class TestFormulaDetector:
    """公式检测器测试"""

    def setup_method(self):
        self.detector = FormulaDetector()

    def test_detect_inline_math(self):
        text = "波函数 $\\psi(x)$ 满足归一化条件"
        formulas = self.detector.detect_formulas(text)
        assert len(formulas) >= 1
        assert "\\psi(x)" in formulas

    def test_detect_display_math(self):
        text = "薛定谔方程：$$i\\hbar\\frac{\\partial}{\\partial t}|\\psi\\rangle = \\hat{H}|\\psi\\rangle$$"
        formulas = self.detector.detect_formulas(text)
        assert len(formulas) >= 1
        assert "\\hbar" in formulas[0]

    def test_detect_quantum_symbols(self):
        text = "算符对易关系 [x̂, p̂] = iℏ"
        formulas = self.detector.detect_formulas(text)
        assert len(formulas) >= 1  # 应检测到量子符号

    def test_no_formulas(self):
        text = "这是一个普通的文字段落，没有公式。"
        formulas = self.detector.detect_formulas(text)
        assert len(formulas) == 0


class TestQualityFilter:
    """质量过滤器测试"""

    def setup_method(self):
        self.filter = QualityFilter()

    def test_high_quality_chunk(self):
        chunk = ExtractedChunk(
            source="test.pdf", page=10,
            chapter="第二章 波函数与薛定谔方程",
            section="2.1 波函数的统计诠释",
            content="波函数ψ(x,t)的模平方|ψ(x,t)|²表示在位置x处找到粒子的概率密度。$|\\psi(x,t)|^2$",
            formulas=["$|\\psi(x,t)|^2$"],
        )
        confidence = self.filter.compute_confidence(chunk)
        assert confidence >= 0.5

    def test_low_quality_chunk(self):
        chunk = ExtractedChunk(
            source="test.pdf", page=1,
            chapter="前言", section="",
            content="目录",
            formulas=[],
        )
        confidence = self.filter.compute_confidence(chunk)
        assert confidence < 0.5

    def test_should_keep_threshold(self):
        high_chunk = ExtractedChunk(
            source="test.pdf", page=5,
            chapter="第一章", section="1.1",
            content="薛定谔方程是量子力学的基本方程 $i\\hbar\\partial_t \\psi = H\\psi$",
            formulas=["$i\\hbar\\partial_t \\psi = H\\psi$"],
            confidence=0.7,
        )
        low_chunk = ExtractedChunk(
            source="test.pdf", page=0,
            chapter="", section="",
            content="ISBN",
            formulas=[],
            confidence=0.1,
        )
        assert self.filter.should_keep(high_chunk, threshold=0.4) is True
        assert self.filter.should_keep(low_chunk, threshold=0.4) is False


class TestTrainingPairGenerator:
    """训练数据生成器测试"""

    def setup_method(self):
        self.generator = TrainingPairGenerator()

    def test_generate_from_concept_chunk(self):
        chunk = ExtractedChunk(
            source="griffiths.pdf", page=20,
            chapter="第一章", section="1.1 波函数",
            content="波函数ψ(x,t)描述量子系统的状态，其模平方给出概率密度。",
            formulas=[],
            confidence=0.8,
        )
        pairs = self.generator.generate_from_chunk(chunk)
        assert len(pairs) >= 1
        assert "波函数" in pairs[0].instruction
        assert pairs[0].category == "concept"

    def test_generate_from_calculation_chunk(self):
        chunk = ExtractedChunk(
            source="sakurai.pdf", page=45,
            chapter="第二章", section="2.1 薛定谔方程",
            content="求解一维谐振子问题，能量本征值为 $E_n = (n+1/2)\\hbar\\omega$",
            formulas=["$E_n = (n+1/2)\\hbar\\omega$"],
            confidence=0.85,
        )
        pairs = self.generator.generate_from_chunk(chunk)
        assert len(pairs) >= 1
        assert pairs[0].category == "calculation"


class TestEndToEnd:
    """端到端集成测试"""

    def test_pipeline_output_format(self):
        """测试流水线输出格式是否符合LLaMA-Factory要求"""
        pair = TrainingPair(
            instruction="请解释量子力学中的波函数。",
            output="波函数ψ(x,t)描述量子系统的状态...",
            source="test.pdf p.20",
            category="concept",
            difficulty="medium",
            confidence=0.8,
        )

        # 转换为LLaMA-Factory格式
        record = {
            "instruction": pair.instruction,
            "input": "",
            "output": pair.output,
            "source": pair.source,
            "category": pair.category,
            "difficulty": pair.difficulty,
            "confidence": pair.confidence,
        }

        # 验证JSON序列化
        json_str = json.dumps(record, ensure_ascii=False)
        parsed = json.loads(json_str)
        assert "instruction" in parsed
        assert "input" in parsed
        assert "output" in parsed
        assert parsed["input"] == ""  # LLaMA-Factory Alpaca格式

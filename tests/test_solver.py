"""
PhysicsLM 计算推导引擎 - 单元测试
"""

import pytest
from src.computation.solver import (
    ComputationEngine, ProblemType, DerivationResult,
    ResultVerifier, PROBLEM_KEYWORDS, SOLUTION_TEMPLATES
)


class TestProblemClassification:
    """题型识别测试"""

    def setup_method(self):
        self.engine = ComputationEngine()

    def test_infinite_well(self):
        assert self.engine.classify_problem("求解一维无限深势阱的能级") == ProblemType.INFINITE_WELL

    def test_harmonic_oscillator(self):
        assert self.engine.classify_problem("计算谐振子的能量本征值") == ProblemType.HARMONIC_OSCILLATOR

    def test_perturbation(self):
        assert self.engine.classify_problem("用微扰论计算能级修正") == ProblemType.PERTURBATION

    def test_spin(self):
        assert self.engine.classify_problem("计算自旋算符的本征值") == ProblemType.SPIN

    def test_general(self):
        assert self.engine.classify_problem("今天天气怎么样") == ProblemType.GENERAL

    def test_delta_potential(self):
        assert self.engine.classify_problem("求解δ势阱的束缚态") == ProblemType.DELTA_POTENTIAL

    def test_angular_momentum(self):
        assert self.engine.classify_problem("计算角动量L²的本征值") == ProblemType.ANGULAR_MOMENTUM


class TestDerivationSteps:
    """推导步骤完整性测试"""

    def setup_method(self):
        self.engine = ComputationEngine()

    def test_infinite_well_has_5_steps(self):
        result = self.engine.solve("求解一维无限深势阱的能级和波函数")
        assert len(result.steps) >= 5

    def test_infinite_well_has_key_step(self):
        result = self.engine.solve("求解一维无限深势阱的能级和波函数")
        assert any(step.is_key_step for step in result.steps)

    def test_harmonic_oscillator_has_steps(self):
        result = self.engine.solve("计算一维谐振子的能量本征值")
        assert len(result.steps) >= 3

    def test_perturbation_has_steps(self):
        result = self.engine.solve("用微扰论计算能级的一阶修正")
        assert len(result.steps) >= 3

    def test_general_problem_returns_result(self):
        result = self.engine.solve("计算氢原子的基态能量")
        assert result is not None
        assert len(result.steps) >= 1


class TestDerivationContent:
    """推导内容正确性测试"""

    def setup_method(self):
        self.engine = ComputationEngine()

    def test_infinite_well_contains_energy_formula(self):
        result = self.engine.solve("求解一维无限深势阱")
        assert "n^2" in result.final_answer or "n²" in result.final_answer

    def test_harmonic_oscillator_contains_half_hbar_omega(self):
        result = self.engine.solve("计算谐振子能量")
        assert "hbar" in result.final_answer or "ℏ" in result.final_answer

    def test_infinite_well_has_assumptions(self):
        result = self.engine.solve("求解一维无限深势阱")
        assert len(result.assumptions) > 0

    def test_infinite_well_has_validity(self):
        result = self.engine.solve("求解一维无限深势阱")
        assert len(result.validity_conditions) > 0

    def test_steps_have_physical_basis(self):
        result = self.engine.solve("求解一维无限深势阱")
        for step in result.steps:
            assert step.physical_basis  # 每步都有物理依据


class TestResultVerifier:
    """结果验证器测试"""

    def setup_method(self):
        self.verifier = ResultVerifier()

    def test_dimensional_check_energy(self):
        result = self.verifier.check_dimensional_consistency(
            r"E_n = \frac{n^2\pi^2\hbar^2}{2mL^2}", "energy"
        )
        assert result["consistent"] is True

    def test_dimensional_check_fail(self):
        result = self.verifier.check_dimensional_consistency(
            "这是一个文字描述", "energy"
        )
        assert result["consistent"] is False

    def test_limit_check_n_squared(self):
        result = self.verifier.check_limit_behavior(
            r"E_n = n^{2}", [{"variable": "n", "tendency": "∞", "expected": "能量趋于∞"}]
        )
        assert len(result) > 0
        assert result[0]["passed"] is True


class TestFormatDerivation:
    """推导格式化输出测试"""

    def setup_method(self):
        self.engine = ComputationEngine()

    def test_format_produces_markdown(self):
        result = self.engine.solve("求解一维无限深势阱")
        output = self.engine.format_derivation(result)
        assert "计算推导" in output
        assert "最终结果" in output
        assert "物理假设" in output

    def test_format_contains_all_sections(self):
        result = self.engine.solve("计算谐振子能量")
        output = self.engine.format_derivation(result)
        assert "推导过程" in output
        assert "适用条件" in output or "物理假设" in output

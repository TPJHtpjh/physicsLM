"""
PhysicsLM LaTeX格式化模块 - 单元测试
"""

import pytest
from src.computation.latex_formatter import LaTeXFormatter, LaTeXValidator


class TestLaTeXValidator:
    """LaTeX校验器测试"""

    def setup_method(self):
        self.validator = LaTeXValidator()

    def test_valid_formula(self):
        latex = r"\hat{H}|\psi\rangle = E|\psi\rangle"
        is_valid, errors = self.validator.validate(latex)
        assert is_valid is True
        assert len(errors) == 0

    def test_unclosed_brace(self):
        latex = r"\frac{a}{b"
        is_valid, errors = self.validator.validate(latex)
        assert is_valid is False
        assert len(errors) > 0

    def test_complex_valid_formula(self):
        latex = r"i\hbar\frac{\partial}{\partial t}|\psi\rangle = \hat{H}|\psi\rangle"
        is_valid, errors = self.validator.validate(latex)
        assert is_valid is True


class TestLaTeXFormatter:
    """LaTeX格式化器测试"""

    def setup_method(self):
        self.formatter = LaTeXFormatter()

    def test_fix_unescaped_psi(self):
        text = "波函数psi满足归一化条件"
        result = self.formatter.format_output(text)
        assert "\\psi" in result

    def test_fix_bra_ket_notation(self):
        text = "|ψ> 表示右矢"
        result = self.formatter.format_output(text)
        assert "\\rangle" in result

    def test_extract_display_formulas(self):
        text = "薛定谔方程：$$i\\hbar\\frac{\\partial}{\\partial t}\\psi = H\\psi$$"
        formulas = self.formatter.extract_formulas(text)
        assert len(formulas) >= 1
        assert formulas[0].display is True

    def test_extract_inline_formulas(self):
        text = "能量为 $E_n = n^2\\pi^2\\hbar^2/(2mL^2)$"
        formulas = self.formatter.extract_formulas(text)
        assert len(formulas) >= 1
        assert formulas[0].display is False

    def test_to_unicode_conversion(self):
        latex = r"\hbar \psi \nabla"
        result = self.formatter.to_unicode(latex)
        assert "ℏ" in result
        assert "ψ" in result
        assert "∇" in result

    def test_fraction_to_unicode(self):
        latex = r"\frac{a}{b}"
        result = self.formatter.to_unicode(latex)
        assert "a/b" in result

    def test_full_formatting_pipeline(self):
        """完整格式化流程测试"""
        text = "薛定谔方程为 iℏ∂ψ/∂t = Ĥψ"
        result = self.formatter.format_output(text)
        # 应包含LaTeX格式化后的公式
        assert "$" in result or "\\hbar" in result


class TestQuantumFormulas:
    """量子力学典型公式格式化测试"""

    def setup_method(self):
        self.formatter = LaTeXFormatter()

    def test_infinite_well(self):
        """无限深势阱能级"""
        text = "无限深势阱的能级为 $E_n = \\frac{n^2\\pi^2\\hbar^2}{2mL^2}$"
        formulas = self.formatter.extract_formulas(text)
        assert len(formulas) >= 1
        assert formulas[0].valid is True

    def test_harmonic_oscillator(self):
        """谐振子能级"""
        text = "谐振子能级 $$E_n = (n+\\frac{1}{2})\\hbar\\omega$$"
        formulas = self.formatter.extract_formulas(text)
        assert len(formulas) >= 1
        assert formulas[0].display is True

    def test_commutation_relation(self):
        """对易关系"""
        text = "位置动量对易关系 $[\\hat{x}, \\hat{p}] = i\\hbar$"
        formulas = self.formatter.extract_formulas(text)
        assert len(formulas) >= 1

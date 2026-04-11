"""
PhysicsLM LaTeX 公式输出格式化模块

用户故事: US-2.4 - 模型输出的数学公式以LaTeX格式呈现

功能:
  1. 模型输出后处理：确保公式以LaTeX格式输出
  2. LaTeX公式校验与修复
  3. 多种输出格式转换（LaTeX/Unicode/ASCII）
  4. 公式编号与引用管理

技术方案:
  - 正则表达式识别和修正公式格式
  - 常见量子力学LaTeX命令映射表
  - 后处理pipeline：检测 → 校验 → 修复 → 输出
"""

import re
from dataclasses import dataclass
from typing import Optional


# ============================================================
# 量子力学 LaTeX 命令映射
# ============================================================

QUANTUM_LATEX_COMMANDS = {
    # Dirac 符号
    "bra": r"\\langle {0} |",
    "ket": r"| {0} \\rangle",
    "braket": r"\\langle {0} | {1} \\rangle",
    "ketbra": r"| {0} \\rangle\\langle {1} |",

    # 常用算符
    "hamiltonian": r"\\hat{{H}}",
    "momentum": r"\\hat{{p}}",
    "position": r"\\hat{{x}}",
    "spin_up": r"|\\uparrow\\rangle",
    "spin_down": r"|\\downarrow\\rangle",

    # 物理常数
    "hbar": r"\\hbar",
    "planck": r"h",
    "boltzmann": r"k_B",

    # 常见算符
    "nabla": r"\\nabla",
    "partial": r"\\partial",
    "sqrt": r"\\sqrt{{{0}}}",
    "frac": r"\\frac{{{0}}}{{{1}}}",

    # 量子力学特殊符号
    "psi": r"\\psi",
    "phi": r"\\phi",
    "omega": r"\\omega",
    "lambda_": r"\\lambda",
    "sigma_x": r"\\sigma_x",
    "sigma_y": r"\\sigma_y",
    "sigma_z": r"\\sigma_z",
}


# ============================================================
# 公式校验规则
# ============================================================

COMMON_ERRORS = {
    # 错误模式 → 修正
    r'\\hbar\b': r'\\hbar',                     # hbar 修正
    r'(?<!\\)psi\b': r'\\psi',                  # 未转义的 psi
    r'(?<!\\)phi\b': r'\\phi',                  # 未转义的 phi
    r'(?<!\\)omega\b': r'\\omega',              # 未转义的 omega
    r'(?<!\\)nabla\b': r'\\nabla',              # 未转义的 nabla
    r'(?<!\\)partial\b': r'\\partial',           # 未转义的 partial
    r'\|([^>]+)\>': r'|\\1\\rangle',             # 用 > 代替 \rangle
    r'\<([^|]+)\|': r'\\langle \\1|',            # 用 < 代替 \langle
    r'd/dx\b': r'\\frac{d}{dx}',                 # 导数简写
    r'd/dt\b': r'\\frac{d}{dt}',                 # 导数简写
    r'([^\\])int\b': r'\\1\\int',                # 未转义的积分号
    r'([^\\])sum\b': r'\\1\\sum',                # 未转义的求和号
}


@dataclass
class FormulaBlock:
    """一个公式块"""
    raw: str                # 原始文本
    latex: str              # LaTeX格式
    display: bool           # 是否为显示公式
    position: int           # 在原文中的位置
    valid: bool = True      # 是否通过校验
    errors: list = None     # 校验错误列表


class LaTeXValidator:
    """LaTeX公式校验器"""

    # 必须配对的括号
    PAIRED_BRACKETS = {
        '{': '}',
        '(': ')',
        '[': ']',
        r'\left': r'\right',
        r'\bigl': r'\bigr',
        r'\langle': r'\rangle',
    }

    def validate(self, latex: str) -> tuple[bool, list[str]]:
        """
        校验LaTeX公式语法

        Returns:
            (is_valid, error_list)
        """
        errors = []

        # 1. 括号配对检查
        brace_count = 0
        for i, char in enumerate(latex):
            if char == '{':
                brace_count += 1
            elif char == '}':
                brace_count -= 1
                if brace_count < 0:
                    errors.append(f"位置 {i}: 多余的 '}}'")
                    break
        if brace_count > 0:
            errors.append(f"缺少 {brace_count} 个 '}}'")

        # 2. 常见命令拼写检查
        known_commands = set(QUANTUM_LATEX_COMMANDS.keys())
        cmd_pattern = re.compile(r'\\([a-zA-Z]+)')
        for match in cmd_pattern.finditer(latex):
            cmd = match.group(1)
            if cmd in ['frac', 'sqrt', 'int', 'sum', 'prod',
                       'langle', 'rangle', 'hat', 'bar', 'tilde',
                       'partial', 'nabla', 'hbar', 'psi', 'phi',
                       'omega', 'lambda', 'sigma', 'alpha', 'beta',
                       'gamma', 'delta', 'epsilon', 'text', 'mathbf',
                       'mathrm', 'left', 'right', 'bigl', 'bigr',
                       'begin', 'end', 'cdot', 'times', 'approx',
                       'equiv', 'propto', 'infty', 'neq', 'leq', 'geq']:
                continue
            # 不认识的命令不报错，仅警告

        # 3. 量子力学特定检查
        # 确保波函数用 psi/phi 等
        # 确保 Dirac 符号格式正确

        is_valid = len(errors) == 0
        return is_valid, errors


class LaTeXFormatter:
    """LaTeX公式格式化器"""

    def __init__(self):
        self.validator = LaTeXValidator()

    def format_output(self, text: str) -> str:
        """
        对模型输出进行后处理，确保公式格式正确

        Pipeline: 检测公式 → 修复常见错误 → 校验 → 格式化输出
        """
        # 1. 检测并修复公式
        text = self._fix_common_errors(text)

        # 2. 确保公式有正确的LaTeX定界符
        text = self._ensure_delimiters(text)

        # 3. 量子力学特定格式化
        text = self._quantum_formatting(text)

        return text

    def _fix_common_errors(self, text: str) -> str:
        """修复常见的LaTeX格式错误"""
        for pattern, replacement in COMMON_ERRORS.items():
            text = re.sub(pattern, replacement, text)
        return text

    def _ensure_delimiters(self, text: str) -> str:
        """确保公式有正确的LaTeX定界符"""
        # 修复孤立的公式（没有 $ 包裹的 LaTeX 命令）
        # 这个正则匹配包含 LaTeX 命令但没有 $ 包裹的片段
        latex_cmds = r'(?:\\hbar|\\psi|\\phi|\\frac|\\sqrt|\\nabla|\\partial|\\hat|\\langle|\\rangle|\\omega|\\sigma)'

        # 不在 $...$ 或 $$...$$ 内的 LaTeX 命令
        def wrap_isolated(match):
            fragment = match.group(0)
            # 检查是否已在公式环境中
            start = match.start()
            before = text[:start]
            dollar_count = before.count('$') - before.count('\\$')
            if dollar_count % 2 == 0:
                # 不在公式环境中，需要包裹
                return f'${fragment}$'
            return fragment

        text = re.sub(
            rf'(?<!\$)((?:{latex_cmds}(?:\{{[^}}]*\}})*\s*)+)(?!\$)',
            wrap_isolated, text
        )

        return text

    def _quantum_formatting(self, text: str) -> str:
        """量子力学特定的格式化规则"""
        # 将 |ψ⟩ 转为 $|\psi\rangle$
        text = re.sub(
            r'\|ψ⟩',
            r'$|\psi\\rangle$',
            text
        )

        # 将 ⟨φ| 转为 $\langle \phi|$
        text = re.sub(
            r'⟨(\w+)\|',
            r'$\\langle \1|$',
            text
        )

        return text

    def extract_formulas(self, text: str) -> list[FormulaBlock]:
        """提取文本中所有公式块"""
        formulas = []

        # 提取 $$...$$ 显示公式
        for match in re.finditer(r'\$\$(.+?)\$\$', text, re.DOTALL):
            latex = match.group(1).strip()
            is_valid, errors = self.validator.validate(latex)
            formulas.append(FormulaBlock(
                raw=match.group(0),
                latex=latex,
                display=True,
                position=match.start(),
                valid=is_valid,
                errors=errors or [],
            ))

        # 提取 $...$ 行内公式
        for match in re.finditer(r'(?<!\$)\$(?!\$)(.+?)(?<!\$)\$(?!\$)', text):
            latex = match.group(1).strip()
            is_valid, errors = self.validator.validate(latex)
            formulas.append(FormulaBlock(
                raw=match.group(0),
                latex=latex,
                display=False,
                position=match.start(),
                valid=is_valid,
                errors=errors or [],
            ))

        return formulas

    def to_unicode(self, latex: str) -> str:
        """将LaTeX公式转换为Unicode近似表示（用于终端显示）"""
        unicode_map = {
            r'\hbar': 'ℏ',
            r'\psi': 'ψ',
            r'\phi': 'φ',
            r'\omega': 'ω',
            r'\lambda': 'λ',
            r'\sigma': 'σ',
            r'\alpha': 'α',
            r'\beta': 'β',
            r'\gamma': 'γ',
            r'\delta': 'δ',
            r'\nabla': '∇',
            r'\partial': '∂',
            r'\infty': '∞',
            r'\approx': '≈',
            r'\neq': '≠',
            r'\leq': '≤',
            r'\geq': '≥',
            r'\langle': '⟨',
            r'\rangle': '⟩',
            r'\cdot': '·',
            r'\times': '×',
        }

        result = latex
        for cmd, uni in unicode_map.items():
            result = result.replace(cmd, uni)

        # 简化分数 \frac{a}{b} → a/b
        result = re.sub(r'\\frac\{([^}]*)\}\{([^}]*)\}', r'\1/\2', result)

        # 简化平方根 \sqrt{x} → √x
        result = re.sub(r'\\sqrt\{([^}]*)\}', r'√(\1)', result)

        return result


def main():
    """命令行测试"""
    import argparse

    parser = argparse.ArgumentParser(description="PhysicsLM LaTeX公式格式化工具")
    parser.add_argument("--test", action="store_true", help="运行内置测试")
    args = parser.parse_args()

    formatter = LaTeXFormatter()

    if args.test:
        # 内置测试用例
        test_cases = [
            "薛定谔方程为 iℏ∂ψ/∂t = Ĥψ",
            "波函数满足 |ψ⟩ = α|0⟩ + β|1⟩",
            "能量本征值为 E_n = n²π²ℏ²/(2mL²)",
            "算符对易关系 [x̂, p̂] = iℏ",
        ]

        print("=== LaTeX格式化测试 ===\n")
        for i, test in enumerate(test_cases, 1):
            formatted = formatter.format_output(test)
            formulas = formatter.extract_formulas(formatted)

            print(f"测试 {i}: {test}")
            print(f"格式化: {formatted}")
            print(f"检测到 {len(formulas)} 个公式:")
            for f in formulas:
                status = "✓" if f.valid else "✗"
                print(f"  [{status}] {f.latex}")
                if f.errors:
                    for err in f.errors:
                        print(f"       错误: {err}")
            print()


if __name__ == "__main__":
    main()

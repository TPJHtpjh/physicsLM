"""
PhysicsLM 日常语言翻译模块 - 单元测试
"""

import pytest
from src.qa.daily_translator import DailyLanguageTranslator, DAILY_TO_PROFESSIONAL


class TestDailyTranslation:
    """日常语言翻译测试"""

    def setup_method(self):
        self.translator = DailyLanguageTranslator()

    def test_translate_superposition(self):
        result = self.translator.translate("为什么粒子能同时存在两个状态？")
        assert result.matched_concept == "量子叠加"
        assert result.confidence > 0.3

    def test_translate_entanglement(self):
        result = self.translator.translate("量子纠缠是不是就像心灵感应？")
        assert result.matched_concept in ["量子纠缠", "量子非局域性"]

    def test_translate_tunneling(self):
        result = self.translator.translate("电子怎么会穿墙而过？")
        assert result.matched_concept in ["量子隧穿", "势垒隧穿"]

    def test_translate_uncertainty(self):
        result = self.translator.translate("为什么粒子的位置不确定在哪里？")
        assert "不确定性" in result.matched_concept or "不确定" in result.matched_concept

    def test_translate_quantization(self):
        result = self.translator.translate("能量为什么不能连续变化？")
        assert "量子化" in result.matched_concept

    def test_unrecognized_input(self):
        result = self.translator.translate("今天天气怎么样？")
        assert result.confidence < 0.5

    def test_result_has_daily_explanation(self):
        result = self.translator.translate("粒子同时处于多个位置")
        assert len(result.daily_explanation) > 10

    def test_result_has_professional_explanation(self):
        result = self.translator.translate("粒子同时处于多个位置")
        assert len(result.professional_explanation) > 0


class TestPhenomenonMapping:
    """现象映射测试"""

    def setup_method(self):
        self.translator = DailyLanguageTranslator()

    def test_double_slit(self):
        result = self.translator.translate("双缝实验是怎么回事？")
        assert result.related_phenomena != [] or "双缝" in result.professional_explanation

    def test_schrodinger_cat(self):
        result = self.translator.translate("薛定谔的猫是什么意思？")
        assert result.matched_concept != "未识别"


class TestFormatOutput:
    """输出格式测试"""

    def setup_method(self):
        self.translator = DailyLanguageTranslator()

    def test_format_has_sections(self):
        result = self.translator.translate("为什么粒子能穿墙而过？")
        output = self.translator.format_result(result)
        assert "通俗理解" in output or "💡" in output
        assert "专业表述" in output or "📐" in output

    def test_format_unrecognized(self):
        result = self.translator.translate("随便说说")
        output = self.translator.format_result(result)
        assert len(output) > 0  # 即使未匹配也有输出


class TestKeywordCoverage:
    """关键词映射覆盖度测试"""

    def test_at_least_10_mappings(self):
        assert len(DAILY_TO_PROFESSIONAL) >= 10

    def test_each_mapping_has_concept_and_explanation(self):
        for phrase, info in DAILY_TO_PROFESSIONAL.items():
            assert "concept" in info, f"'{phrase}' 缺少 concept"
            assert "explanation" in info, f"'{phrase}' 缺少 explanation"
            assert len(info["concept"]) > 0
            assert len(info["explanation"]) > 0

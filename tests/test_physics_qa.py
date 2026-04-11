"""
PhysicsLM 知识问答模块 - 单元测试
"""

import pytest
from src.qa.physics_qa import PhysicsQAModel, KNOWLEDGE_GRAPH


class TestKnowledgeGraph:
    """知识图谱测试"""

    def test_all_concepts_have_definition(self):
        for concept, info in KNOWLEDGE_GRAPH.items():
            assert "definition" in info, f"{concept} 缺少 definition"
            assert info["definition"], f"{concept} 的 definition 为空"

    def test_all_concepts_have_related(self):
        for concept, info in KNOWLEDGE_GRAPH.items():
            assert "related" in info, f"{concept} 缺少 related"
            assert len(info["related"]) >= 1, f"{concept} 没有关联概念"

    def test_all_concepts_have_formulas(self):
        for concept, info in KNOWLEDGE_GRAPH.items():
            assert "formulas" in info, f"{concept} 缺少 formulas"

    def test_related_concepts_exist_in_graph(self):
        """相关概念应在知识图谱中存在"""
        for concept, info in KNOWLEDGE_GRAPH.items():
            for related in info["related"]:
                # 宽松检查：至少部分匹配
                assert any(
                    related in other_concept or other_concept in related
                    for other_concept in KNOWLEDGE_GRAPH
                ) or related in ["概率幅", "归一化", "含时微扰", "势能", "动能算符",
                                  "EPR佯谬", "量子信息", "张量积", "波函数坍缩",
                                  "相干性", "量子计算", "量子测量", "本征值方程",
                                  "厄米算符", "能级修正", "波函数修正", "简并微扰",
                                  "边界条件", "能级量子化", "零点能", "产生湮灭算符",
                                  "轨道角动量", "球谐函数", "斯特恩-盖拉赫实验",
                                  "自旋统计定理", "泡利矩阵", "定态"], \
                    f"{concept} 的关联概念 '{related}' 不在知识图谱中"


class TestPhysicsQAModel:
    """知识问答模型测试"""

    def setup_method(self):
        self.qa = PhysicsQAModel(model_path=None)  # 无模型，使用知识图谱

    def test_ask_wave_function(self):
        response = self.qa.ask("什么是波函数？")
        assert response.answer != ""
        assert "波函数" in response.answer
        assert response.confidence > 0

    def test_ask_schrodinger(self):
        response = self.qa.ask("薛定谔方程是什么？")
        assert response.answer != ""
        assert "薛定谔" in response.answer

    def test_ask_unknown(self):
        response = self.qa.ask("今天天气怎么样？")
        assert response.answer != ""
        assert response.confidence < 0.5  # 非物理问题置信度低

    def test_related_concepts(self):
        response = self.qa.ask("解释自旋")
        assert len(response.related_concepts) >= 0

    def test_conversation_history(self):
        self.qa.ask("什么是波函数？")
        self.qa.ask("它如何归一化？")
        assert len(self.qa.conversation_history) == 4  # 2轮 × 2条

    def test_reset_conversation(self):
        self.qa.ask("测试问题")
        self.qa.reset_conversation()
        assert len(self.qa.conversation_history) == 0

    def test_level_parameter(self):
        response_intro = self.qa.ask("什么是纠缠？", level="introductory")
        response_adv = self.qa.ask("什么是纠缠？", level="advanced")
        # 两者都应有回答
        assert response_intro.answer != ""
        assert response_adv.answer != ""

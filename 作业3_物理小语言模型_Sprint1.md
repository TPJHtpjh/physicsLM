# 第3次作业：Sprint 1 — 物理小语言模型（个人报告）

> GitHub仓库：https://github.com/TPJHtpjh/physicsLM

## 一、个人承诺的用户故事与设计任务

我负责 **量子力学概念问答** 和 **LaTeX公式输出**：

|任务 |内容 |工时 |
|---|---|---|
|T-1.1-1~7 |提示词工程、知识图谱构建（13概念）、模型推理封装、图谱后备方案、概念推荐、CLI交互、单元测试 |16h |
|T-2.4-1~7 |LaTeX校验器、错误修复、定界符确保、Unicode转换、公式提取、量子公式模板、单元测试 |10h |

## 二、软件模块设计

### US-1.1 知识问答模块

采用**知识图谱+模型推理双轨架构**：通过System Prompt和分层模板（科普/进阶/专业）控制解释深度，多轮对话通过conversation_history管理上下文。

核心代码：`src/qa/physics_qa.py`
GitHub：https://github.com/TPJHtpjh/physicsLM/blob/master/src/qa/physics_qa.py

```py
class PhysicsQAModel:
    def ask(self, question, level="intermediate", max_new_tokens=1024) -> QAResponse
    def load_model(self, model_path)
    def reset_conversation(self)
```

知识图谱覆盖波函数、薛定谔方程、算符等13个核心概念，每个含定义、关联概念和典型公式。

### US-2.4 LaTeX公式输出模块

采用**后处理Pipeline**：模型原始输出 → 错误修复（未转义希腊字母、Dirac符号等）→ 定界符确保 → 量子格式化 → 校验 → 最终输出。不修改模型本身，通过正则匹配修复常见格式问题。

核心代码：`src/computation/latex_formatter.py`
GitHub：https://github.com/TPJHtpjh/physicsLM/blob/master/src/computation/latex_formatter.py

```py
class LaTeXFormatter:
    def format_output(self, text) -> str      # 后处理确保格式正确
    def extract_formulas(self, text) -> list  # 提取公式块
    def to_unicode(self, latex) -> str        # LaTeX→Unicode终端显示
```

### 测试

3个测试文件（tests/），覆盖知识图谱完整性、问答准确性、LaTeX校验、公式提取、量子力学典型公式等20+用例。

## 三、风险分析

|排名 |风险 |类别 |影响 |概率 |风险值 |应对 |
|---|---|---|---|---|---|---|
|1 |小模型数学推导能力不足 |技术 |5 |4 |20 |引入SymPy辅助；降级为步骤提示 |
|2 |团队缺乏量子力学背景 |项目 |4 |5 |20 |知识图谱由专家审核；规则+模型混合 |
|3 |US-2.1计算推导无法按时完成 |项目 |4 |4 |16 |拆分子任务；先一维后多维 |
|4 |模型输出含物理错误 |技术 |5 |3 |15 |人工抽检；低置信度标注提示 |
|5 |PDF公式提取质量不稳定 |技术 |3 |4 |12 |多工具交叉验证；低置信度转人工 |
|6 |GPU算力有限 |项目 |3 |4 |12 |QLoRA 4-bit量化；Colab免费GPU |
|7 |通用大模型缩小差异化 |商业 |4 |3 |12 |聚焦本地部署+隐私优势 |
|8 |微调数据集规模不足 |技术 |3 |3 |9 |数据增强；GPT-4辅助生成 |
|9 |目标用户群体较小 |商业 |3 |3 |9 |扩展至物理全领域；教育场景 |
|10 |教材版权限制数据来源 |商业 |2 |3 |6 |使用开放学术资源；自建QA数据 |



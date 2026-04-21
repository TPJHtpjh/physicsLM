# 第4次作业：Sprint 2 — 物理小语言模型（个人报告）

> GitHub仓库：https://github.com/TPJHtpjh/physicsLM

## 一、个人承担的任务

我负责 Sprint 2 中 **US-2.1（计算推导引擎，8SP）**、**US-1.2（日常语言→专业解释，3SP）** 的后端逻辑实现，以及 **US-3.3（评测脚本，5SP）** 的开发：

| 用户故事 | 任务 | 工时 |
|----------|------|------|
| US-2.1 | 题型识别器、SymPy符号计算求解器、推导步骤模板（势阱/谐振子/微扰）、结果验证器、格式化输出 | 12h |
| US-1.2 | 日常语言→专业术语映射（15条）、现象-概念关联图（5个）、双层解释生成（通俗+专业）、领域桥接类比 | 6h |
| US-3.3 | PhysicsBench评测数据集（10题）、多维度自动评分、分类别统计报告 | 4h |

## 二、小组会议参与

**Sprint 1 回顾会议**：讨论了知识图谱覆盖不足（仅13概念）和LaTeX后处理方案不够优雅的问题，决定Sprint 2扩展知识图谱并在训练数据中强化格式约束。**每日早会**（4.19-4.21）：同步了计算推导引擎需要SymPy辅助验证的技术决策，以及US-2.1拆分为题型识别→模板匹配→符号验证三步的进展。

## 三、软件模块设计

### US-2.1 计算推导引擎

设计方法：采用**"模板驱动 + SymPy验证"双引擎架构**。先通过关键词匹配识别题型（9种：势阱/谐振子/微扰/散射等），然后从预置模板中获取分步骤推导框架，最后用SymPy执行精确符号计算验证结果。每步标注物理依据，并附加量纲检查和极限行为检验。

核心代码：`src/computation/solver.py`
GitHub：https://github.com/TPJHtpjh/physicsLM/blob/master/src/computation/solver.py

```python
class ComputationEngine:
    def classify_problem(self, question) -> ProblemType   # 题型识别
    def solve(self, question) -> DerivationResult          # 求解推导
    def format_derivation(self, result) -> str              # 格式化输出
```

### US-1.2 日常语言翻译器

设计方法：建立**日常语言→专业术语映射表**（15条映射）和**现象-概念关联图**（5个典型现象），生成双层解释（通俗类比+专业表述）并提供领域桥接类比（如从计算机科学引入量子比特类比解释叠加态）。

核心代码：`src/qa/daily_translator.py`
GitHub：https://github.com/TPJHtpjh/physicsLM/blob/master/src/qa/daily_translator.py

### US-3.3 评测脚本

PhysicsBench评测集覆盖3个维度10条样本，自动评分后按类别统计通过率和平均分。

核心代码：`scripts/evaluate.py`
GitHub：https://github.com/TPJHtpjh/physicsLM/blob/master/scripts/evaluate.py

### 测试

新增2个测试文件（`tests/test_solver.py`、`tests/test_daily_translator.py`），覆盖题型识别、推导步骤完整性、内容正确性、结果验证、翻译匹配等25+用例。

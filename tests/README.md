# 测试目录

## 文件结构

```
tests/
├── conftest.py            # pytest 配置与 fixtures
├── test_qa.py             # M1 知识问答模块测试
│   ├── test_concept_accuracy.py    # 概念回答准确性
│   └── test_api_response.py        # API 响应格式
├── test_computation.py     # M2 计算推导模块测试
│   ├── test_step_derivations.py    # 分步推导完整性
│   ├── test_formula_correctness.py # 公式正确性验证
│   └── test_latex_output.py        # LaTeX 输出格式
└── test_pipeline.py         # M3 工具链模块测试
    ├── test_data_extraction.py     # PDF 数据提取质量
    ├── test_data_format.py         # 训练数据格式校验
    └── test_benchmark_scores.py    # 评测基准分数
```

## 评测基准 (PhysicsBench)

| 测试类别 | 覆盖范围 | 目标准确率 |
|----------|---------|-----------|
| 概念理解 | 波函数、算符、测量、纠缠等基础概念 | ≥ 80% |
| 计算推导 | 一维势阱、谐振子、微扰论等经典问题 | ≥ 70% |
| 公式输出 | LaTeX 格式正确性与渲染兼容率 | ≥ 95% |

## 运行测试

```bash
# 运行全部测试
pytest tests/ -v

# 按模块运行
pytest tests/test_qa.py -v
pytest tests/test_computation.py -v
pytest tests/test_pipeline.py -v

# 生成覆盖率报告
pytest tests/ --cov=src --cov-report=html
```

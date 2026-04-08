# M3: 领域数据构建与微调流水线

## 模块概述

提供从数据收集、清洗到模型微调的完整工具链，使不懂量子力学的开发者也能利用教材 PDF 和论文自动构建训练数据并训练出专业模型。

## 用户故事

| 编号 | 故事 | Story Points | 优先级 |
|------|------|-------------|--------|
| US-3.1 | 从教材 PDF 自动提取结构化训练数据 | 5 | 高/P0 |
| US-3.2 | 预设微调配置与一键训练脚本 | 3 | 高/P0 |
| US-3.3 | 评测数据集与自动评测脚本 | 5 | 中/P1 |
| US-3.4 | 模型量化与消费级 GPU 部署指南 | 3 | 低/P2 |

## 文件结构

```
src/pipeline/
├── __init__.py           # 模块初始化
├── data_extractor.py     # PDF/论文数据提取
├── data_cleaner.py       # 数据清洗与格式化
├── finetune.py           # 微调入口（LoRA/QLoRA）
├── config/               # 训练配置模板
│   ├── lora_config.yaml
│   └── dataset_config.yaml
└── evaluator.py          # 模型评测
```

## 数据流水线

```
原始数据 (PDF/Paper)
    ↓  [US-3.1] 数据提取
结构化文本 (Markdown/JSON)
    ↓  数据清洗
训练数据 (QA Pairs / Instruction Format)
    ↓  [US-3.2] 微调训练
领域模型 (PhysicsLM)
    ↓  [US-3.3] 自动评测
性能报告 (Accuracy / Benchmark Scores)
```

## 技术方案

- **PDF 解析**: PyMuPDF + pdfplumber
- **微调框架**: unsloth / transformers + PEFT
- **量化部署**: llama.cpp / vLLM (INT4/INT8)

# 数据集目录

## 目录结构

```
data/
├── raw/                   # 原始数据文件
│   ├── textbooks/         # 量子力学教材 PDF
│   │   ├── griffiths.pdf
│   │   └── sakurai.pdf
│   ├── papers/            # 学术论文
│   └── exercises/         # 习题集
└── processed/             # 处理后的训练数据
    ├── train_qa.jsonl     # 知识问答训练集
    ├── train_math.jsonl   # 计算推导训练集
    ├── eval_qa.jsonl      # 问答评测集
    └── eval_bench.jsonl   # PhysicsBench 评测基准
```

## 数据来源

| 类型 | 来源 | 格式 |
|------|------|------|
| 教材 | Griffiths、Sakurai、Cohen-Tannoudji | PDF |
| 论文 | arXiv 量子物理预印本 | PDF |
| 习题 | 各高校量子力学习题库 | 文本 |

## 数据格式

训练数据采用 Instruction Format：

```json
{
  "instruction": "解释什么是波函数的统计诠释？",
  "input": "",
  "output": "波函数 Ψ(x,t) 的模平方 |Ψ|² 表示在位置 x 处找到粒子的概率密度..."
}
```

> ⚠️ 原始数据请自行准备，或使用 `scripts/download_data.py` 获取开源数据。

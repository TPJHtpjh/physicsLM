# 脚本工具目录

## 文件结构

```
scripts/
├── download_data.py       # 下载/获取开源数据集
├── extract_pdf.py         # PDF 数据提取入口
├── train.py               # 模型微调训练脚本
├── evaluate.py            # 模型评测脚本
├── quantize.py            # 模型量化（GGUF/INT4）
├── serve.py               # 推理服务启动（API）
└── chat.py                # 命令行交互式问答
```

## 使用示例

```bash
# 数据提取与训练
python scripts/extract_pdf.py --input data/raw/textbooks --output data/processed
python scripts/train.py --config src/pipeline/config/lora_config.yaml

# 评测与部署
python scripts/evaluate.py --model ./checkpoints/physicslm-final
python scripts/quantize.py --model ./checkpoints/physicslm-final --format gguf

# 启动服务
python scripts/serve.py --model ./models/physicslm-q4.gguf --port 8080

# 交互式对话
python scripts/chat.py --model ./models/physicslm-q4.gguf
```

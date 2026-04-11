"""
PhysicsLM 一键微调训练脚本

用户故事: US-3.2 - 开发者使用预设的微调配置文件和一键训练脚本启动模型微调

功能:
  1. 预设多种微调配置（LoRA/QLoRA/全量）
  2. 一键启动模型训练
  3. 自动检测训练环境（GPU/显存）
  4. 训练过程监控与日志
  5. 模型评估与导出

技术方案:
  - 基于 LLaMA-Factory 框架
  - 支持 LoRA / QLoRA 低资源微调
  - 支持 4-bit / 8-bit 量化训练
  - 兼容 Qwen2 / ChatGLM4 / LLaMA3 等基座模型
"""

import json
import os
import sys
import subprocess
from pathlib import Path
from dataclasses import dataclass
from typing import Optional
from datetime import datetime


# ============================================================
# 预设微调配置
# ============================================================

PRESET_CONFIGS = {
    # LoRA 微调配置（推荐，适合8GB显存）
    "lora_qwen2_7b": {
        "model_name_or_path": "Qwen/Qwen2-7B-Instruct",
        "stage": "sft",
        "finetuning_type": "lora",
        "lora_rank": 8,
        "lora_alpha": 16,
        "lora_target": "q_proj,v_proj,k_proj,o_proj",
        "template": "qwen",
        "dataset": "physics_qa",
        "cutoff_len": 2048,
        "max_samples": 10000,
        "per_device_train_batch_size": 2,
        "gradient_accumulation_steps": 8,
        "lr_scheduler_type": "cosine",
        "logging_steps": 10,
        "warmup_steps": 50,
        "save_steps": 200,
        "learning_rate": 5e-5,
        "num_train_epochs": 3,
        "max_grad_norm": 1.0,
        "fp16": True,
        "bf16": False,
        "output_dir": "saves/physicslm-lora-qwen2-7b",
    },

    # QLoRA 微调配置（4-bit量化，适合4GB显存）
    "qlora_qwen2_7b": {
        "model_name_or_path": "Qwen/Qwen2-7B-Instruct",
        "stage": "sft",
        "finetuning_type": "lora",
        "quantization_bit": 4,
        "lora_rank": 8,
        "lora_alpha": 16,
        "lora_target": "q_proj,v_proj",
        "template": "qwen",
        "dataset": "physics_qa",
        "cutoff_len": 2048,
        "max_samples": 10000,
        "per_device_train_batch_size": 1,
        "gradient_accumulation_steps": 16,
        "lr_scheduler_type": "cosine",
        "logging_steps": 10,
        "warmup_steps": 50,
        "save_steps": 200,
        "learning_rate": 1e-4,
        "num_train_epochs": 3,
        "max_grad_norm": 1.0,
        "fp16": True,
        "bf16": False,
        "output_dir": "saves/physicslm-qlora-qwen2-7b",
    },

    # ChatGLM4-9B LoRA 配置
    "lora_chatglm4_9b": {
        "model_name_or_path": "THUDM/glm-4-9b-chat",
        "stage": "sft",
        "finetuning_type": "lora",
        "lora_rank": 8,
        "lora_alpha": 16,
        "lora_target": "q_proj,v_proj,k_proj,o_proj",
        "template": "glm4",
        "dataset": "physics_qa",
        "cutoff_len": 2048,
        "max_samples": 10000,
        "per_device_train_batch_size": 2,
        "gradient_accumulation_steps": 8,
        "lr_scheduler_type": "cosine",
        "logging_steps": 10,
        "warmup_steps": 50,
        "save_steps": 200,
        "learning_rate": 5e-5,
        "num_train_epochs": 3,
        "max_grad_norm": 1.0,
        "fp16": True,
        "bf16": False,
        "output_dir": "saves/physicslm-lora-chatglm4-9b",
    },
}


@dataclass
class TrainingConfig:
    """训练运行时配置"""
    preset: str                    # 预设配置名
    data_path: str                 # 训练数据路径
    model_path: Optional[str]      # 自定义模型路径（覆盖预设）
    output_dir: Optional[str]      # 自定义输出目录
    gpu_id: int = 0                # 使用的GPU编号
    resume_from: Optional[str] = None  # 断点续训路径


class EnvironmentChecker:
    """训练环境检测"""

    @staticmethod
    def check_gpu() -> dict:
        """检测GPU信息"""
        try:
            result = subprocess.run(
                ["nvidia-smi", "--query-gpu=name,memory.total,memory.free",
                 "--format=csv,noheader,nounits"],
                capture_output=True, text=True, timeout=10
            )
            if result.returncode == 0:
                lines = result.stdout.strip().split("\n")
                gpus = []
                for line in lines:
                    parts = [p.strip() for p in line.split(",")]
                    if len(parts) >= 3:
                        gpus.append({
                            "name": parts[0],
                            "total_memory_mb": float(parts[1]),
                            "free_memory_mb": float(parts[2]),
                        })
                return {"available": True, "gpus": gpus}
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass

        return {"available": False, "gpus": []}

    @staticmethod
    def check_python_packages() -> dict:
        """检测必要的Python包"""
        required = ["torch", "transformers", "peft", "trl", "datasets"]
        installed = {}

        for pkg in required:
            try:
                mod = __import__(pkg)
                version = getattr(mod, "__version__", "unknown")
                installed[pkg] = {"installed": True, "version": version}
            except ImportError:
                installed[pkg] = {"installed": False, "version": None}

        return installed

    @staticmethod
    def recommend_config(gpu_info: dict) -> str:
        """根据GPU显存推荐配置"""
        if not gpu_info.get("available") or not gpu_info.get("gpus"):
            return "qlora_qwen2_7b"  # 无GPU默认最低配置

        max_memory = max(g["free_memory_mb"] for g in gpu_info["gpus"])

        if max_memory >= 20000:     # ≥ 20GB
            return "lora_qwen2_7b"
        elif max_memory >= 8000:    # ≥ 8GB
            return "lora_qwen2_7b"
        elif max_memory >= 4000:    # ≥ 4GB
            return "qlora_qwen2_7b"
        else:
            return "qlora_qwen2_7b"


class LLaMAFactoryTrainer:
    """基于LLaMA-Factory的训练器封装"""

    def __init__(self, config: TrainingConfig):
        self.config = config
        self.preset_config = PRESET_CONFIGS.get(config.preset)
        if not self.preset_config:
            raise ValueError(f"未知预设配置: {config.preset}，可选: {list(PRESET_CONFIGS.keys())}")

    def _build_yaml_config(self) -> dict:
        """构建LLaMA-Factory YAML配置"""
        cfg = dict(self.preset_config)

        # 覆盖自定义路径
        if self.config.model_path:
            cfg["model_name_or_path"] = self.config.model_path
        if self.config.output_dir:
            cfg["output_dir"] = self.config.output_dir
        if self.config.resume_from:
            cfg["resume_from_checkpoint"] = self.config.resume_from

        # 设置数据路径
        cfg["dataset_dir"] = str(Path(self.config.data_path).parent)

        return cfg

    def prepare(self) -> str:
        """准备训练配置文件"""
        cfg = self._build_yaml_config()

        # 写入YAML配置
        config_dir = Path("configs")
        config_dir.mkdir(exist_ok=True)
        config_path = config_dir / f"train_{self.config.preset}.yaml"

        # 简单YAML生成（无PyYAML依赖）
        with open(config_path, "w", encoding="utf-8") as f:
            for key, value in cfg.items():
                if isinstance(value, bool):
                    f.write(f"{key}: {'true' if value else 'false'}\n")
                elif isinstance(value, (int, float)):
                    f.write(f"{key}: {value}\n")
                else:
                    f.write(f"{key}: \"{value}\"\n")

        print(f"[Trainer] 配置文件已生成: {config_path}")
        return str(config_path)

    def train(self, config_path: str) -> int:
        """启动训练"""
        env = os.environ.copy()
        env["CUDA_VISIBLE_DEVICES"] = str(self.config.gpu_id)

        cmd = [
            sys.executable, "-m", "llamafactory.cli",
            "train", config_path
        ]

        print(f"[Trainer] 启动训练: {' '.join(cmd)}")
        print(f"[Trainer] GPU: {self.config.gpu_id}")

        try:
            process = subprocess.Popen(
                cmd, env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )

            # 实时输出训练日志
            for line in process.stdout:
                print(line, end="")

            return process.wait()

        except KeyboardInterrupt:
            print("\n[Trainer] 训练被用户中断")
            process.terminate()
            return -1


def main():
    """命令行入口"""
    import argparse

    parser = argparse.ArgumentParser(description="PhysicsLM 一键微调训练脚本")
    parser.add_argument("--preset", choices=list(PRESET_CONFIGS.keys()),
                        help="预设配置名称")
    parser.add_argument("--data", default="data/processed/physics_qa.jsonl",
                        help="训练数据路径")
    parser.add_argument("--model", default=None,
                        help="自定义模型路径（覆盖预设）")
    parser.add_argument("--output", default=None,
                        help="自定义输出目录")
    parser.add_argument("--gpu", type=int, default=0,
                        help="GPU编号 (默认: 0)")
    parser.add_argument("--check-env", action="store_true",
                        help="仅检测训练环境")
    parser.add_argument("--list-presets", action="store_true",
                        help="列出所有预设配置")

    args = parser.parse_args()

    # 列出预设配置
    if args.list_presets:
        print("=== 可用预设配置 ===")
        for name, cfg in PRESET_CONFIGS.items():
            print(f"  {name}:")
            print(f"    模型: {cfg['model_name_or_path']}")
            print(f"    方法: {cfg['finetuning_type']}")
            print(f"    量化: {cfg.get('quantization_bit', '无')}")
            print()
        return

    # 环境检测
    checker = EnvironmentChecker()
    gpu_info = checker.check_gpu()
    pkgs_info = checker.check_python_packages()

    print("=== 训练环境检测 ===")
    print(f"GPU: {gpu_info}")
    for pkg, info in pkgs_info.items():
        status = f"✓ {info['version']}" if info["installed"] else "✗ 未安装"
        print(f"  {pkg}: {status}")

    if args.check_env:
        recommended = checker.recommend_config(gpu_info)
        print(f"\n推荐配置: {recommended}")
        return

    # 选择配置
    preset = args.preset or checker.recommend_config(gpu_info)
    print(f"\n使用配置: {preset}")

    # 构建训练配置
    config = TrainingConfig(
        preset=preset,
        data_path=args.data,
        model_path=args.model,
        output_dir=args.output,
        gpu_id=args.gpu,
    )

    # 启动训练
    trainer = LLaMAFactoryTrainer(config)
    config_path = trainer.prepare()
    exit_code = trainer.train(config_path)

    if exit_code == 0:
        print(f"\n[Trainer] 训练完成！模型保存在: {config.output_dir or trainer.preset_config['output_dir']}")
    else:
        print(f"\n[Trainer] 训练异常退出 (code={exit_code})")

    sys.exit(exit_code)


if __name__ == "__main__":
    main()

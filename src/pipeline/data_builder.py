"""
PhysicsLM 数据构建工具 - 从教材PDF和论文中自动提取结构化训练数据

用户故事: US-3.1 - 开发者（不懂量子力学）使用数据构建工具从教材PDF和论文中自动提取结构化训练数据

功能:
  1. PDF文档解析（支持文本提取、章节识别）
  2. 公式区域检测与LaTeX转换
  3. 知识点-解释对自动生成
  4. 数据清洗与质量过滤
  5. 输出标准化的训练数据格式（JSONL）

技术方案:
  - 使用 PyMuPDF (fitz) 进行PDF文本提取
  - 使用正则表达式识别数学公式区域
  - 基于规则的章节结构解析
  - 置信度评分机制过滤低质量数据
"""

import json
import re
import os
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class ExtractedChunk:
    """从PDF中提取的一个知识片段"""
    source: str               # 来源文件名
    page: int                 # 页码
    chapter: str              # 章节标题
    section: str              # 小节标题
    content: str              # 原始文本内容
    formulas: list            # 检测到的公式列表
    confidence: float = 0.0   # 提取置信度 [0, 1]


@dataclass
class TrainingPair:
    """一条训练数据（问答对）"""
    instruction: str          # 用户提问/指令
    output: str               # 模型期望输出
    source: str               # 数据来源
    category: str             # 知识类别（概念/计算/推导）
    difficulty: str = "medium"  # 难度等级: easy/medium/hard
    confidence: float = 0.0   # 数据质量置信度


class PDFParser:
    """PDF文档解析器"""

    # 章节标题匹配模式（适配常见量子力学教材格式）
    CHAPTER_PATTERNS = [
        re.compile(r'^第[一二三四五六七八九十百]+章\s+(.+)$'),       # 中文: 第一章 ...
        re.compile(r'^Chapter\s+(\d+)\s+(.+)$', re.IGNORECASE),     # 英文: Chapter 1 ...
        re.compile(r'^(\d+\.\d+)\s+(.+)$'),                         # 数字编号: 1.1 ...
    ]

    def __init__(self, pdf_path: str):
        self.pdf_path = Path(pdf_path)
        if not self.pdf_path.exists():
            raise FileNotFoundError(f"PDF文件不存在: {pdf_path}")

    def extract_text_by_page(self) -> list[dict]:
        """逐页提取PDF文本"""
        import fitz  # PyMuPDF
        doc = fitz.open(str(self.pdf_path))
        pages = []
        for i, page in enumerate(doc):
            text = page.get_text("text")
            pages.append({"page": i + 1, "text": text})
        doc.close()
        return pages

    def detect_chapters(self, pages: list[dict]) -> list[dict]:
        """识别文档的章节结构"""
        chapters = []
        current_chapter = "前言"
        current_section = ""

        for page_info in pages:
            lines = page_info["text"].split("\n")
            for line in lines:
                line_stripped = line.strip()
                for pattern in self.CHAPTER_PATTERNS:
                    match = pattern.match(line_stripped)
                    if match:
                        if "章" in pattern.pattern or "Chapter" in pattern.pattern:
                            current_chapter = line_stripped
                            current_section = ""
                        else:
                            current_section = line_stripped
                        break

            chapters.append({
                "page": page_info["page"],
                "chapter": current_chapter,
                "section": current_section,
                "text": page_info["text"]
            })

        return chapters


class FormulaDetector:
    """数学公式区域检测器"""

    # LaTeX命令模式
    LATEX_COMMANDS = re.compile(
        r'\\(?:frac|sqrt|int|sum|prod|alpha|beta|gamma|delta|epsilon|'
        r'psi|phi|omega|nabla|partial|hbar|langle|rangle|bra|ket|'
        r'left|right|bigl|bigr|dfrac|tfrac|mathrm|textbf|boldsymbol)'
    )

    # 行内公式标记
    INLINE_MATH = re.compile(r'\$([^\$]+)\$')
    DISPLAY_MATH = re.compile(r'\$\$([^\$]+)\$\$', re.DOTALL)

    # 量子力学常见符号模式（Unicode）
    QUANTUM_SYMBOLS = re.compile(
        r'[ψφΩλσρθ∇ℏ∫∑∏√∞≈≠≤≥±×·→←↔⟨⟩]'
    )

    def detect_formulas(self, text: str) -> list[str]:
        """检测文本中的数学公式"""
        formulas = []

        # 检测 $$...$$ 显示公式
        for m in self.DISPLAY_MATH.finditer(text):
            formulas.append(m.group(1).strip())

        # 检测 $...$ 行内公式
        for m in self.INLINE_MATH.finditer(text):
            formulas.append(m.group(1).strip())

        # 检测LaTeX命令
        for m in self.LATEX_COMMANDS.finditer(text):
            start = max(0, m.start() - 20)
            end = min(len(text), m.end() + 40)
            formulas.append(text[start:end].strip())

        # 检测量子力学符号
        if self.QUANTUM_SYMBOLS.search(text):
            formulas.append("[含量子力学特殊符号]")

        return formulas


class QualityFilter:
    """数据质量过滤器"""

    MIN_CONTENT_LENGTH = 20      # 最短有效内容字符数
    MAX_CONTENT_LENGTH = 5000    # 最长有效内容字符数
    MIN_FORMULA_DENSITY = 0.0    # 最低公式密度（公式字符数/总字符数）

    # 低质量内容关键词
    NOISE_KEYWORDS = [
        "参考文献", "目录", "索引", "版权", "出版",
        "Contents", "Index", "Bibliography", "Copyright",
        "ISBN", "DOI"
    ]

    def compute_confidence(self, chunk: ExtractedChunk) -> float:
        """计算提取内容的置信度评分"""
        score = 0.5  # 基础分

        content = chunk.content.strip()

        # 长度评分
        if self.MIN_CONTENT_LENGTH <= len(content) <= self.MAX_CONTENT_LENGTH:
            score += 0.15
        elif len(content) < self.MIN_CONTENT_LENGTH:
            score -= 0.3

        # 公式丰富度评分（量子力学内容应有公式）
        if chunk.formulas:
            formula_ratio = min(len("".join(chunk.formulas)) / max(len(content), 1), 0.5)
            score += formula_ratio * 0.2

        # 章节归属评分（有明确章节归属的内容更可靠）
        if chunk.chapter and chunk.chapter != "前言":
            score += 0.05
        if chunk.section:
            score += 0.05

        # 噪声惩罚
        for keyword in self.NOISE_KEYWORDS:
            if keyword in content[:50]:  # 只检查开头
                score -= 0.3
                break

        return max(0.0, min(1.0, score))

    def should_keep(self, chunk: ExtractedChunk, threshold: float = 0.4) -> bool:
        """判断是否保留该数据条目"""
        return chunk.confidence >= threshold


class TrainingPairGenerator:
    """训练数据（问答对）生成器"""

    # 量子力学概念关键词映射
    CONCEPT_KEYWORDS = {
        "波函数": "wave_function",
        "薛定谔方程": "schrodinger",
        "哈密顿算符": "hamiltonian",
        "自旋": "spin",
        "量子态": "quantum_state",
        "叠加": "superposition",
        "纠缠": "entanglement",
        "测量": "measurement",
        "算符": "operator",
        "微扰": "perturbation",
        "势阱": "potential_well",
        "谐振子": "harmonic_oscillator",
        "角动量": "angular_momentum",
        "氢原子": "hydrogen_atom",
        "散射": "scattering",
    }

    # 生成模板
    QA_TEMPLATES = {
        "concept": [
            "请解释量子力学中的{concept}。",
            "什么是{concept}？它在量子力学中有什么意义？",
            "简述{concept}的物理含义和数学表达。",
        ],
        "calculation": [
            "求解{concept}的相关计算问题。",
            "推导{concept}的数学表达式。",
            "计算{concept}的本征值和本征态。",
        ]
    }

    def generate_from_chunk(self, chunk: ExtractedChunk) -> list[TrainingPair]:
        """从一个知识片段生成训练数据"""
        pairs = []

        # 识别内容中的概念关键词
        matched_concepts = []
        for keyword, category in self.CONCEPT_KEYWORDS.items():
            if keyword in chunk.content:
                matched_concepts.append((keyword, category))

        if not matched_concepts:
            # 没有明确关键词，使用章节标题作为概念
            if chunk.section:
                matched_concepts.append((chunk.section, "general"))
            elif chunk.chapter:
                matched_concepts.append((chunk.chapter, "general"))

        for concept, category in matched_concepts:
            # 判断是概念解释还是计算推导
            has_formula = len(chunk.formulas) > 0
            pair_type = "calculation" if has_formula else "concept"

            # 选择模板生成指令
            template = self.QA_TEMPLATES[pair_type][0]
            instruction = template.format(concept=concept)

            # 使用原始内容作为输出（经过简单清洗）
            output = self._clean_content(chunk.content)

            pair = TrainingPair(
                instruction=instruction,
                output=output,
                source=f"{chunk.source} p.{chunk.page}",
                category=pair_type,
                difficulty=self._estimate_difficulty(chunk),
                confidence=chunk.confidence,
            )
            pairs.append(pair)

        return pairs

    def _clean_content(self, text: str) -> str:
        """清洗文本内容"""
        # 移除多余空白
        text = re.sub(r'\n{3,}', '\n\n', text)
        text = re.sub(r' {2,}', ' ', text)
        return text.strip()

    def _estimate_difficulty(self, chunk: ExtractedChunk) -> str:
        """估算内容难度"""
        formula_count = len(chunk.formulas)
        content_len = len(chunk.content)

        if formula_count >= 3 and content_len > 500:
            return "hard"
        elif formula_count >= 1 or content_len > 200:
            return "medium"
        else:
            return "easy"


class DataBuilderPipeline:
    """数据构建完整流水线"""

    def __init__(self, output_dir: str = "data/processed"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.parser = None
        self.formula_detector = FormulaDetector()
        self.quality_filter = QualityFilter()
        self.pair_generator = TrainingPairGenerator()

    def process_pdf(self, pdf_path: str, confidence_threshold: float = 0.4) -> list[TrainingPair]:
        """处理单个PDF文件，生成训练数据"""
        print(f"[DataBuilder] 正在处理: {pdf_path}")

        # 1. 解析PDF
        self.parser = PDFParser(pdf_path)
        pages = self.parser.extract_text_by_page()
        chapters = self.parser.detect_chapters(pages)
        print(f"  提取了 {len(pages)} 页，识别 {len(set(c['chapter'] for c in chapters))} 个章节")

        # 2. 构建知识片段
        chunks = []
        for ch in chapters:
            formulas = self.formula_detector.detect_formulas(ch["text"])
            chunk = ExtractedChunk(
                source=Path(pdf_path).name,
                page=ch["page"],
                chapter=ch["chapter"],
                section=ch["section"],
                content=ch["text"],
                formulas=formulas,
            )
            chunk.confidence = self.quality_filter.compute_confidence(chunk)
            chunks.append(chunk)

        # 3. 质量过滤
        kept_chunks = [c for c in chunks if self.quality_filter.should_keep(c, confidence_threshold)]
        print(f"  质量过滤: {len(chunks)} → {len(kept_chunks)} 条 (阈值={confidence_threshold})")

        # 4. 生成训练数据
        all_pairs = []
        for chunk in kept_chunks:
            pairs = self.pair_generator.generate_from_chunk(chunk)
            all_pairs.extend(pairs)

        print(f"  生成训练数据: {len(all_pairs)} 条")
        return all_pairs

    def process_directory(self, dir_path: str, confidence_threshold: float = 0.4) -> list[TrainingPair]:
        """批量处理目录下所有PDF"""
        pdf_dir = Path(dir_path)
        all_pairs = []

        pdf_files = sorted(pdf_dir.glob("*.pdf"))
        if not pdf_files:
            print(f"[DataBuilder] 目录中未找到PDF文件: {dir_path}")
            return all_pairs

        print(f"[DataBuilder] 发现 {len(pdf_files)} 个PDF文件")
        for pdf_file in pdf_files:
            pairs = self.process_pdf(str(pdf_file), confidence_threshold)
            all_pairs.extend(pairs)

        print(f"\n[DataBuilder] 总计生成 {len(all_pairs)} 条训练数据")
        return all_pairs

    def save_jsonl(self, pairs: list[TrainingPair], filename: str = "physics_qa.jsonl") -> str:
        """保存为JSONL格式（兼容LLaMA-Factory等微调框架）"""
        output_path = self.output_dir / filename

        with open(output_path, "w", encoding="utf-8") as f:
            for pair in pairs:
                # LLaMA-Factory Alpaca 格式
                record = {
                    "instruction": pair.instruction,
                    "input": "",
                    "output": pair.output,
                    "source": pair.source,
                    "category": pair.category,
                    "difficulty": pair.difficulty,
                    "confidence": round(pair.confidence, 3),
                }
                f.write(json.dumps(record, ensure_ascii=False) + "\n")

        print(f"[DataBuilder] 已保存至: {output_path} ({len(pairs)} 条)")
        return str(output_path)

    def get_statistics(self, pairs: list[TrainingPair]) -> dict:
        """生成数据集统计信息"""
        if not pairs:
            return {}

        categories = {}
        difficulties = {}
        confidences = []

        for p in pairs:
            categories[p.category] = categories.get(p.category, 0) + 1
            difficulties[p.difficulty] = difficulties.get(p.difficulty, 0) + 1
            confidences.append(p.confidence)

        stats = {
            "total": len(pairs),
            "categories": categories,
            "difficulties": difficulties,
            "avg_confidence": round(sum(confidences) / len(confidences), 3),
            "min_confidence": round(min(confidences), 3),
            "max_confidence": round(max(confidences), 3),
        }
        return stats


def main():
    """命令行入口"""
    import argparse

    parser = argparse.ArgumentParser(description="PhysicsLM 数据构建工具")
    parser.add_argument("input", help="PDF文件或目录路径")
    parser.add_argument("--output-dir", default="data/processed", help="输出目录")
    parser.add_argument("--threshold", type=float, default=0.4, help="质量过滤置信度阈值")
    parser.add_argument("--stats", action="store_true", help="输出数据集统计信息")

    args = parser.parse_args()

    pipeline = DataBuilderPipeline(output_dir=args.output_dir)

    # 处理输入
    input_path = Path(args.input)
    if input_path.is_file():
        pairs = pipeline.process_pdf(str(input_path), args.threshold)
    elif input_path.is_dir():
        pairs = pipeline.process_directory(str(input_path), args.threshold)
    else:
        print(f"错误: 路径不存在 - {args.input}")
        return

    # 保存结果
    output_file = pipeline.save_jsonl(pairs)

    # 统计信息
    if args.stats and pairs:
        stats = pipeline.get_statistics(pairs)
        print(f"\n=== 数据集统计 ===")
        for k, v in stats.items():
            print(f"  {k}: {v}")


if __name__ == "__main__":
    main()

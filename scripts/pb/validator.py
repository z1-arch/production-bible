"""
验证器 —— 多层验证管线

Layer 1: JSON Schema 验证（结构验证）
Layer 2: ID 唯一性验证
Layer 3: 交叉引用验证
Layer 4: 语义一致性验证
Layer 5: 风格合规验证
Layer 6: 提示词完整性验证
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timezone

from .config import PipelineConfig
from .registry import AssetRegistry, AssetPrefix

logger = logging.getLogger(__name__)


@dataclass
class ValidationError:
    """验证错误"""
    asset_id: str
    layer: int
    message: str
    severity: str = "error"  # "error" | "warning"
    suggestion: str = ""

    def __str__(self) -> str:
        prefix = "❌" if self.severity == "error" else "⚠️"
        return f"{prefix} [{self.asset_id}] L{self.layer}: {self.message}"


@dataclass
class ValidationReport:
    """验证报告"""
    total_assets: int = 0
    errors: List[ValidationError] = field(default_factory=list)
    warnings: List[ValidationError] = field(default_factory=list)
    layers_run: List[int] = field(default_factory=list)
    validated_at: str = ""

    def __post_init__(self):
        if not self.validated_at:
            self.validated_at = datetime.now(timezone.utc).isoformat()

    @property
    def is_valid(self) -> bool:
        return len(self.errors) == 0

    @property
    def error_count(self) -> int:
        return len(self.errors)

    @property
    def warning_count(self) -> int:
        return len(self.warnings)

    def summary(self) -> str:
        """生成摘要"""
        lines = [
            f"验证报告 — {self.validated_at}",
            f"资产总数: {self.total_assets}",
            f"错误: {self.error_count}",
            f"警告: {self.warning_count}",
            f"验证层: {self.layers_run}",
            f"结果: {'✅ 通过' if self.is_valid else '❌ 未通过'}",
        ]
        return "\n".join(lines)

    def details(self) -> str:
        """生成详细报告"""
        lines = [self.summary(), ""]

        if self.errors:
            lines.append("=== 错误 ===")
            for e in self.errors:
                lines.append(f"  {e}")
                if e.suggestion:
                    lines.append(f"    💡 {e.suggestion}")

        if self.warnings:
            lines.append("")
            lines.append("=== 警告 ===")
            for w in self.warnings:
                lines.append(f"  {w}")

        return "\n".join(lines)


class StoryboardValidator:
    """
    分镜验证器

    用法:
        validator = StoryboardValidator(registry, config)
        report = validator.validate_all(layers=6)
        if not report.is_valid:
            print(report.details())
    """

    def __init__(self, registry: AssetRegistry, config: PipelineConfig):
        self.registry = registry
        self.config = config

    def validate_all(self, layers: int = 6) -> ValidationReport:
        """运行全部验证层"""
        report = ValidationReport(total_assets=len(self.registry._index))

        if layers >= 1:
            self._validate_schemas(report)
        if layers >= 2:
            self._validate_id_uniqueness(report)
        if layers >= 3:
            self._validate_cross_references(report)
        if layers >= 4:
            self._validate_semantic_consistency(report)
        if layers >= 5:
            self._validate_style_compliance(report)
        if layers >= 6:
            self._validate_prompt_completeness(report)

        report.layers_run = list(range(1, layers + 1))
        return report

    def validate_asset(self, asset_id: str) -> ValidationReport:
        """验证单个资产"""
        report = ValidationReport(total_assets=1)

        if not self.registry.exists(asset_id):
            report.errors.append(ValidationError(
                asset_id=asset_id,
                layer=0,
                message="资产不存在",
                suggestion="检查ID是否正确"
            ))
            return report

        # 基本结构验证
        data = self.registry.get(asset_id)
        if not data:
            report.errors.append(ValidationError(
                asset_id=asset_id,
                layer=1,
                message="无法加载资产数据"
            ))
            return report

        # 检查必需字段
        required_fields = ["asset_id", "version"]
        for field in required_fields:
            if field not in data and asset_id.startswith("EP_"):
                # 剧集使用 episode_id
                if field == "asset_id":
                    continue
            if field not in data:
                report.errors.append(ValidationError(
                    asset_id=asset_id,
                    layer=1,
                    message=f"缺少必需字段: {field}",
                    suggestion=f"添加 {field} 字段"
                ))

        return report

    # ================================================================
    # Layer 1: 结构验证
    # ================================================================

    def _validate_schemas(self, report: ValidationReport) -> None:
        """验证基本 JSON 结构"""
        for info in self.registry.list_all():
            data = self.registry.get(info.asset_id)
            if not data:
                report.errors.append(ValidationError(
                    asset_id=info.asset_id,
                    layer=1,
                    message="无法加载文件",
                    suggestion="检查文件是否为有效JSON"
                ))
                continue

            # 检查ID与文件名一致性（仅对非剧集资产）
            if not info.asset_id.startswith("EP_"):
                file_stem = info.file_path.stem
                if file_stem != info.asset_id and not file_stem.startswith("EP_"):
                    report.warnings.append(ValidationError(
                        asset_id=info.asset_id,
                        layer=1,
                        message=f"文件名({file_stem})与asset_id({info.asset_id})不一致",
                        severity="warning",
                        suggestion="将文件名与asset_id保持一致"
                    ))

        logger.info(f"Layer 1 结构验证完成")

    # ================================================================
    # Layer 2: ID 唯一性
    # ================================================================

    def _validate_id_uniqueness(self, report: ValidationReport) -> None:
        """验证所有ID在全局范围内唯一"""
        seen_ids: Dict[str, str] = {}  # asset_id → file_path

        for info in self.registry.list_all():
            if info.asset_id in seen_ids:
                report.errors.append(ValidationError(
                    asset_id=info.asset_id,
                    layer=2,
                    message=f"重复ID: {info.asset_id}",
                    suggestion=f"与 {seen_ids[info.asset_id]} 冲突"
                ))
            seen_ids[info.asset_id] = str(info.file_path)

        logger.info(f"Layer 2 ID唯一性验证完成")

    # ================================================================
    # Layer 3: 交叉引用
    # ================================================================

    def _validate_cross_references(self, report: ValidationReport) -> None:
        """验证所有跨资产引用都能解析"""
        broken = self.registry.validate_references()
        for msg in broken:
            parts = msg.split(" → ")
            source = parts[0] if parts else "unknown"
            report.errors.append(ValidationError(
                asset_id=source,
                layer=3,
                message=f"损坏的引用: {msg}",
                suggestion="确认被引用的资产存在，或移除无效引用"
            ))

        # 验证剧集中的角色/场景/道具引用
        for info in self.registry.list_all():
            if not info.asset_id.startswith("EP_"):
                continue

            data = self.registry.get(info.asset_id)
            if not data:
                continue

            for scene in data.get("scenes", []):
                scene_id = scene.get("scene_id", "unknown")

                # 检查地点引用
                loc = scene.get("location", {})
                loc_id = loc.get("asset_id", "")
                if loc_id and not self.registry.exists(loc_id):
                    report.errors.append(ValidationError(
                        asset_id=f"{info.asset_id}/{scene_id}",
                        layer=3,
                        message=f"地点不存在: {loc_id}",
                        suggestion=f"在 03_locations/ 中创建 {loc_id}"
                    ))

                # 检查角色引用
                for char_entry in scene.get("characters_in_scene", []):
                    char_id = char_entry.get("character_id", "")
                    costume_id = char_entry.get("costume_id", "")
                    if char_id and not self.registry.exists(char_id):
                        report.errors.append(ValidationError(
                            asset_id=f"{info.asset_id}/{scene_id}",
                            layer=3,
                            message=f"角色不存在: {char_id}",
                            suggestion=f"在 01_characters/ 中创建 {char_id}"
                        ))
                    if costume_id and not self.registry.exists(costume_id):
                        report.errors.append(ValidationError(
                            asset_id=f"{info.asset_id}/{scene_id}",
                            layer=3,
                            message=f"服装不存在: {costume_id}",
                            suggestion=f"在 02_costumes/ 中创建 {costume_id}"
                        ))

                # 检查道具引用
                for shot in scene.get("shots", []):
                    shot_id = shot.get("shot_id", "unknown")
                    for prop_entry in shot.get("props_in_shot", []):
                        prop_id = prop_entry.get("prop_id", "")
                        if prop_id and not self.registry.exists(prop_id):
                            report.errors.append(ValidationError(
                                asset_id=f"{info.asset_id}/{shot_id}",
                                layer=3,
                                message=f"道具不存在: {prop_id}",
                                suggestion=f"在 04_props/ 中创建 {prop_id}"
                            ))

        logger.info(f"Layer 3 交叉引用验证完成")

    # ================================================================
    # Layer 4: 语义一致性
    # ================================================================

    def _validate_semantic_consistency(self, report: ValidationReport) -> None:
        """验证语义一致性"""
        for info in self.registry.list_all():
            if not info.asset_id.startswith("EP_"):
                continue

            data = self.registry.get(info.asset_id)
            if not data:
                continue

            for scene in data.get("scenes", []):
                scene_id = scene.get("scene_id", "unknown")

                # 检查每个镜头都有聚焦角色
                for shot in scene.get("shots", []):
                    shot_id = shot.get("shot_id", "unknown")
                    focus = shot.get("focus_character")
                    if not focus:
                        report.warnings.append(ValidationError(
                            asset_id=f"{info.asset_id}/{shot_id}",
                            layer=4,
                            message="镜头未指定聚焦角色",
                            severity="warning",
                            suggestion="设置 focus_character 字段"
                        ))

                    # 检查镜头时长合理
                    duration = shot.get("duration_seconds", 0)
                    if duration <= 0:
                        report.errors.append(ValidationError(
                            asset_id=f"{info.asset_id}/{shot_id}",
                            layer=4,
                            message=f"无效的镜头时长: {duration}",
                            suggestion="设置 duration_seconds > 0"
                        ))
                    elif duration > 60:
                        report.warnings.append(ValidationError(
                            asset_id=f"{info.asset_id}/{shot_id}",
                            layer=4,
                            message=f"镜头时长较长: {duration}秒",
                            severity="warning"
                        ))

                # 检查场景有角色
                if not scene.get("characters_in_scene"):
                    report.warnings.append(ValidationError(
                        asset_id=f"{info.asset_id}/{scene_id}",
                        layer=4,
                        message="场景中无角色",
                        severity="warning",
                        suggestion="添加 characters_in_scene"
                    ))

        logger.info(f"Layer 4 语义一致性验证完成")

    # ================================================================
    # Layer 5: 风格合规
    # ================================================================

    def _validate_style_compliance(self, report: ValidationReport) -> None:
        """验证是否符合风格圣经规则"""
        style_bible_path = self.config.style_bible_path
        if not style_bible_path.exists():
            report.warnings.append(ValidationError(
                asset_id="style_bible",
                layer=5,
                message="风格圣经文件不存在",
                severity="warning",
                suggestion="在 00_project/ 中创建 style_bible.json"
            ))
            return

        with open(style_bible_path, "r", encoding="utf-8") as f:
            style_bible = json.load(f)

        # 检查禁止元素
        forbidden = style_bible.get("world_tone", {}).get("forbidden_elements", [])

        for info in self.registry.list_all():
            data = self.registry.get(info.asset_id)
            if not data:
                continue

            # 将所有文本拼接用于检查
            text = json.dumps(data, ensure_ascii=False).lower()
            for forbidden_word in forbidden:
                if forbidden_word.lower() in text:
                    report.warnings.append(ValidationError(
                        asset_id=info.asset_id,
                        layer=5,
                        message=f"包含禁止元素: {forbidden_word}",
                        severity="warning",
                        suggestion=f"移除与 {forbidden_word} 相关的内容"
                    ))

        logger.info(f"Layer 5 风格合规验证完成")

    # ================================================================
    # Layer 6: 提示词完整性
    # ================================================================

    def _validate_prompt_completeness(self, report: ValidationReport) -> None:
        """验证提示词是否完整"""
        for info in self.registry.list_all():
            data = self.registry.get(info.asset_id)
            if not data:
                continue

            asset_id = info.asset_id

            # 角色必须有正向和反向提示词
            if info.asset_id.startswith("CHAR_"):
                prompts = data.get("prompts", {})
                if not prompts.get("image_positive"):
                    report.errors.append(ValidationError(
                        asset_id=asset_id,
                        layer=6,
                        message="角色缺少 image_positive 提示词",
                        suggestion="添加 prompts.image_positive"
                    ))
                if not prompts.get("image_negative"):
                    report.errors.append(ValidationError(
                        asset_id=asset_id,
                        layer=6,
                        message="角色缺少 image_negative 提示词",
                        suggestion="添加 prompts.image_negative"
                    ))

            # 地点必须有定场镜头提示词
            elif info.asset_id.startswith("LOC_"):
                prompts = data.get("prompts", {})
                if not prompts.get("establishing_shot"):
                    report.warnings.append(ValidationError(
                        asset_id=asset_id,
                        layer=6,
                        message="地点缺少定场镜头提示词",
                        severity="warning",
                        suggestion="添加 prompts.establishing_shot"
                    ))

            # 道具必须有展示和特写提示词
            elif info.asset_id.startswith("PROP_"):
                prompts = data.get("prompts", {})
                if not prompts.get("hero_shot"):
                    report.errors.append(ValidationError(
                        asset_id=asset_id,
                        layer=6,
                        message="道具缺少 hero_shot 提示词",
                        suggestion="添加 prompts.hero_shot"
                    ))

        logger.info(f"Layer 6 提示词完整性验证完成")

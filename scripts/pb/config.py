"""
生产管线配置管理

加载和验证 pipeline_config.json，提供全局配置访问。
"""
from __future__ import annotations

import json
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)


@dataclass
class ImageGenConfig:
    """图像生成配置"""
    provider: str = "comfyui"
    model: str = "stable-diffusion-xl"
    default_width: int = 1920
    default_height: int = 1080
    batch_size: int = 4
    seed: Optional[int] = None
    cfg_scale: float = 7.0
    steps: int = 30
    extra_params: Dict[str, Any] = field(default_factory=dict)


@dataclass
class VideoGenConfig:
    """视频生成配置"""
    provider: str = "runway"
    model: str = "gen-3"
    default_duration_seconds: float = 5.0
    fps: int = 24
    motion_strength: float = 5.0
    extra_params: Dict[str, Any] = field(default_factory=dict)


@dataclass
class VoiceGenConfig:
    """语音生成配置"""
    provider: str = "elevenlabs"
    model: str = "eleven_multilingual_v2"
    default_language: str = "zh-CN"
    extra_params: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SubtitleConfig:
    """字幕配置"""
    font: str = "Noto Sans SC"
    font_size: int = 24
    primary_language: str = "zh-CN"
    secondary_language: str = "en-US"
    position: str = "bottom"
    style: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ValidationConfig:
    """验证配置"""
    strict_mode: bool = True
    check_references: bool = True
    check_prompt_completeness: bool = True
    require_reference_images: bool = False
    max_warnings: int = 50


@dataclass
class LoggingConfig:
    """日志配置"""
    level: str = "INFO"
    format: str = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    output_file: Optional[str] = None


@dataclass
class PipelineConfig:
    """管线全局配置"""
    project_root: Path
    project_name: str = ""
    version: str = "1.0.0"

    # 路径配置
    characters_dir: str = "01_characters"
    costumes_dir: str = "02_costumes"
    locations_dir: str = "03_locations"
    props_dir: str = "04_props"
    storyboard_dir: str = "05_storyboard"
    prompts_output_dir: str = "06_prompts"
    audio_dir: str = "07_audio"
    assets_dir: str = "assets"
    output_root: str = "output"

    # 子配置
    image: ImageGenConfig = field(default_factory=ImageGenConfig)
    video: VideoGenConfig = field(default_factory=VideoGenConfig)
    voice: VoiceGenConfig = field(default_factory=VoiceGenConfig)
    subtitle: SubtitleConfig = field(default_factory=SubtitleConfig)
    validation: ValidationConfig = field(default_factory=ValidationConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)

    @classmethod
    def from_file(cls, config_path: Path) -> "PipelineConfig":
        """从 JSON 文件加载配置"""
        if not config_path.exists():
            logger.warning(f"配置文件不存在: {config_path}，使用默认配置")
            return cls(project_root=config_path.parent)

        with open(config_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        project_root = config_path.parent

        config = cls(
            project_root=project_root,
            project_name=data.get("project_name", ""),
            version=data.get("version", "1.0.0"),
        )

        # 路径
        paths = data.get("paths", {})
        if paths:
            config.characters_dir = paths.get("characters_dir", config.characters_dir)
            config.costumes_dir = paths.get("costumes_dir", config.costumes_dir)
            config.locations_dir = paths.get("locations_dir", config.locations_dir)
            config.props_dir = paths.get("props_dir", config.props_dir)
            config.storyboard_dir = paths.get("storyboard_dir", config.storyboard_dir)
            config.prompts_output_dir = paths.get("prompts_output_dir", config.prompts_output_dir)
            config.audio_dir = paths.get("audio_dir", config.audio_dir)
            config.assets_dir = paths.get("assets_dir", config.assets_dir)
            config.output_root = paths.get("output_root", config.output_root)

        # 图像生成
        img = data.get("image_generation", {})
        if img:
            config.image = ImageGenConfig(
                provider=img.get("provider", "comfyui"),
                model=img.get("model", "stable-diffusion-xl"),
                default_width=img.get("default_width", 1920),
                default_height=img.get("default_height", 1080),
                batch_size=img.get("batch_size", 4),
                seed=img.get("seed"),
                cfg_scale=img.get("cfg_scale", 7.0),
                steps=img.get("steps", 30),
                extra_params=img.get("extra_params", {}),
            )

        # 视频生成
        vid = data.get("video_generation", {})
        if vid:
            config.video = VideoGenConfig(
                provider=vid.get("provider", "runway"),
                model=vid.get("model", "gen-3"),
                default_duration_seconds=vid.get("default_duration_seconds", 5.0),
                fps=vid.get("fps", 24),
                motion_strength=vid.get("motion_strength", 5.0),
                extra_params=vid.get("extra_params", {}),
            )

        # 语音生成
        voice = data.get("voice_generation", {})
        if voice:
            config.voice = VoiceGenConfig(
                provider=voice.get("provider", "elevenlabs"),
                model=voice.get("model", "eleven_multilingual_v2"),
                default_language=voice.get("default_language", "zh-CN"),
                extra_params=voice.get("extra_params", {}),
            )

        # 字幕
        sub = data.get("subtitle", {})
        if sub:
            config.subtitle = SubtitleConfig(
                font=sub.get("font", "Noto Sans SC"),
                font_size=sub.get("font_size", 24),
                primary_language=sub.get("primary_language", "zh-CN"),
                secondary_language=sub.get("secondary_language", "en-US"),
                position=sub.get("position", "bottom"),
                style=sub.get("style", {}),
            )

        # 验证
        val = data.get("validation", {})
        if val:
            config.validation = ValidationConfig(
                strict_mode=val.get("strict_mode", True),
                check_references=val.get("check_references", True),
                check_prompt_completeness=val.get("check_prompt_completeness", True),
                require_reference_images=val.get("require_reference_images", False),
                max_warnings=val.get("max_warnings", 50),
            )

        # 日志
        log = data.get("logging", {})
        if log:
            config.logging = LoggingConfig(
                level=log.get("level", "INFO"),
                format=log.get("format", "%(asctime)s [%(levelname)s] %(name)s: %(message)s"),
                output_file=log.get("output_file"),
            )

        return config

    @property
    def characters_path(self) -> Path:
        return self.project_root / self.characters_dir

    @property
    def costumes_path(self) -> Path:
        return self.project_root / self.costumes_dir

    @property
    def locations_path(self) -> Path:
        return self.project_root / self.locations_dir

    @property
    def props_path(self) -> Path:
        return self.project_root / self.props_dir

    @property
    def storyboard_path(self) -> Path:
        return self.project_root / self.storyboard_dir

    @property
    def prompts_output_path(self) -> Path:
        return self.project_root / self.prompts_output_dir

    @property
    def audio_path(self) -> Path:
        return self.project_root / self.audio_dir

    @property
    def style_bible_path(self) -> Path:
        return self.project_root / "00_project" / "style_bible.json"

    @property
    def project_config_path(self) -> Path:
        return self.project_root / "00_project" / "project_config.json"

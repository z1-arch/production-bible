"""
提示词组装引擎 —— 整个系统的核心创新

将分散的资产数据自动组装成完整的AI图像/视频生成提示词。

核心理念：
  Prompt = StyleBible + Camera + Lens + Location + Weather + Lighting
         + Composition + Characters + Costumes + Actions + Props
         + Mood + ColorScript + Quality

所有组件按顺序拼接，每个组件从已解析的资产数据中提取。
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable, OrderedDict as OrderedDictType
from collections import OrderedDict
from datetime import datetime, timezone
from dataclasses import dataclass, field

from .config import PipelineConfig
from .registry import AssetRegistry
from .constants import DEFAULT_ASSEMBLY_ORDER

logger = logging.getLogger(__name__)


# ================================================================
# 数据结构
# ================================================================

@dataclass
class ResolvedCharacter:
    """已解析的角色数据（所有引用已展开）"""
    asset_id: str
    name_zh: str
    appearance: Dict[str, Any]
    costume: Optional[Dict[str, Any]] = None
    status: str = ""
    action: str = ""
    expression: str = ""
    position: str = "center"


@dataclass
class ResolvedLocation:
    """已解析的地点数据"""
    asset_id: str
    name_zh: str
    description: str = ""
    weather_prompt: str = ""
    lighting_prompt: str = ""
    time_prompt: str = ""
    mood_prompt: str = ""


@dataclass
class ResolvedShot:
    """完全解析后的镜头数据（所有引用已展开为具体数据）"""
    shot_id: str
    shot_number: int
    duration_seconds: float

    camera: Dict[str, Any]
    lighting: Dict[str, Any]
    characters: List[ResolvedCharacter]
    location: ResolvedLocation
    props: List[Dict[str, Any]]
    action_zh: str = ""
    action_en: str = ""
    emotion: str = ""
    dialogue: Optional[Dict[str, Any]] = None
    mood: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PromptResult:
    """提示词生成结果"""
    shot_id: str
    positive: str
    negative: str
    fragments: Dict[str, str] = field(default_factory=dict)
    token_count: int = 0
    generated_at: str = ""
    asset_versions: Dict[str, str] = field(default_factory=dict)

    def __post_init__(self):
        if not self.generated_at:
            self.generated_at = datetime.now(timezone.utc).isoformat()
        if not self.token_count:
            self.token_count = self._estimate_tokens(self.positive)

    @staticmethod
    def _estimate_tokens(text: str) -> int:
        """简易token估算（英文约1.3 token/词，中文约1.5 token/字）"""
        import re
        en_words = len(re.findall(r'[a-zA-Z]+', text))
        cn_chars = len(re.findall(r'[一-鿿]', text))
        return int(en_words * 1.3 + cn_chars * 1.5 + (len(text.split()) - en_words))


# ================================================================
# 组件构建器（每个负责提示词的一个部分）
# ================================================================

class ComponentBuilder:
    """提示词组件构建器基类"""
    name: str = "base"

    def build(self, shot: ResolvedShot, style_bible: Dict[str, Any]) -> Optional[str]:
        raise NotImplementedError


class StylePrefixBuilder(ComponentBuilder):
    """风格前缀构建器"""
    name = "style_prefix"

    def build(self, shot: ResolvedShot, style_bible: Dict[str, Any]) -> Optional[str]:
        rules = style_bible.get("prompt_rules", {})
        return rules.get("global_prefix", "")


class StyleSuffixBuilder(ComponentBuilder):
    """风格后缀构建器"""
    name = "style_suffix"

    def build(self, shot: ResolvedShot, style_bible: Dict[str, Any]) -> Optional[str]:
        rules = style_bible.get("prompt_rules", {})
        return rules.get("global_suffix", "")


class CameraBuilder(ComponentBuilder):
    """摄影机描述构建器"""
    name = "camera"

    def build(self, shot: ResolvedShot, style_bible: Dict[str, Any]) -> Optional[str]:
        cam = shot.camera
        shot_type = cam.get("type", "")
        angle = cam.get("angle", "")
        movement = cam.get("movement", "")
        lens = cam.get("lens", "")

        parts = []
        if shot_type:
            parts.append(f"{shot_type.replace('_', ' ')} shot")
        if angle:
            parts.append(f"{angle.replace('_', ' ')} angle")
        if movement and movement != "static":
            parts.append(f"{movement.replace('_', ' ')} movement")

        return ", ".join(parts) if parts else None


class LensBuilder(ComponentBuilder):
    """镜头描述构建器"""
    name = "lens"

    def build(self, shot: ResolvedShot, style_bible: Dict[str, Any]) -> Optional[str]:
        cam = shot.camera
        lens = cam.get("lens", "")
        composition = cam.get("composition", "")

        parts = []
        if lens:
            parts.append(f"{lens} lens")
        if composition:
            parts.append(f"{composition.replace('_', ' ')} composition")

        return ", ".join(parts) if parts else None


class LocationBuilder(ComponentBuilder):
    """场景描述构建器"""
    name = "location"

    def build(self, shot: ResolvedShot, style_bible: Dict[str, Any]) -> Optional[str]:
        if shot.location.description:
            return shot.location.description
        return shot.location.name_zh


class WeatherTimeBuilder(ComponentBuilder):
    """天气与时间构建器"""
    name = "weather_time"

    def build(self, shot: ResolvedShot, style_bible: Dict[str, Any]) -> Optional[str]:
        parts = []
        if shot.location.weather_prompt:
            parts.append(shot.location.weather_prompt)
        if shot.location.time_prompt:
            parts.append(shot.location.time_prompt)
        return ", ".join(parts) if parts else None


class LightingBuilder(ComponentBuilder):
    """灯光描述构建器"""
    name = "lighting"

    def build(self, shot: ResolvedShot, style_bible: Dict[str, Any]) -> Optional[str]:
        return shot.location.lighting_prompt or None


class CompositionBuilder(ComponentBuilder):
    """构图描述构建器"""
    name = "composition"

    def build(self, shot: ResolvedShot, style_bible: Dict[str, Any]) -> Optional[str]:
        composition_rules = style_bible.get("composition_rules", {})
        defaults = composition_rules.get("defaults", [])
        return ", ".join(defaults).replace("_", " ") if defaults else None


class CharactersBuilder(ComponentBuilder):
    """角色外观构建器"""
    name = "characters"

    def build(self, shot: ResolvedShot, style_bible: Dict[str, Any]) -> Optional[str]:
        parts = []
        for char in shot.characters:
            char_data = self._build_character_appearance(char)
            if char_data:
                parts.append(char_data)
        return "; ".join(parts) if parts else None

    def _build_character_appearance(self, char: ResolvedCharacter) -> str:
        """从角色外观数据构建英文提示词片段"""
        appearance = char.appearance
        if not appearance:
            return ""

        parts = []

        # 身体
        height = appearance.get("height_cm", "")
        build = appearance.get("build", "")
        if height or build:
            body_parts = []
            if build:
                body_parts.append(f"{build} build")
            if height:
                body_parts.append(f"{height}cm")
            parts.append(", ".join(body_parts))

        # 面部
        face = appearance.get("face", {})
        if face:
            face_parts = []
            shape = face.get("shape", "")
            if shape:
                face_parts.append(f"{shape} face")
            description = face.get("description", {})
            if isinstance(description, dict):
                desc_text = description.get("en_US", "") or description.get("zh_CN", "")
            else:
                desc_text = str(description)
            if desc_text:
                face_parts.append(desc_text)
            eyes = face.get("eyes", "")
            if eyes:
                face_parts.append(str(eyes))
            parts.append(", ".join(face_parts))

        # 发型
        hair = appearance.get("hair", {})
        if hair:
            hair_parts = []
            color = hair.get("color", "")
            style = hair.get("style", "")
            length = hair.get("length", "")
            if color:
                hair_parts.append(f"{color}")
            if style:
                hair_parts.append(f"{style}")
            if length:
                hair_parts.append(f"{length} hair")
            parts.append(" ".join(hair_parts))

        return ", ".join(p for p in parts if p)


class CostumesBuilder(ComponentBuilder):
    """服装描述构建器"""
    name = "costumes"

    def build(self, shot: ResolvedShot, style_bible: Dict[str, Any]) -> Optional[str]:
        parts = []
        for char in shot.characters:
            if char.costume:
                costume_desc = char.costume.get("appearance", {}).get("description", {})
                if isinstance(costume_desc, dict):
                    desc = costume_desc.get("en_US", "") or costume_desc.get("zh_CN", "")
                else:
                    desc = str(costume_desc)
                if desc:
                    parts.append(f"{char.name_zh} wearing {desc}")
        return "; ".join(parts) if parts else None


class ActionsPosesBuilder(ComponentBuilder):
    """动作与姿态构建器"""
    name = "actions_poses"

    def build(self, shot: ResolvedShot, style_bible: Dict[str, Any]) -> Optional[str]:
        parts = []
        if shot.action_en:
            parts.append(shot.action_en)
        elif shot.action_zh:
            parts.append(shot.action_zh)
        for char in shot.characters:
            if char.action:
                parts.append(f"{char.name_zh} {char.action}")
            if char.expression:
                parts.append(f"{char.name_zh} expression: {char.expression}")
        return ", ".join(parts) if parts else None


class PropsBuilder(ComponentBuilder):
    """道具描述构建器"""
    name = "props"

    def build(self, shot: ResolvedShot, style_bible: Dict[str, Any]) -> Optional[str]:
        if not shot.props:
            return None
        parts = []
        for prop in shot.props:
            name = prop.get("name", {})
            if isinstance(name, dict):
                name_str = name.get("en_US", "") or name.get("zh_CN", "")
            else:
                name_str = str(name)
            state = prop.get("state", "")
            if name_str:
                desc = name_str
                if state:
                    desc += f" ({state})"
                parts.append(desc)
        return ", ".join(parts) if parts else None


class MoodEmotionBuilder(ComponentBuilder):
    """情绪与氛围构建器"""
    name = "mood_emotion"

    def build(self, shot: ResolvedShot, style_bible: Dict[str, Any]) -> Optional[str]:
        parts = []
        if shot.emotion:
            parts.append(f"{shot.emotion} atmosphere")
        if shot.location.mood_prompt:
            parts.append(shot.location.mood_prompt)
        return ", ".join(parts) if parts else None


class ColorScriptBuilder(ComponentBuilder):
    """色彩脚本构建器"""
    name = "color_script"

    def build(self, shot: ResolvedShot, style_bible: Dict[str, Any]) -> Optional[str]:
        color_script = style_bible.get("color_script", {})
        overall = color_script.get("overall_palette", {})
        description = overall.get("description", "")
        return description or None


class QualityBuilder(ComponentBuilder):
    """质量增强词构建器"""
    name = "quality_descriptors"

    def build(self, shot: ResolvedShot, style_bible: Dict[str, Any]) -> Optional[str]:
        rules = style_bible.get("prompt_rules", {})
        boosters = rules.get("quality_boosters", [])
        return ", ".join(boosters) if boosters else None


# ================================================================
# 提示词组装器
# ================================================================

class PromptAssembler:
    """
    提示词组装器 —— 系统的核心

    用法:
        assembler = PromptAssembler(registry, style_bible)
        result = assembler.assemble_shot("EP01_SC01_SHOT_01")
        print(result.positive)
        print(result.negative)
    """

    def __init__(self, registry: AssetRegistry, style_bible: Dict[str, Any]):
        self.registry = registry
        self.style_bible = style_bible
        self._components: OrderedDictType[str, ComponentBuilder] = OrderedDict()
        self._register_default_components()

    def _register_default_components(self) -> None:
        """注册默认的提示词组件构建器"""
        builders = [
            StylePrefixBuilder(),
            CameraBuilder(),
            LensBuilder(),
            LocationBuilder(),
            WeatherTimeBuilder(),
            LightingBuilder(),
            CompositionBuilder(),
            CharactersBuilder(),
            CostumesBuilder(),
            ActionsPosesBuilder(),
            PropsBuilder(),
            MoodEmotionBuilder(),
            ColorScriptBuilder(),
            QualityBuilder(),
            StyleSuffixBuilder(),
        ]
        for builder in builders:
            self._components[builder.name] = builder

    def register_component(self, name: str, builder: ComponentBuilder) -> None:
        """注册自定义组件"""
        self._components[name] = builder

    def remove_component(self, name: str) -> None:
        """移除组件"""
        self._components.pop(name, None)

    # ================================================================
    # 镜头解析
    # ================================================================

    def resolve_shot(self, shot_id: str) -> ResolvedShot:
        """
        解析镜头 —— 将所有引用展开为具体数据。

        这是整个系统的关键方法：将一个镜头ID转换为包含全部所需数据的
        ResolvedShot 数据结构，后续的提示词组装完全不依赖文件I/O。
        """
        ep_data = None

        # 遍历所有剧集寻找该镜头
        for aid in self.registry._type_index.get(
            self.registry._index.get(shot_id, type("", (), {"asset_type": None})()).asset_type or "EP",
            []
        ):
            pass

        # 按格式解析 shot_id: EP01_SC01_SHOT_01
        # split("_") = ["EP01", "SC01", "SHOT", "01"] → 4 parts
        parts = shot_id.split("_")
        if len(parts) >= 3:
            ep_id = parts[0]  # EP01
            scene_id = f"{parts[0]}_{parts[1]}"  # EP01_SC01
        else:
            raise ValueError(f"无效的镜头ID格式: {shot_id}")

        ep_data = self.registry.get(ep_id)
        if not ep_data:
            raise ValueError(f"剧集未找到: {ep_id}")

        # 找到对应的场景和镜头
        shot_data = None
        scene_data = None
        for scene in ep_data.get("scenes", []):
            if scene.get("scene_id") == scene_id:
                scene_data = scene
                for shot in scene.get("shots", []):
                    if shot.get("shot_id") == shot_id:
                        shot_data = shot
                        break
                break

        if not shot_data:
            raise ValueError(f"镜头未找到: {shot_id}")

        # 从场景级别取角色信息并解析
        scene_characters = scene_data.get("characters_in_scene", []) if scene_data else []
        characters = []
        for sc_char in scene_characters:
            char_id = sc_char.get("character_id")
            if not char_id:
                continue
            char_data = self.registry.get(char_id)
            if not char_data:
                continue

            # 解析服装
            costume_id = sc_char.get("costume_id")
            costume_data = None
            if costume_id:
                costume_data = self.registry.get(costume_id)

            characters.append(ResolvedCharacter(
                asset_id=char_id,
                name_zh=char_data.get("name", {}).get("zh_CN", char_id) if isinstance(char_data.get("name"), dict) else char_data.get("name", char_id),
                appearance=char_data.get("appearance", {}),
                costume=costume_data,
                status=sc_char.get("status", ""),
            ))

        # 解析地点
        loc_ref = scene_data.get("location", {}) if scene_data else {}
        loc_id = loc_ref.get("asset_id", "")
        loc_data = self.registry.get(loc_id) if loc_id else {}

        # 解析天气/灯光/时间/情绪预设
        env = shot_data.get("environment") or scene_data.get("time", {})
        weather_id = env.get("weather", "") if isinstance(env, dict) else ""
        time_of_day = env.get("time_of_day", "") if isinstance(env, dict) else ""

        weather_prompt = ""
        lighting_prompt = ""
        time_prompt = ""
        mood_prompt = ""

        if loc_data:
            # 天气
            for wp in loc_data.get("weather_presets", []):
                if wp.get("preset_id") == weather_id or wp.get("condition") == weather_id:
                    weather_prompt = wp.get("prompt_modifier", "")
                    break

            # 灯光
            shot_lighting = shot_data.get("lighting", {})
            lighting_preset = shot_lighting.get("preset_id") if isinstance(shot_lighting, dict) else None
            if lighting_preset:
                for lp in loc_data.get("lighting_presets", []):
                    if lp.get("preset_id") == lighting_preset:
                        lighting_prompt = lp.get("prompt_modifier", "")
                        break

            # 时间
            if time_of_day:
                for tp in loc_data.get("lighting_presets", []):
                    if tp.get("time_of_day") == time_of_day:
                        time_prompt = tp.get("prompt_modifier", "")
                        break

            # 情绪
            scene_mood = scene_data.get("mood", {}) if scene_data else {}
            for mp in loc_data.get("mood_presets", []):
                if mp.get("mood", {}).get("primary") == scene_mood.get("primary"):
                    mood_prompt = mp.get("prompt_modifier", "")
                    break

        location = ResolvedLocation(
            asset_id=loc_id,
            name_zh=loc_data.get("name", {}).get("zh_CN", "") if isinstance(loc_data.get("name"), dict) else "",
            description=self._get_location_description(loc_data),
            weather_prompt=weather_prompt,
            lighting_prompt=lighting_prompt,
            time_prompt=time_prompt,
            mood_prompt=mood_prompt,
        )

        # 解析道具
        props = []
        for prop_entry in shot_data.get("props_in_shot", []):
            prop_id = prop_entry.get("prop_id")
            if prop_id:
                prop_data = self.registry.get(prop_id)
                if prop_data:
                    props.append({
                        "name": prop_data.get("name", {}),
                        "state": prop_entry.get("state", ""),
                        "data": prop_data,
                    })

        # 解析动作
        action = shot_data.get("action", {})
        if isinstance(action, dict):
            action_zh = action.get("zh_CN", "")
            action_en = action.get("en_US", "")
        else:
            action_zh = str(action)
            action_en = ""

        return ResolvedShot(
            shot_id=shot_id,
            shot_number=shot_data.get("shot_number", 0),
            duration_seconds=shot_data.get("duration_seconds", 5.0),
            camera=shot_data.get("camera", {}),
            lighting=shot_data.get("lighting", {}),
            characters=characters,
            location=location,
            props=props,
            action_zh=action_zh,
            action_en=action_en,
            emotion=shot_data.get("emotion", ""),
            dialogue=shot_data.get("dialogue"),
            mood=scene_data.get("mood", {}) if scene_data else {},
        )

    def _get_location_description(self, loc_data: Dict[str, Any]) -> str:
        """从地点数据提取英文描述"""
        if not loc_data:
            return ""
        arch = loc_data.get("architecture", {})
        desc = arch.get("description", {})
        if isinstance(desc, dict):
            return desc.get("en_US", "") or desc.get("zh_CN", "")
        return str(desc)

    # ================================================================
    # 提示词组装
    # ================================================================

    def assemble_shot(self, shot_id: str) -> PromptResult:
        """
        为单个镜头生成完整提示词。

        流程：
        1. 解析镜头（展开所有引用）
        2. 按顺序调用每个组件构建器
        3. 拼接正向提示词
        4. 构建反向提示词
        5. 返回 PromptResult
        """
        # 解析
        shot = self.resolve_shot(shot_id)

        # 组装正向提示词
        fragments = OrderedDict()
        assembly_order = self.style_bible.get("prompt_rules", {}).get(
            "assembly_order", DEFAULT_ASSEMBLY_ORDER
        )

        # 保持 assembly_order 顺序，跳过未注册的组件
        for comp_name in assembly_order:
            if comp_name in self._components:
                builder = self._components[comp_name]
                try:
                    fragment = builder.build(shot, self.style_bible)
                    if fragment:
                        fragments[comp_name] = fragment
                except Exception as e:
                    logger.warning(f"组件 {comp_name} 构建失败: {e}")

        # 也处理注册了但不在 order 中的组件
        for comp_name, builder in self._components.items():
            if comp_name not in fragments:
                try:
                    fragment = builder.build(shot, self.style_bible)
                    if fragment:
                        fragments[comp_name] = fragment
                except Exception as e:
                    logger.warning(f"组件 {comp_name} 构建失败: {e}")

        # 拼接
        separator = self.style_bible.get("prompt_rules", {}).get("separator", ", ")
        positive = separator.join(fragments.values())

        # 反向提示词
        negative = self._assemble_negative(shot)

        # 版本追踪
        versions = {"style_bible": self.style_bible.get("version", "unknown")}

        return PromptResult(
            shot_id=shot_id,
            positive=positive,
            negative=negative,
            fragments=dict(fragments),
            asset_versions=versions,
        )

    def assemble_scene(self, episode_id: str, scene_id: str) -> List[PromptResult]:
        """为一个场景的所有镜头生成提示词"""
        ep_data = self.registry.get(episode_id)
        if not ep_data:
            raise ValueError(f"剧集未找到: {episode_id}")

        results = []
        for scene in ep_data.get("scenes", []):
            if scene.get("scene_id") == scene_id:
                for shot in scene.get("shots", []):
                    shot_id = shot.get("shot_id")
                    if shot_id:
                        results.append(self.assemble_shot(shot_id))
                break

        return results

    def assemble_episode(self, episode_id: str) -> List[PromptResult]:
        """为整集所有镜头生成提示词"""
        ep_data = self.registry.get(episode_id)
        if not ep_data:
            raise ValueError(f"剧集未找到: {episode_id}")

        results = []
        for scene in ep_data.get("scenes", []):
            for shot in scene.get("shots", []):
                shot_id = shot.get("shot_id")
                if shot_id:
                    try:
                        results.append(self.assemble_shot(shot_id))
                    except Exception as e:
                        logger.error(f"镜头 {shot_id} 处理失败: {e}")

        logger.info(f"剧集 {episode_id}: 生成 {len(results)} 个提示词")
        return results

    def assemble_all(self) -> Dict[str, List[PromptResult]]:
        """为所有剧集生成提示词"""
        all_results = {}
        ep_list = self.registry.list_by_type(
            self.registry._index.get(
                next(iter(self.registry._index.keys()), ""),
                type("", (), {"asset_type": None})(),
            ).asset_type
        ) if False else []

        # 直接从索引中找所有剧集ID
        for asset_id in self.registry._index:
            if asset_id.startswith("EP_"):
                try:
                    results = self.assemble_episode(asset_id)
                    all_results[asset_id] = results
                except Exception as e:
                    logger.error(f"剧集 {asset_id} 处理失败: {e}")

        return all_results

    # ================================================================
    # 反向提示词
    # ================================================================

    def _assemble_negative(self, shot: ResolvedShot) -> str:
        """组装反向提示词"""
        rules = self.style_bible.get("prompt_rules", {})
        global_neg = rules.get("global_negative", "")
        neg_keywords = rules.get("negative_keywords", [])

        # 收集各源头的反向提示词
        parts = [global_neg]

        # 角色反向提示词
        for char in shot.characters:
            char_data = self.registry.get(char.asset_id)
            if char_data:
                char_neg = char_data.get("prompts", {}).get("image_negative", "")
                if char_neg:
                    parts.append(char_neg)

        # 地点反向提示词
        loc_data = self.registry.get(shot.location.asset_id)
        if loc_data:
            loc_neg = loc_data.get("prompts", {}).get("negative", "")
            if loc_neg:
                parts.append(loc_neg)

        # 道具反向提示词
        for prop in shot.props:
            prop_data = prop.get("data", {})
            prop_neg = prop_data.get("prompts", {}).get("negative", "")
            if prop_neg:
                parts.append(prop_neg)

        return ", ".join(p for p in parts if p)

    # ================================================================
    # 输出管理
    # ================================================================

    def save_prompts(self, episode_id: str, output_dir: Path) -> List[Path]:
        """将生成的提示词保存到文件"""
        results = self.assemble_episode(episode_id)
        output_dir.mkdir(parents=True, exist_ok=True)
        saved = []

        for result in results:
            # 按 shot_id 创建目录结构
            parts = result.shot_id.split("_")
            if len(parts) >= 5:
                ep = f"{parts[0]}_{parts[1]}"
                sc = f"{parts[0]}_{parts[1]}_{parts[2]}_{parts[3]}"
                shot_dir = output_dir / ep / sc
                shot_dir.mkdir(parents=True, exist_ok=True)

                prompt_file = shot_dir / f"{result.shot_id}_prompt.json"
                with open(prompt_file, "w", encoding="utf-8") as f:
                    json.dump({
                        "shot_id": result.shot_id,
                        "positive": result.positive,
                        "negative": result.negative,
                        "fragments": result.fragments,
                        "token_count": result.token_count,
                        "generated_at": result.generated_at,
                        "asset_versions": result.asset_versions,
                    }, f, ensure_ascii=False, indent=2)

                saved.append(prompt_file)

        logger.info(f"保存完成: {len(saved)} 个提示词文件")
        return saved

    def generate_image_prompt(self, shot_id: str) -> str:
        """生成仅用于图像生成的最终提示词"""
        result = self.assemble_shot(shot_id)
        return result.positive

    def generate_video_prompt(self, shot_id: str) -> str:
        """生成用于视频生成的提示词（添加运动描述）"""
        result = self.assemble_shot(shot_id)
        cam = self.resolve_shot(shot_id).camera
        movement = cam.get("movement", "static")
        if movement and movement != "static":
            result.positive += f", {movement.replace('_', ' ')} camera movement"
        return result.positive

"""
Production Bible 系统常量定义

所有资产ID前缀、枚举值、命名规则集中管理于此文件。
"""
from enum import Enum
from typing import Dict, Pattern
import re


# ============================================================
# ID 前缀定义
# ============================================================

class AssetPrefix(str, Enum):
    """资产类型ID前缀"""
    CHARACTER = "CHAR"
    COSTUME = "COST"
    LOCATION = "LOC"
    PROP = "PROP"
    EPISODE = "EP"
    SCENE = "SC"
    SHOT = "SHOT"
    VOICE = "VOICE"
    MUSIC = "MUS"
    SFX = "SFX"
    LIGHTING = "LIGHT"
    CAMERA = "CAM"
    MOOD = "MOOD"
    COLOR = "COLOR"


# ID匹配正则
ID_PATTERNS: Dict[AssetPrefix, Pattern] = {
    AssetPrefix.CHARACTER: re.compile(r"^CHAR_[A-Z][A-Z0-9_]{1,63}$"),
    AssetPrefix.COSTUME: re.compile(r"^COST_[A-Z][A-Z0-9_]{1,63}$"),
    AssetPrefix.LOCATION: re.compile(r"^LOC_[A-Z][A-Z0-9_]{1,63}$"),
    AssetPrefix.PROP: re.compile(r"^PROP_[A-Z][A-Z0-9_]{1,63}$"),
    AssetPrefix.EPISODE: re.compile(r"^EP_\d{2,3}$"),
    AssetPrefix.SCENE: re.compile(r"^EP\d{2}_SC\d{2}$"),
    AssetPrefix.SHOT: re.compile(r"^EP\d{2}_SC\d{2}_SHOT_\d{2}$"),
    AssetPrefix.VOICE: re.compile(r"^VOICE_[A-Z][A-Z0-9_]{1,63}$"),
    AssetPrefix.MUSIC: re.compile(r"^MUS_[A-Z][A-Z0-9_]{1,63}$"),
    AssetPrefix.SFX: re.compile(r"^SFX_[A-Z][A-Z0-9_]{1,63}$"),
    AssetPrefix.LIGHTING: re.compile(r"^LIGHT_[A-Z][A-Z0-9_]{1,63}$"),
    AssetPrefix.CAMERA: re.compile(r"^CAM_[A-Z][A-Z0-9_]{1,63}$"),
    AssetPrefix.MOOD: re.compile(r"^MOOD_[A-Z][A-Z0-9_]{1,63}$"),
    AssetPrefix.COLOR: re.compile(r"^COLOR_[A-Z][A-Z0-9_]{1,63}$"),
}


# ============================================================
# 目录映射
# ============================================================

PREFIX_TO_DIR: Dict[AssetPrefix, str] = {
    AssetPrefix.CHARACTER: "01_characters",
    AssetPrefix.COSTUME: "02_costumes",
    AssetPrefix.LOCATION: "03_locations",
    AssetPrefix.PROP: "04_props",
    AssetPrefix.EPISODE: "05_storyboard",
    AssetPrefix.SCENE: "05_storyboard",
    AssetPrefix.SHOT: "05_storyboard",
    AssetPrefix.VOICE: "07_audio",
    AssetPrefix.MUSIC: "07_audio",
    AssetPrefix.SFX: "07_audio",
    AssetPrefix.LIGHTING: "00_project",
    AssetPrefix.CAMERA: "00_project",
    AssetPrefix.MOOD: "00_project",
    AssetPrefix.COLOR: "00_project",
}


# ============================================================
# 镜头类型枚举
# ============================================================

class ShotType(str, Enum):
    EXTREME_WIDE = "extreme_wide"
    WIDE = "wide"
    FULL = "full"
    MEDIUM_WIDE = "medium_wide"
    MEDIUM = "medium"
    MEDIUM_CLOSE = "medium_close"
    CLOSE_UP = "close_up"
    EXTREME_CLOSE = "extreme_close"
    INSERT = "insert"
    TWO_SHOT = "two_shot"
    THREE_SHOT = "three_shot"
    OVER_SHOULDER = "over_shoulder"
    POV = "pov"
    DUTCH_ANGLE = "dutch_angle"
    AERIAL = "aerial"
    DRONE = "drone"


class CameraAngle(str, Enum):
    EYE_LEVEL = "eye_level"
    LOW_ANGLE = "low_angle"
    HIGH_ANGLE = "high_angle"
    BIRDS_EYE = "birds_eye"
    WORMS_EYE = "worms_eye"
    DUTCH = "dutch"


class CameraMovement(str, Enum):
    STATIC = "static"
    PAN_LEFT = "pan_left"
    PAN_RIGHT = "pan_right"
    TILT_UP = "tilt_up"
    TILT_DOWN = "tilt_down"
    DOLLY_IN = "dolly_in"
    DOLLY_OUT = "dolly_out"
    TRACK_LEFT = "track_left"
    TRACK_RIGHT = "track_right"
    CRANE_UP = "crane_up"
    CRANE_DOWN = "crane_down"
    HANDHELD = "handheld"
    STEADICAM = "steadicam"
    ZOOM_IN = "zoom_in"
    ZOOM_OUT = "zoom_out"
    RACK_FOCUS = "rack_focus"


class CompositionType(str, Enum):
    RULE_OF_THIRDS = "rule_of_thirds"
    CENTERED = "centered"
    SYMMETRICAL = "symmetrical"
    LEADING_LINES = "leading_lines"
    FRAME_WITHIN_FRAME = "frame_within_frame"
    NEGATIVE_SPACE = "negative_space"
    GOLDEN_RATIO = "golden_ratio"
    DIAGONAL = "diagonal"
    TRIANGULAR = "triangular"
    DYNAMIC = "dynamic"


class LightingType(str, Enum):
    THREE_POINT = "three_point"
    REMBRANDT = "rembrandt"
    SPLIT = "split"
    BUTTERFLY = "butterfly"
    LOOP = "loop"
    BROAD = "broad"
    SHORT = "short"
    SILHOUETTE = "silhouette"
    RIM = "rim"
    NATURAL = "natural"
    PRACTICAL = "practical"
    NEON = "neon"
    CANDLELIGHT = "candlelight"
    CHIAROSCURO = "chiaroscuro"


class LightingIntensity(str, Enum):
    LOW_KEY = "low_key"
    HIGH_KEY = "high_key"
    MEDIUM_KEY = "medium_key"
    AVAILABLE_LIGHT = "available_light"


class MoodCategory(str, Enum):
    MYSTERIOUS = "神秘"
    MELANCHOLIC = "忧伤"
    TENSE = "紧张"
    ROMANTIC = "浪漫"
    HEROIC = "热血"
    PEACEFUL = "宁静"
    DARK = "黑暗"
    AWE_INSPIRING = "敬畏"


class TimeOfDay(str, Enum):
    DAWN = "dawn"
    SUNRISE = "sunrise"
    MORNING = "morning"
    NOON = "noon"
    AFTERNOON = "afternoon"
    GOLDEN_HOUR = "golden_hour"
    SUNSET = "sunset"
    DUSK = "dusk"
    NIGHT = "night"
    MIDNIGHT = "midnight"
    BLUE_HOUR = "blue_hour"
    TWILIGHT = "twilight"


class WeatherCondition(str, Enum):
    CLEAR = "clear"
    CLOUDY = "cloudy"
    OVERCAST = "overcast"
    RAIN = "rain"
    HEAVY_RAIN = "heavy_rain"
    DRIZZLE = "drizzle"
    FOG = "fog"
    MIST = "mist"
    SNOW = "snow"
    STORM = "storm"
    LIGHTNING = "lightning"
    WINDY = "windy"


class TransitionType(str, Enum):
    CUT = "cut"
    FADE_IN = "fade_in"
    FADE_OUT = "fade_out"
    FADE_TO_BLACK = "fade_to_black"
    FADE_TO_WHITE = "fade_to_white"
    DISSOLVE = "dissolve"
    WIPE_LEFT = "wipe_left"
    WIPE_RIGHT = "wipe_right"
    MATCH_CUT = "match_cut"
    SMASH_CUT = "smash_cut"
    J_CUT = "j_cut"
    L_CUT = "l_cut"
    IRIS = "iris"


class AssetStatus(str, Enum):
    DRAFT = "draft"
    REVIEW = "review"
    APPROVED = "approved"
    ARCHIVED = "archived"
    DEPRECATED = "deprecated"


class CharacterRole(str, Enum):
    PROTAGONIST = "protagonist"
    ANTAGONIST = "antagonist"
    SUPPORTING = "supporting"
    CAMEO = "cameo"
    EXTRA = "extra"


class PropRarity(str, Enum):
    COMMON = "common"
    UNCOMMON = "uncommon"
    RARE = "rare"
    EPIC = "epic"
    LEGENDARY = "legendary"
    MYTHIC = "mythic"
    UNIQUE = "unique"


# ============================================================
# 提示词组装顺序（默认）
# ============================================================

DEFAULT_ASSEMBLY_ORDER = [
    "style_prefix",
    "camera",
    "lens",
    "location",
    "weather_time",
    "lighting",
    "composition",
    "characters",
    "costumes",
    "actions_poses",
    "props",
    "mood_emotion",
    "color_script",
    "quality_descriptors",
    "style_suffix",
]


# ============================================================
# 预定义镜头焦距
# ============================================================

COMMON_FOCAL_LENGTHS = {
    "ultra_wide": "14mm",
    "wide": "24mm",
    "standard_wide": "35mm",
    "standard": "50mm",
    "portrait": "85mm",
    "telephoto": "105mm",
    "long_telephoto": "200mm",
}


# ============================================================
# 文件命名约定
# ============================================================

INDEX_FILE_NAME = "INDEX.json"
TEMPLATE_SUFFIX = "_template.json"

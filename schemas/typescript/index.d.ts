/**
 * Production Bible — TypeScript 类型定义
 *
 * 这些类型由 schemas/*.schema.json 手动映射生成，
 * 确保前端工具与后端 JSON Schema 保持一致。
 *
 * 生成日期: 2026-07-15
 * Schema 版本: 1.0.0
 */

// ============================================================
// 基础类型
// ============================================================

/** 语义化版本号 */
type SemVer = `${number}.${number}.${number}`;

/** 资产ID */
type AssetId = string;

/** 中英文本地化字符串 */
interface LocalizedString {
  zh_CN: string;
  en_US?: string;
}

/** 十六进制颜色 */
type HexColor = `#${string}`;

/** 调色板 */
interface ColorPalette {
  primary: HexColor;
  secondary?: HexColor;
  accent?: HexColor;
  shadow?: HexColor;
  highlight?: HexColor;
}

/** 资产引用 */
interface AssetReference {
  asset_id: AssetId;
  version?: SemVer;
}

/** 镜头类型 */
type ShotType =
  | "extreme_wide" | "wide" | "full" | "medium_wide" | "medium"
  | "medium_close" | "close_up" | "extreme_close" | "insert"
  | "two_shot" | "three_shot" | "over_shoulder" | "pov"
  | "dutch_angle" | "aerial" | "drone";

/** 摄像机角度 */
type CameraAngle =
  | "eye_level" | "low_angle" | "high_angle"
  | "birds_eye" | "worms_eye" | "dutch";

/** 摄像机运动 */
type CameraMovement =
  | "static" | "pan_left" | "pan_right" | "tilt_up" | "tilt_down"
  | "dolly_in" | "dolly_out" | "track_left" | "track_right"
  | "crane_up" | "crane_down" | "handheld" | "steadicam"
  | "zoom_in" | "zoom_out" | "rack_focus";

/** 构图方式 */
type CompositionType =
  | "rule_of_thirds" | "centered" | "symmetrical" | "leading_lines"
  | "frame_within_frame" | "negative_space" | "golden_ratio"
  | "diagonal" | "triangular" | "dynamic";

/** 灯光类型 */
type LightingType =
  | "three_point" | "rembrandt" | "split" | "butterfly"
  | "loop" | "broad" | "short" | "silhouette" | "rim"
  | "natural" | "practical" | "neon" | "candlelight" | "chiaroscuro";

/** 灯光强度 */
type LightingIntensity =
  | "low_key" | "high_key" | "medium_key" | "available_light";

/** 时间段 */
type TimeOfDay =
  | "dawn" | "sunrise" | "morning" | "noon" | "afternoon"
  | "golden_hour" | "sunset" | "dusk" | "night" | "midnight" | "blue_hour";

/** 天气 */
type WeatherCondition =
  | "clear" | "cloudy" | "overcast" | "rain" | "heavy_rain"
  | "drizzle" | "fog" | "mist" | "snow" | "storm" | "lightning" | "windy";

/** 转场类型 */
type TransitionType =
  | "cut" | "fade_in" | "fade_out" | "fade_to_black" | "fade_to_white"
  | "dissolve" | "wipe_left" | "wipe_right" | "match_cut" | "smash_cut"
  | "j_cut" | "l_cut" | "iris";

/** 资产状态 */
type AssetStatus =
  | "draft" | "review" | "approved" | "archived" | "deprecated";

/** 道具稀有度 */
type PropRarity =
  | "common" | "uncommon" | "rare" | "epic" | "legendary" | "mythic" | "unique";

// ============================================================
// 摄像机
// ============================================================

interface CameraShot {
  type: ShotType;
  angle: CameraAngle;
  lens: string;
  movement: CameraMovement;
  composition: CompositionType;
  duration_seconds?: number;
}

interface LightingSetup {
  type: LightingType;
  intensity: LightingIntensity;
  color_temperature?: number;
  direction?: "front" | "side" | "back" | "top" | "bottom" | "three_quarter";
  hardness?: "hard" | "soft" | "diffused" | "mixed";
}

// ============================================================
// 角色
// ============================================================

interface CharacterFace {
  shape: string;
  description: LocalizedString;
  eyes: string;
  eyebrows?: string;
  nose?: string;
  lips?: string;
  jawline?: string;
  distinguishing_features?: string[];
}

interface CharacterHair {
  color: string;
  style: string;
  length: "bald" | "buzz" | "short" | "medium" | "long" | "very_long";
  texture?: "straight" | "wavy" | "curly" | "coily" | "mixed";
  description?: LocalizedString;
}

interface CharacterAppearance {
  height_cm: number;
  build: "slim" | "athletic" | "average" | "stocky" | "muscular" | "petite" | "tall_and_lean";
  face: CharacterFace;
  hair: CharacterHair;
  skin?: {
    tone: string;
    features?: string[];
  };
  expressions?: Record<string, string>;
}

interface CharacterBiography {
  summary: LocalizedString;
  full: LocalizedString;
  age: number;
  gender: "male" | "female" | "non_binary" | "unknown";
  occupation?: LocalizedString;
  birthplace?: LocalizedString;
  motivation: LocalizedString;
  arc?: LocalizedString;
  secrets?: string[];
}

interface OutfitReference {
  costume_id: AssetId;
  is_default?: boolean;
  context?: string;
}

interface CharacterRelationship {
  target_character_id: AssetId;
  type: "family" | "friend" | "enemy" | "rival" | "lover" | "mentor" | "student" | "colleague" | "ally" | "neutral";
  description?: LocalizedString;
  dynamics?: string;
}

interface VoiceProfile {
  gender: "male" | "female" | "neutral";
  tone: string;
  pitch: string;
  age_range?: string;
  pace?: string;
  accent?: string;
  reference_audio?: string;
  tts_config?: Record<string, unknown>;
}

interface Character {
  asset_id: AssetId;
  name: LocalizedString;
  version: SemVer;
  biography: CharacterBiography;
  appearance: CharacterAppearance;
  outfits: OutfitReference[];
  voice: VoiceProfile;
  relationships: CharacterRelationship[];
  prompts: {
    image_positive: string;
    image_negative: string;
    character_sheet_prompt?: string;
    expression_sheet_prompt?: string;
  };
  reference_images: { path: string; type: string; description?: string }[];
  tags: string[];
  metadata?: {
    created_at: string;
    updated_at: string;
    author?: string;
    status: AssetStatus;
  };
}

// ============================================================
// 服装
// ============================================================

interface Costume {
  asset_id: AssetId;
  name: LocalizedString;
  version: SemVer;
  character_id: AssetId;
  category: "default" | "casual" | "formal" | "combat" | "cultivation" | "ceremonial" | "disguise" | "flashback" | "special";
  season?: string;
  appearance: {
    top?: string;
    bottom?: string;
    outerwear?: string;
    footwear?: string;
    accessories?: { item: string; prop_id?: AssetId }[];
    description: LocalizedString;
  };
  materials?: string[];
  colors?: ColorPalette;
  prompts: {
    positive: string;
    negative: string;
    detail_prompt?: string;
  };
}

// ============================================================
// 地点
// ============================================================

interface WeatherPreset {
  preset_id: string;
  condition: WeatherCondition;
  prompt_modifier: string;
  visual_effects?: string[];
}

interface LightingPreset {
  preset_id: string;
  time_of_day: TimeOfDay;
  setup: LightingSetup;
  prompt_modifier: string;
}

interface MoodPreset {
  preset_id: string;
  mood: { primary: string; secondary?: string; intensity: number };
  prompt_modifier: string;
}

interface Location {
  asset_id: AssetId;
  name: LocalizedString;
  version: SemVer;
  category: string;
  architecture: {
    style: string;
    era?: string;
    materials?: string[];
    scale?: string;
    description: LocalizedString;
    key_features?: string[];
  };
  weather_presets: WeatherPreset[];
  lighting_presets: LightingPreset[];
  mood_presets?: MoodPreset[];
  camera_preferences?: Record<string, unknown>;
  soundscape?: Record<string, unknown>;
  prompts: {
    establishing_shot: string;
    wide?: string;
    medium?: string;
    close_up?: string;
    detail?: string;
    negative: string;
  };
  tags: string[];
}

// ============================================================
// 道具
// ============================================================

interface Prop {
  asset_id: AssetId;
  name: LocalizedString;
  version: SemVer;
  category: string;
  rarity: PropRarity;
  appearance: {
    size?: string;
    weight?: string;
    shape?: string;
    material?: string[];
    color?: string;
    description: LocalizedString;
    distinctive_marks?: string[];
  };
  lore?: {
    origin: LocalizedString;
    history?: LocalizedString;
    significance: LocalizedString;
    previous_owners?: { character_id: AssetId; period: string }[];
    mystical_properties?: string[];
  };
  current_owner?: AssetId;
  prompts: {
    hero_shot: string;
    close_up: string;
    in_use?: string;
    animation?: string;
    negative: string;
  };
  tags: string[];
}

// ============================================================
// 剧集/分镜
// ============================================================

interface ShotDialogue {
  character_id: AssetId;
  text: LocalizedString;
  delivery?: string;
  is_voiceover?: boolean;
}

interface ShotAudio {
  music?: { track_id?: AssetId; start_at_seconds?: number; volume?: number };
  sfx?: { sfx_id?: AssetId; timing?: string }[];
  ambient?: string;
}

interface GeneratedPrompts {
  image: string | null;
  video: string | null;
  image_negative: string | null;
  video_negative: string | null;
  generated_at: string | null;
  generator_version: string | null;
}

interface Shot {
  shot_id: string;
  shot_number: number;
  duration_seconds: number;
  camera: CameraShot;
  lighting: { preset_id?: string; custom_override?: LightingSetup };
  focus_character: AssetId;
  action: LocalizedString;
  emotion: string;
  dialogue?: ShotDialogue | null;
  props_in_shot: { prop_id: AssetId; state?: string }[];
  generated_prompts: GeneratedPrompts;
  transition_from: { type: TransitionType; duration_frames: number };
  transition_to: { type: TransitionType; duration_frames: number };
  audio?: ShotAudio;
}

interface Scene {
  scene_id: string;
  scene_number: number;
  title: LocalizedString;
  location: AssetReference;
  time: {
    time_of_day: string;
    weather?: string;
    is_flashback?: boolean;
    is_dream?: boolean;
    narrative_time?: string;
  };
  mood: { primary: string; secondary?: string; intensity: number };
  characters_in_scene: {
    character_id: AssetId;
    costume_id?: AssetId;
    status?: string;
  }[];
  shots: Shot[];
}

interface Episode {
  episode_id: string;
  title: LocalizedString;
  version: SemVer;
  meta: {
    season: number;
    episode_number: number;
    total_scenes: number;
    total_shots: number;
    estimated_duration_minutes?: number;
    genre_tags: string[];
    synopsis: LocalizedString;
    prev_episode?: string | null;
    next_episode?: string | null;
    status: string;
  };
  script?: {
    path: string;
    format: string;
    version: string;
  };
  scenes: Scene[];
}

// ============================================================
// 风格圣经
// ============================================================

interface StyleBible {
  project_id: string;
  version: SemVer;
  visual_style: {
    description: LocalizedString;
    style_keywords: string[];
    aspect_ratio: string;
    resolution: string;
    color_space?: string;
    frame_rate: number;
    depth_of_field?: string;
  };
  camera_language: {
    philosophy: string;
    shot_preferences?: Record<string, string[]>;
    movement_rules?: string[];
    rules: string[];
  };
  lens_language: {
    wide?: string;
    standard?: string;
    telephoto?: string;
    specialty?: string;
    rules: string[];
  };
  color_script: {
    overall_palette: { name: string; description: string; colors: ColorPalette };
    act_palettes?: Record<string, ColorPalette>;
    character_palettes?: Record<string, ColorPalette>;
    color_rules: string[];
  };
  lighting_rules: {
    philosophy: string;
    rules: string[];
  };
  composition_rules: {
    rules: string[];
  };
  editing_rules: {
    pacing_philosophy: string;
    rules: string[];
  };
  world_tone: {
    description: LocalizedString;
    themes: string[];
    rules?: string[];
  };
  prompt_rules: {
    global_prefix: string;
    global_suffix?: string;
    global_negative: string;
    negative_keywords: string[];
    quality_boosters: string[];
    consistency_tokens?: string[];
    rules?: string[];
  };
}

// ============================================================
// 管线配置
// ============================================================

interface PipelineConfig {
  project_name: string;
  version: SemVer;
  image_generation: {
    provider: string;
    model: string;
    default_width: number;
    default_height: number;
    seed?: number | null;
    cfg_scale: number;
  };
  video_generation: {
    provider: string;
    model: string;
    default_duration_seconds: number;
    fps: number;
  };
  validation: {
    strict_mode: boolean;
    check_references: boolean;
    max_warnings: number;
  };
}

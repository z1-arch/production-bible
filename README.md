# 🎬 Production Bible — AI影视生产管线系统

## 《重生魔都，我执掌龙脉》

> **企业级 AI 短剧生产管线** — 支持 100+ 剧集、1000+ 场景、5000+ 镜头的一致性管理

---

## 项目概述

Production Bible 是一个为 AI 生成影视内容设计的**工业化管线系统**。它将影视制作分解为可管理的模块化资产，通过严格的数据驱动方式确保角色一致性、视觉一致性和提示词质量。

### 核心能力

- 🎭 **单一数据源** — 角色信息只存在于角色库中，场景引用而非复制
- 🧩 **可组合提示词系统** — 最终提示词 = 角色 + 服装 + 场景 + 灯光 + 摄影 + 情绪 + 动作 + 风格圣经
- 📐 **契约先行** — 所有资产通过 JSON Schema 验证后才进入管线
- 🤖 **全自动管线** — 从分镜数据到最终提示词的自动化生成
- 📊 **版本化追溯** — 每条提示词记录使用了哪个版本的资产

---

## 快速开始

```bash
# 初始化项目
cd production_bible
pip install -e .

# 查看资产统计
pb registry stats

# 验证所有资产
pb validate --all

# 生成第一集的提示词
pb prompt generate EP_01 --dry-run

# 运行完整管线
pb pipeline run EP_01
```

---

## 项目结构

```
production_bible/
├── 00_project/          # 项目配置、风格圣经、色彩脚本
├── 01_characters/       # 角色库（每个角色一个JSON文件）
├── 02_costumes/         # 服装/造型库
├── 03_locations/        # 地点/场景库
├── 04_props/            # 道具库
├── 05_storyboard/       # 分镜数据（剧集→场景→镜头）
├── 06_prompts/          # 生成的提示词（管线输出）
├── 07_audio/            # 音频资产
├── 08_pipeline/         # 管线运行记录
├── schemas/             # JSON Schema 定义
│   └── typescript/      # TypeScript 类型定义
├── scripts/pb/          # Python 管线引擎
├── templates/           # 资产模板
├── docs/                # 文档
└── assets/              # 参考图片等静态资源
```

---

## 管线工作流

```
剧本
  ↓
分镜 JSON（剧集→场景→镜头）
  ↓
资产注册表（加载所有角色/场景/道具/服装）
  ↓
提示词组装器（自动组合各组件为完整提示词）
  ↓
图像生成器 / 视频生成器 / 语音生成器
  ↓
字幕生成
  ↓
剪辑
  ↓
最终成片
```

---

## ID 系统

| 类型 | 前缀 | 示例 |
|------|------|------|
| 角色 | CHAR_ | CHAR_LIN_FENG |
| 服装 | COST_ | COST_LIN_FENG_DEFAULT |
| 地点 | LOC_ | LOC_SHANGHAI_BUND |
| 道具 | PROP_ | PROP_DRAGON_JADE |
| 剧集 | EP_ | EP_01 |
| 场次 | EP01_SC01 | — |
| 镜头 | EP01_SC01_SHOT_01 | — |
| 语音 | VOICE_ | VOICE_LIN_FENG |
| 音乐 | MUS_ | MUS_OPENING_THEME |
| 音效 | SFX_ | SFX_DRAGON_PULSE |

---

## 设计原则

1. **单一数据源** — 每个事实只在一个地方定义
2. **引用而非复制** — 资产通过 ID 互相引用
3. **数据驱动** — JSON/YAML/Markdown，无硬编码
4. **管线优先** — 一切设计面向自动化
5. **可扩展** — 1000+ 场景、5000+ 镜头，不降低可维护性

---

## 技术栈

- **后端**: Python 3.11+ / Click / JSON Schema / Rich
- **前端类型**: TypeScript .d.ts（从 JSON Schema 映射）
- **数据格式**: JSON / YAML / Markdown
- **版本控制**: Git

---

## 许可证

MIT

---

*Production Bible — 像管理代码一样管理影视内容。*

"""
Production Bible CLI — 命令行工具入口

用法:
    pb init <项目名>          # 初始化新项目
    pb validate --all          # 验证所有资产
    pb prompt generate EP_01   # 生成某集的提示词
    pb registry stats          # 查看资产统计
    pb index rebuild           # 重建所有索引
"""
from __future__ import annotations

import json
import sys
import logging
from pathlib import Path
from typing import Optional

import click

from .config import PipelineConfig
from .registry import AssetRegistry
from .prompter import PromptAssembler
from .validator import StoryboardValidator

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("pb")


def _find_project_root() -> Path:
    """向上查找 production_bible 项目根目录"""
    cwd = Path.cwd()
    # 检查是否在 production_bible 目录内
    for parent in [cwd] + list(cwd.parents):
        if (parent / "00_project").exists() and (parent / "schemas").exists():
            return parent
    raise click.UsageError(
        "未找到 production_bible 项目。请在项目目录内运行，或使用 pb init 创建。\n"
        f"当前目录: {cwd}"
    )


def _load_config(project_root: Path) -> PipelineConfig:
    """加载管线配置"""
    config_path = project_root / "00_project" / "pipeline_config.json"
    if config_path.exists():
        return PipelineConfig.from_file(config_path)
    # 降级：使用默认配置
    return PipelineConfig(project_root=project_root)


def _load_style_bible(project_root: Path) -> dict:
    """加载风格圣经"""
    path = project_root / "00_project" / "style_bible.json"
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def _parse_shot_id(shot_id: str) -> tuple:
    """解析 shot_id 为 (ep_id, sc_id, shot_id)"""
    parts = shot_id.split("_")
    if len(parts) >= 5:
        ep_id = f"{parts[0]}_{parts[1]}"
        sc_id = f"{parts[0]}_{parts[1]}_{parts[2]}_{parts[3]}"
        return ep_id, sc_id, shot_id
    return ("", "", shot_id)


# ================================================================
# 主命令组
# ================================================================

@click.group()
@click.version_option(version="1.0.0", prog_name="pb")
@click.pass_context
def cli(ctx):
    """Production Bible — AI影视生产管线工具

    管理角色、场景、道具、分镜，自动生成AI提示词。
    """
    ctx.ensure_object(dict)


# ================================================================
# init
# ================================================================

@cli.command()
@click.argument("project_name")
@click.option("--path", "-p", default=".", help="项目创建路径")
@click.option("--template", "-t", default="default", help="模板名称")
def init(project_name: str, path: str, template: str):
    """初始化新的 Production Bible 项目"""
    project_dir = Path(path) / "production_bible"

    if project_dir.exists():
        click.confirm(f"目录 {project_dir} 已存在，是否覆盖?", abort=True)

    click.echo(f"🎬 创建 Production Bible 项目: {project_name}")

    # 创建目录结构
    dirs = [
        "00_project", "01_characters", "02_costumes", "03_locations",
        "04_props", "05_storyboard", "06_prompts", "07_audio", "08_pipeline",
        "schemas", "scripts/pb", "templates", "docs", "assets",
    ]
    for d in dirs:
        (project_dir / d).mkdir(parents=True, exist_ok=True)

    # 创建项目配置
    config = {
        "project_name": project_name,
        "project_id": f"PROJ_{project_name.upper().replace(' ', '_')}",
        "version": "1.0.0",
        "metadata": {
            "created_at": "2026-07-15T00:00:00+08:00",
            "status": "active",
        }
    }
    with open(project_dir / "00_project" / "project_config.json", "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)

    click.echo(f"✅ 项目已创建: {project_dir}")
    click.echo(f"💡 下一步: cd {project_dir} && pb validate --all")


# ================================================================
# registry
# ================================================================

@cli.group()
def registry():
    """资产管理命令"""
    pass


@registry.command("stats")
def registry_stats():
    """显示资产统计"""
    try:
        root = _find_project_root()
        config = _load_config(root)
        reg = AssetRegistry(config)
        reg.discover_all()

        stats = reg.stats()

        click.echo("📊 资产统计")
        click.echo(f"  总资产数: {stats['total_assets']}")
        click.echo("  按类型:")
        for type_name, count in sorted(stats['by_type'].items()):
            click.echo(f"    {type_name}: {count}")
        click.echo(f"  缓存: {stats['cached']}/{stats['cache_size']}")
        click.echo(f"  损坏引用: {stats['broken_references']}")

    except Exception as e:
        click.echo(f"❌ 错误: {e}", err=True)
        sys.exit(1)


@registry.command("list")
@click.option("--type", "-t", "asset_type", help="资产类型: CHAR, LOC, PROP, COST, EP")
def registry_list(asset_type: Optional[str]):
    """列出资产"""
    try:
        root = _find_project_root()
        config = _load_config(root)
        reg = AssetRegistry(config)
        reg.discover_all()

        if asset_type:
            from .constants import AssetPrefix
            try:
                prefix = AssetPrefix(asset_type)
            except ValueError:
                click.echo(f"❌ 未知类型: {asset_type}", err=True)
                click.echo(f"   可用类型: {[p.value for p in AssetPrefix]}")
                sys.exit(1)

            items = reg.list_by_type(prefix)
        else:
            items = reg.list_all()

        for item in sorted(items, key=lambda x: x.asset_id):
            status_icon = {"approved": "✅", "draft": "📝", "review": "🔍", "archived": "📦"}.get(item.status, "  ")
            click.echo(f"  {status_icon} {item.asset_id} — {item.name_zh} (v{item.version})")

    except Exception as e:
        click.echo(f"❌ 错误: {e}", err=True)
        sys.exit(1)


@registry.command("show")
@click.argument("asset_id")
def registry_show(asset_id: str):
    """显示资产详情"""
    try:
        root = _find_project_root()
        config = _load_config(root)
        reg = AssetRegistry(config)
        reg.discover_all()

        data = reg.get(asset_id)
        if not data:
            click.echo(f"❌ 资产不存在: {asset_id}", err=True)
            sys.exit(1)

        click.echo(json.dumps(data, ensure_ascii=False, indent=2))

    except Exception as e:
        click.echo(f"❌ 错误: {e}", err=True)
        sys.exit(1)


# ================================================================
# validate
# ================================================================

@cli.group()
def validate():
    """验证命令"""
    pass


@validate.command("all")
@click.option("--layer", "-l", default=6, type=int, help="验证深度 (1-6)")
@click.option("--strict/--no-strict", default=True, help="严格模式")
def validate_all(layer: int, strict: bool):
    """验证所有资产"""
    try:
        root = _find_project_root()
        config = _load_config(root)
        reg = AssetRegistry(config)
        reg.discover_all()

        click.echo(f"🔍 开始验证 (Layer 1-{layer})...")

        validator = StoryboardValidator(reg, config)
        report = validator.validate_all(layers=layer)

        click.echo(report.details())

        if not report.is_valid and strict:
            sys.exit(1)

    except Exception as e:
        click.echo(f"❌ 错误: {e}", err=True)
        sys.exit(1)


@validate.command("asset")
@click.argument("asset_id")
def validate_asset(asset_id: str):
    """验证单个资产"""
    try:
        root = _find_project_root()
        config = _load_config(root)
        reg = AssetRegistry(config)
        reg.discover_all()

        validator = StoryboardValidator(reg, config)
        report = validator.validate_asset(asset_id)

        click.echo(report.details())

        if not report.is_valid:
            sys.exit(1)

    except Exception as e:
        click.echo(f"❌ 错误: {e}", err=True)
        sys.exit(1)


# ================================================================
# prompt
# ================================================================

@cli.group()
def prompt():
    """提示词生成命令"""
    pass


@prompt.command("generate")
@click.argument("target_id")
@click.option("--output", "-o", default=None, help="输出目录")
@click.option("--dry-run/--save", default=False, help="预览模式（不保存）")
def prompt_generate(target_id: str, output: Optional[str], dry_run: bool):
    """生成提示词

    TARGET_ID: 可以是镜头ID (EP01_SC01_SHOT_01)、场景ID (EP01_SC01) 或剧集ID (EP_01)
    """
    try:
        root = _find_project_root()
        config = _load_config(root)
        style_bible = _load_style_bible(root)
        reg = AssetRegistry(config)
        reg.discover_all()

        assembler = PromptAssembler(reg, style_bible)

        if target_id.startswith("EP_") and "_SC_" not in target_id:
            # 整集
            results = assembler.assemble_episode(target_id)
            label = f"剧集 {target_id}"
        elif "_SC_" in target_id and "_SHOT_" not in target_id:
            # 场景
            ep_id, sc_id, _ = _parse_shot_id(target_id + "_SHOT_00")
            results = assembler.assemble_scene(ep_id, sc_id)
            label = f"场景 {sc_id}"
        else:
            # 单个镜头
            result = assembler.assemble_shot(target_id)
            results = [result]
            label = f"镜头 {target_id}"

        click.echo(f"🎬 {label} — 生成 {len(results)} 个提示词\n")

        for r in results:
            click.echo(f"━━━ {r.shot_id} ━━━")
            click.echo(f"📷 正向 ({r.token_count} tokens):")
            click.echo(f"   {r.positive[:200]}...")
            click.echo(f"🚫 反向:")
            click.echo(f"   {r.negative[:200]}...")
            click.echo()

        if not dry_run and output:
            output_dir = Path(output)
            assembler.save_prompts(
                target_id if target_id.startswith("EP_") else _parse_shot_id(target_id)[0],
                output_dir
            )
            click.echo(f"✅ 已保存到: {output_dir}")

    except Exception as e:
        click.echo(f"❌ 错误: {e}", err=True)
        logger.exception("提示词生成失败")
        sys.exit(1)


@prompt.command("export")
@click.argument("episode_id")
@click.option("--format", "-f", "fmt", default="json", help="导出格式: json, txt, comfyui")
@click.option("--output", "-o", required=True, help="输出目录")
def prompt_export(episode_id: str, fmt: str, output: str):
    """导出生成的提示词"""
    try:
        root = _find_project_root()
        config = _load_config(root)
        style_bible = _load_style_bible(root)
        reg = AssetRegistry(config)
        reg.discover_all()

        assembler = PromptAssembler(reg, style_bible)
        results = assembler.assemble_episode(episode_id)

        output_dir = Path(output)
        output_dir.mkdir(parents=True, exist_ok=True)

        if fmt == "txt":
            # 导出为纯文本
            for r in results:
                txt_file = output_dir / f"{r.shot_id}.txt"
                with open(txt_file, "w", encoding="utf-8") as f:
                    f.write(f"# {r.shot_id} - Positive Prompt\n")
                    f.write(r.positive)
                    f.write(f"\n\n# {r.shot_id} - Negative Prompt\n")
                    f.write(r.negative)
                click.echo(f"  ✅ {txt_file}")

        elif fmt == "comfyui":
            # 导出为 ComfyUI 工作流格式
            workflow = {
                "prompts": [
                    {
                        "shot_id": r.shot_id,
                        "positive": r.positive,
                        "negative": r.negative,
                        "width": config.image.default_width,
                        "height": config.image.default_height,
                        "steps": config.image.steps,
                        "cfg": config.image.cfg_scale,
                    }
                    for r in results
                ]
            }
            wf_file = output_dir / f"{episode_id}_comfyui.json"
            with open(wf_file, "w", encoding="utf-8") as f:
                json.dump(workflow, f, ensure_ascii=False, indent=2)
            click.echo(f"  ✅ {wf_file}")

        else:
            # 默认JSON
            assembler.save_prompts(episode_id, output_dir)
            click.echo(f"  ✅ 已保存 {len(results)} 个提示词到 {output_dir}")

    except Exception as e:
        click.echo(f"❌ 错误: {e}", err=True)
        sys.exit(1)


# ================================================================
# pipeline
# ================================================================

@cli.group()
def pipeline():
    """管线命令"""
    pass


@pipeline.command("run")
@click.argument("episode_id")
@click.option("--dry-run/--execute", default=False, help="预览模式（仅验证，不生成）")
@click.option("--verbose", "-v", is_flag=True, help="详细输出")
def pipeline_run(episode_id: str, dry_run: bool, verbose: bool):
    """运行生产管线

    执行: 验证 → 解析引用 → 生成提示词 → 保存输出
    """
    if verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    try:
        root = _find_project_root()
        config = _load_config(root)
        style_bible = _load_style_bible(root)
        reg = AssetRegistry(config)
        reg.discover_all()

        click.echo(f"🚀 运行管线: {episode_id}\n")

        # Step 1: 验证
        click.echo("Step 1/4: 验证资产...")
        validator = StoryboardValidator(reg, config)
        report = validator.validate_all(layers=4)
        if not report.is_valid:
            click.echo(report.details())
            if not dry_run:
                click.echo("❌ 验证失败，管线中止。")
                sys.exit(1)
        else:
            click.echo("  ✅ 验证通过")

        # Step 2: 加载风格圣经
        click.echo("Step 2/4: 加载风格配置...")
        if not style_bible:
            click.echo("  ⚠️ 未找到风格圣经，使用默认配置")
        else:
            click.echo(f"  ✅ 风格圣经 v{style_bible.get('version', 'unknown')}")

        # Step 3: 生成提示词
        click.echo("Step 3/4: 生成提示词...")
        assembler = PromptAssembler(reg, style_bible)
        results = assembler.assemble_episode(episode_id)
        click.echo(f"  ✅ 生成 {len(results)} 个提示词")

        # Step 4: 保存
        if not dry_run:
            click.echo("Step 4/4: 保存输出...")
            output_dir = config.prompts_output_path
            saved = assembler.save_prompts(episode_id, output_dir)
            click.echo(f"  ✅ 已保存 {len(saved)} 个文件到 {output_dir}")

            # 写运行报告
            run_report = {
                "episode_id": episode_id,
                "shots_processed": len(results),
                "total_tokens": sum(r.token_count for r in results),
                "status": "success",
                "style_bible_version": style_bible.get("version", "unknown"),
                "pipeline_version": "1.0.0",
            }
            report_path = config.prompts_output_path / episode_id / "run_report.json"
            report_path.parent.mkdir(parents=True, exist_ok=True)
            with open(report_path, "w", encoding="utf-8") as f:
                json.dump(run_report, f, ensure_ascii=False, indent=2)

        click.echo(f"\n🎉 管线运行{'预览' if dry_run else ''}完成!")

    except Exception as e:
        click.echo(f"❌ 管线运行失败: {e}", err=True)
        logger.exception("管线运行失败")
        sys.exit(1)


# ================================================================
# index
# ================================================================

@cli.command("index")
@click.option("--rebuild/--list", default=True, help="重建所有索引")
def rebuild_indexes(rebuild: bool):
    """重建资产索引"""
    try:
        root = _find_project_root()
        config = _load_config(root)
        reg = AssetRegistry(config)
        reg.discover_all()

        if rebuild:
            reg.rebuild_indexes()
            click.echo("✅ 所有索引已重建")

    except Exception as e:
        click.echo(f"❌ 错误: {e}", err=True)
        sys.exit(1)


# ================================================================
# 入口
# ================================================================

def main():
    """CLI入口"""
    cli()


if __name__ == "__main__":
    main()

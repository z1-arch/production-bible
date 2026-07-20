"""
资产注册表 —— 所有资产的单一加载入口

功能：
- 扫描各资产目录，发现所有资产文件
- 按ID索引，提供 O(1) 查询
- LRU 缓存，避免重复加载
- 解析引用关系
- 支持热重载
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any, Type, TypeVar, Iterator
from dataclasses import dataclass, field
from collections import OrderedDict
from datetime import datetime, timezone

from .constants import AssetPrefix, PREFIX_TO_DIR, INDEX_FILE_NAME
from .config import PipelineConfig

logger = logging.getLogger(__name__)

T = TypeVar("T")


@dataclass
class AssetInfo:
    """资产元信息（轻量级，用于快速索引）"""
    asset_id: str
    asset_type: AssetPrefix
    file_path: Path
    version: str
    name_zh: str = ""
    status: str = "draft"
    loaded_at: Optional[datetime] = None


class AssetRegistry:
    """
    资产注册表

    用法:
        registry = AssetRegistry(config)
        registry.discover_all()

        # 查询
        char = registry.get("CHAR_LIN_FENG")
        loc = registry.get("LOC_SHANGHAI_BUND")

        # 按类型列出
        for info in registry.list_by_type(AssetPrefix.CHARACTER):
            print(info.asset_id, info.name_zh)

        # 获取统计数据
        stats = registry.stats()
    """

    def __init__(self, config: PipelineConfig, cache_size: int = 256):
        self.config = config
        self._cache_size = cache_size

        # 主索引: asset_id → AssetInfo
        self._index: Dict[str, AssetInfo] = {}

        # 数据缓存: asset_id → parsed JSON data (LRU)
        self._cache: OrderedDict[str, Dict[str, Any]] = OrderedDict()

        # 反向索引: 类型 → asset_id列表
        self._type_index: Dict[AssetPrefix, List[str]] = {
            p: [] for p in AssetPrefix
        }

        # 引用图: asset_id → [被引用的 asset_id 列表]
        self._reference_graph: Dict[str, List[str]] = {}

    # ================================================================
    # 资产发现
    # ================================================================

    def discover_all(self) -> int:
        """扫描所有目录，发现全部资产。返回发现的资产总数。"""
        self._index.clear()
        self._cache.clear()
        for t in self._type_index:
            self._type_index[t].clear()

        count = 0
        for prefix, dir_name in PREFIX_TO_DIR.items():
            asset_dir = self.config.project_root / dir_name
            if not asset_dir.exists():
                logger.debug(f"目录不存在，跳过: {asset_dir}")
                continue

            discovered = self._discover_directory(asset_dir, prefix)
            count += discovered

        logger.info(f"资产发现完成: 共 {count} 个资产")
        self._build_reference_graph()
        return count

    def _discover_directory(self, directory: Path, prefix: AssetPrefix) -> int:
        """扫描单个目录，发现其中的资产文件"""
        count = 0
        for json_file in directory.rglob("*.json"):
            # 跳过索引文件和模板文件
            if json_file.name.startswith("INDEX"):
                continue
            if json_file.name.endswith("_template.json"):
                continue

            try:
                info = self._parse_asset_info(json_file, prefix)
                if info:
                    self._index[info.asset_id] = info
                    self._type_index[prefix].append(info.asset_id)
                    count += 1
            except json.JSONDecodeError as e:
                logger.warning(f"JSON解析失败: {json_file} — {e}")
            except Exception as e:
                logger.warning(f"资产发现错误: {json_file} — {e}")

        return count

    def _parse_asset_info(self, file_path: Path, prefix: AssetPrefix) -> Optional[AssetInfo]:
        """解析资产文件，提取元信息（不加载完整数据）"""
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        asset_id = data.get("asset_id") or data.get("episode_id") or data.get("project_id")
        if not asset_id:
            logger.warning(f"缺少ID字段: {file_path}")
            return None

        # 提取中文名称
        name = data.get("name", {})
        if isinstance(name, dict):
            name_zh = name.get("zh_CN", asset_id)
        else:
            name_zh = str(name)

        # 对于剧集
        if "title" in data and isinstance(data["title"], dict):
            name_zh = data["title"].get("zh_CN", name_zh)

        return AssetInfo(
            asset_id=asset_id,
            asset_type=prefix,
            file_path=file_path,
            version=data.get("version", "0.0.0"),
            name_zh=name_zh,
            status=data.get("status") or data.get("metadata", {}).get("status", "draft"),
        )

    # ================================================================
    # 资产加载与缓存
    # ================================================================

    def get(self, asset_id: str) -> Optional[Dict[str, Any]]:
        """获取完整资产数据（带LRU缓存）"""
        # 检查缓存
        if asset_id in self._cache:
            # LRU: 移到末尾
            self._cache.move_to_end(asset_id)
            return self._cache[asset_id]

        # 查找索引
        info = self._index.get(asset_id)
        if not info:
            logger.warning(f"资产未找到: {asset_id}")
            return None

        # 加载文件
        try:
            with open(info.file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            logger.error(f"加载资产失败: {info.file_path} — {e}")
            return None

        # 加入缓存
        self._cache[asset_id] = data
        info.loaded_at = datetime.now(timezone.utc)

        # LRU 淘汰
        while len(self._cache) > self._cache_size:
            oldest = next(iter(self._cache))
            self._cache.pop(oldest)
            logger.debug(f"缓存淘汰: {oldest}")

        return data

    def get_batch(self, asset_ids: List[str]) -> Dict[str, Optional[Dict[str, Any]]]:
        """批量加载资产"""
        return {aid: self.get(aid) for aid in asset_ids}

    def preload_all(self) -> int:
        """预加载所有资产到缓存。返回加载数量。"""
        count = 0
        for asset_id in self._index:
            if asset_id not in self._cache:
                self.get(asset_id)
                count += 1
        logger.info(f"预加载完成: {count} 个资产")
        return count

    def invalidate(self, asset_id: str) -> None:
        """使缓存中的资产失效（文件修改后调用）"""
        self._cache.pop(asset_id, None)
        info = self._index.get(asset_id)
        if info:
            info.loaded_at = None
        logger.debug(f"缓存失效: {asset_id}")

    def reload(self, asset_id: str) -> Optional[Dict[str, Any]]:
        """强制重新加载资产"""
        self.invalidate(asset_id)
        return self.get(asset_id)

    # ================================================================
    # 查询方法
    # ================================================================

    def exists(self, asset_id: str) -> bool:
        """检查资产是否存在"""
        return asset_id in self._index

    def list_by_type(self, prefix: AssetPrefix) -> List[AssetInfo]:
        """按类型列出所有资产信息"""
        return [self._index[aid] for aid in self._type_index.get(prefix, []) if aid in self._index]

    def list_all(self) -> List[AssetInfo]:
        """列出所有资产"""
        return list(self._index.values())

    def find_by_name(self, name: str, prefix: Optional[AssetPrefix] = None) -> List[AssetInfo]:
        """按名称搜索资产（模糊匹配）"""
        results = []
        items = self._type_index.get(prefix, []) if prefix else self._index.keys()
        for aid in items:
            info = self._index.get(aid)
            if info and name.lower() in info.name_zh.lower():
                results.append(info)
        return results

    def find_by_tag(self, tag: str) -> List[AssetInfo]:
        """按标签搜索资产"""
        results = []
        for info in self._index.values():
            data = self._cache.get(info.asset_id) or self.get(info.asset_id)
            if data:
                tags = data.get("tags", [])
                if tag in tags:
                    results.append(info)
        return results

    def get_characters_in_episode(self, episode_id: str) -> List[str]:
        """获取某集所有出场角色ID"""
        ep_data = self.get(episode_id)
        if not ep_data:
            return []

        character_ids = set()
        for scene in ep_data.get("scenes", []):
            for char_entry in scene.get("characters_in_scene", []):
                cid = char_entry.get("character_id")
                if cid:
                    character_ids.add(cid)
        return list(character_ids)

    def get_locations_in_episode(self, episode_id: str) -> List[str]:
        """获取某集所有场景地点ID"""
        ep_data = self.get(episode_id)
        if not ep_data:
            return []

        location_ids = set()
        for scene in ep_data.get("scenes", []):
            loc = scene.get("location", {})
            lid = loc.get("asset_id")
            if lid:
                location_ids.add(lid)
        return list(location_ids)

    def get_props_in_episode(self, episode_id: str) -> List[str]:
        """获取某集所有道具ID"""
        ep_data = self.get(episode_id)
        if not ep_data:
            return []

        prop_ids = set()
        for scene in ep_data.get("scenes", []):
            for shot in scene.get("shots", []):
                for prop_entry in shot.get("props_in_shot", []):
                    pid = prop_entry.get("prop_id")
                    if pid:
                        prop_ids.add(pid)
        return list(prop_ids)

    # ================================================================
    # 引用图
    # ================================================================

    def _build_reference_graph(self) -> None:
        """构建资产间的引用关系图"""
        self._reference_graph.clear()

        # 扫描剧集中的引用
        for aid in self._type_index.get(AssetPrefix.EPISODE, []):
            refs = []
            refs.extend(self.get_characters_in_episode(aid))
            refs.extend(self.get_locations_in_episode(aid))
            refs.extend(self.get_props_in_episode(aid))
            self._reference_graph[aid] = list(set(refs))

        # 扫描角色中的引用（服装、语音）
        for aid in self._type_index.get(AssetPrefix.CHARACTER, []):
            char_data = self.get(aid)
            if not char_data:
                continue
            refs = []
            for outfit in char_data.get("outfits", []):
                cid = outfit.get("costume_id")
                if cid:
                    refs.append(cid)
            voice = char_data.get("voice", {})
            self._reference_graph[aid] = refs

    def get_references(self, asset_id: str) -> List[str]:
        """获取某资产引用的其他资产"""
        return self._reference_graph.get(asset_id, [])

    def get_referenced_by(self, asset_id: str) -> List[str]:
        """获取引用了某资产的其他资产"""
        return [aid for aid, refs in self._reference_graph.items() if asset_id in refs]

    def validate_references(self) -> List[str]:
        """验证所有引用。返回损坏引用的列表。"""
        broken = []
        for aid, refs in self._reference_graph.items():
            for ref_id in refs:
                if not self.exists(ref_id):
                    msg = f"{aid} → {ref_id} (不存在)"
                    broken.append(msg)
                    logger.warning(f"损坏的引用: {msg}")
        return broken

    # ================================================================
    # 索引导出
    # ================================================================

    def rebuild_indexes(self) -> None:
        """重建所有目录的 INDEX.json 文件"""
        for prefix, dir_name in PREFIX_TO_DIR.items():
            asset_dir = self.config.project_root / dir_name
            if not asset_dir.exists():
                continue

            entries = []
            for aid in self._type_index.get(prefix, []):
                info = self._index.get(aid)
                if info and info.file_path.parent == asset_dir:
                    entries.append({
                        "asset_id": info.asset_id,
                        "name_zh": info.name_zh,
                        "version": info.version,
                        "status": info.status,
                        "file": str(info.file_path.relative_to(asset_dir)),
                    })

            index_path = asset_dir / INDEX_FILE_NAME
            with open(index_path, "w", encoding="utf-8") as f:
                json.dump({
                    "type": prefix.value,
                    "count": len(entries),
                    "generated_at": datetime.now(timezone.utc).isoformat(),
                    "entries": entries,
                }, f, ensure_ascii=False, indent=2)

        logger.info("所有索引文件已重建")

    # ================================================================
    # 统计
    # ================================================================

    def stats(self) -> Dict[str, Any]:
        """获取资产统计"""
        return {
            "total_assets": len(self._index),
            "by_type": {
                prefix.value: len(ids)
                for prefix, ids in self._type_index.items()
                if ids
            },
            "cached": len(self._cache),
            "cache_size": self._cache_size,
            "broken_references": len(self.validate_references()),
            "total_references": sum(len(r) for r in self._reference_graph.values()),
        }

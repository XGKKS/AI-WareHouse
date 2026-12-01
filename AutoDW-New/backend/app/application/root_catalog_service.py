from typing import Any, Dict, List


class RootCatalogService:
    """Application operations for standard and historical root catalogs."""

    def __init__(self, load_standard, save_standard, load_historical, save_historical, normalize_standard, enrich_standard, domains, load_legacy=None, merge_new_roots=None):
        self._load_standard, self._save_standard = load_standard, save_standard
        self._load_historical, self._save_historical = load_historical, save_historical
        self._normalize, self._enrich, self._domains = normalize_standard, enrich_standard, domains
        self._load_legacy = load_legacy
        self._merge_new_roots = merge_new_roots

    def word_roots(self): return {"code": 0, "data": self._load_standard()}
    def save_word_roots(self, roots: List[Dict[str, Any]]):
        self._save_standard(roots)
        return {"code": 0, "message": "词根保存成功"}
    def clear_word_roots(self): return self.save_word_roots([]) | {"message": "标准词根已清除"}

    def standard_roots(self):
        roots = self._load_standard()
        enriched = self._enrich(roots, self._load_historical())
        if enriched != roots: self._save_standard(enriched)
        return {"code": 0, "data": enriched}

    def update_standard_root(self, root_id: str, payload: Dict[str, Any]):
        roots = self._load_standard()
        index = next((i for i, root in enumerate(roots) if str(root.get("root_id") or "") == root_id), -1)
        if index < 0: return {"code": 1, "message": "标准词根不存在"}
        updated = self._normalize({**roots[index], **payload, "root_id": root_id}, roots[index])
        roots[index] = updated
        self._save_standard(roots)
        return {"code": 0, "message": "标准词根更新成功", "data": updated}

    def delete_standard_root(self, root_id: str):
        roots = self._load_standard()
        remaining = [root for root in roots if str(root.get("root_id") or "") != root_id]
        if len(remaining) == len(roots): return {"code": 1, "message": "标准词根不存在"}
        self._save_standard(remaining)
        return {"code": 0, "message": "标准词根删除成功", "data": remaining}

    def historical_roots(self): return {"code": 0, "data": self._load_historical()}
    def save_historical_roots(self, roots):
        self._save_historical(roots)
        return {"code": 0, "message": "historical roots saved"}
    def save_new_roots(self, roots):
        if not self._merge_new_roots:
            return {"code": 1, "message": "新词根合并服务未配置"}
        self._merge_new_roots(roots)
        return {"code": 0, "message": f"成功保存 {len(roots)} 条新词根"}
    def history_fields(self): return {"code": 0, "data": self._load_legacy() if self._load_legacy else []}
    def business_domains(self): return {"code": 0, "data": self._domains}

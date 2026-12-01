import re
from typing import Dict, List, Tuple


MAX_ROOTS_PER_REQUEST = 50
COMMON_ROOTS_COUNT = 20


def classify_roots_by_domain(roots: list) -> Dict[str, list]:
    domain_map = {}
    for root in roots:
        domain = root.get("business_domain", "基础通用")
        domain_map.setdefault(domain, []).append(root)
    return domain_map


def identify_target_domains(description: str, domain_map: Dict[str, list]) -> List[str]:
    description_lower = description.lower()
    return [domain for domain in domain_map if domain != "基础通用" and domain in description_lower]


def extract_keywords_from_description(description: str) -> List[str]:
    chinese_words = re.findall(r"[\u4e00-\u9fa5]+", description)
    stopwords = {"的", "了", "和", "是", "在", "有", "与", "或", "等", "及", "包含", "包括", "以及"}
    keywords = [word for word in chinese_words if len(word) >= 2 and word not in stopwords]
    expanded_keywords = set(keywords)
    for keyword in keywords:
        for index in range(2, len(keyword)):
            prefix = keyword[:index]
            suffix = keyword[index:]
            if len(prefix) >= 2:
                expanded_keywords.add(prefix)
            if len(suffix) >= 2:
                expanded_keywords.add(suffix)
    return sorted(expanded_keywords, key=lambda item: -len(item))


def filter_roots_by_keywords(keywords: List[str], roots: list, max_count: int = MAX_ROOTS_PER_REQUEST) -> Tuple[List[dict], List[dict]]:
    matched = []
    unmatched = []
    for root in roots:
        chinese_name = root.get("chinese_name", "")
        full_root = root.get("full_root", "").lower()
        abbr_root = root.get("abbr_root", "").lower()
        if any(keyword in chinese_name or keyword in full_root or keyword in abbr_root for keyword in keywords):
            matched.append(root)
        else:
            unmatched.append(root)
    return matched[:max_count], unmatched


def get_common_roots(roots: list, count: int = COMMON_ROOTS_COUNT) -> List[dict]:
    return roots[:count] if len(roots) > count else roots


class RootSelectionService:
    def __init__(self, load_roots, format_roots, logger):
        self._load_roots = load_roots
        self._format_roots = format_roots
        self._logger = logger

    def filter_and_prepare(self, description: str, priority: str = "full") -> Tuple[list, str]:
        all_roots = self._load_roots()
        if not all_roots:
            self._logger.info("标准词根库为空，返回空列表")
            return [], "无"

        domain_map = classify_roots_by_domain(all_roots)
        self._logger.info("词根按业务域分类: %s", list(domain_map.keys()))
        target_domains = identify_target_domains(description, domain_map)
        selected_roots = []
        matched_chinese_names = set()

        if target_domains:
            for domain in target_domains:
                for root in domain_map.get(domain, []):
                    if root.get("chinese_name") not in matched_chinese_names:
                        selected_roots.append(root)
                        matched_chinese_names.add(root.get("chinese_name"))
            self._logger.info("按业务域筛选: %s 条", len(selected_roots))
        else:
            self._logger.info("未识别到特定业务域，将使用所有词根")

        keywords = extract_keywords_from_description(description)
        if keywords:
            self._logger.info("从描述中提取关键词: %s", keywords)
            matched_by_keyword, _ = filter_roots_by_keywords(keywords, all_roots, MAX_ROOTS_PER_REQUEST)
            self._logger.info("关键词匹配: %s 条", len(matched_by_keyword))
            for root in matched_by_keyword:
                if root.get("chinese_name") not in matched_chinese_names:
                    selected_roots.append(root)
                    matched_chinese_names.add(root.get("chinese_name"))
            self._logger.info("关键词筛选后: %s 条", len(selected_roots))

        if len(selected_roots) < MAX_ROOTS_PER_REQUEST:
            for root in all_roots:
                if len(selected_roots) >= MAX_ROOTS_PER_REQUEST:
                    break
                if root.get("chinese_name") not in matched_chinese_names:
                    selected_roots.append(root)
                    matched_chinese_names.add(root.get("chinese_name"))
            self._logger.info("补充词根后: %s 条", len(selected_roots))

        selected_roots = selected_roots[:MAX_ROOTS_PER_REQUEST]
        return selected_roots, self._format_roots(selected_roots, priority)

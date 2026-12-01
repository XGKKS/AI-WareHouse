from typing import Any, Callable, Dict, List


class GovernanceInputService:
    """Prepare historical roots for an asynchronous governance task."""

    def __init__(self, load_historical: Callable[[], List[Dict[str, Any]]], load_standard: Callable[[], List[Dict[str, Any]]], prepare, filter_against_standard):
        self._load_historical = load_historical
        self._load_standard = load_standard
        self._prepare = prepare
        self._filter = filter_against_standard

    def prepare(self) -> Dict[str, Any]:
        historical = self._load_historical()
        standard_roots = self._load_standard()
        prepared_historical = self._prepare(historical)
        filter_result = self._filter(prepared_historical, standard_roots)
        return {
            "historical": historical,
            "standard_roots": standard_roots,
            "prepared_historical": prepared_historical,
            "filtered_historical": filter_result["kept"],
            "filter_result": filter_result,
        }

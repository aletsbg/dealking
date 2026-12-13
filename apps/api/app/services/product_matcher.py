
import re
from dataclasses import dataclass
from typing import Any

from app.services.product_classifier import normalize_text
from app.services.product_feature_extractor import product_feature_extractor


@dataclass
class ProductMatch:
    similarity_score: int
    matched: bool
    matched_features: list[str]
    different_features: list[str]


MINIMUM_MATCH_SCORE = 80


def extract_product_features(
    title: str,
    description: str | None = None,
    category: str | None = None,
) -> dict[str, Any]:
    """
    Backward-compatible wrapper around the new feature extractor.
    """
    features = product_feature_extractor.extract(
        title=title,
        description=description,
        category=category,
    )

    # Keep legacy keys used by the original desktop PC matcher.
    features["ram"] = (
        f'{features["memory_gb"]}GB'
        if features.get("memory_gb") is not None
        else None
    )

    if features.get("storage_capacity_gb") is not None:
        features["storage"] = {
            "capacity_gb": features["storage_capacity_gb"],
            "type": (features.get("storage_type") or "").lower(),
        }
    else:
        features["storage"] = None

    return features


def _normalized(value: Any) -> str:
    return normalize_text(str(value or ""))


def _same(a: Any, b: Any) -> bool:
    if a is None or b is None:
        return False

    if isinstance(a, dict) and isinstance(b, dict):
        return a == b

    return _normalized(a) == _normalized(b)


def _result(
    matched_features: list[str],
    different_features: list[str],
    earned: int,
    possible: int,
) -> ProductMatch:
    if possible <= 0:
        return ProductMatch(0, False, [], different_features)

    score = round((earned / possible) * 100)

    return ProductMatch(
        similarity_score=score,
        matched=score >= MINIMUM_MATCH_SCORE,
        matched_features=matched_features,
        different_features=different_features,
    )


def _compare_weighted(
    product_a: dict[str, Any],
    product_b: dict[str, Any],
    weights: dict[str, int],
    required: tuple[str, ...] = (),
) -> ProductMatch:
    matched_features = []
    different_features = []
    earned = 0
    possible = sum(weights.values())

    for feature in required:
        if not product_a.get(feature) or not product_b.get(feature):
            return ProductMatch(
                0,
                False,
                [],
                [feature],
            )

        if not _same(product_a[feature], product_b[feature]):
            return ProductMatch(
                0,
                False,
                [],
                [feature],
            )

    for feature, weight in weights.items():
        value_a = product_a.get(feature)
        value_b = product_b.get(feature)

        if value_a is None or value_b is None:
            continue

        if _same(value_a, value_b):
            earned += weight
            matched_features.append(feature)
        else:
            different_features.append(feature)

    return _result(
        matched_features,
        different_features,
        earned,
        possible,
    )



def _compare_desktop_pcs(
    product_a: dict[str, Any],
    product_b: dict[str, Any],
) -> ProductMatch:
    # CPU and GPU must always match.
    for feature in ("cpu", "gpu"):
        if not product_a.get(feature) or not product_b.get(feature):
            return ProductMatch(0, False, [], [feature])

        if not _same(product_a[feature], product_b[feature]):
            return ProductMatch(0, False, [], [feature])

    # Different known VRAM capacities are not comparable.
    vram_a = product_a.get("vram_gb")
    vram_b = product_b.get("vram_gb")

    if vram_a is not None and vram_b is not None and vram_a != vram_b:
        return ProductMatch(0, False, ["cpu", "gpu"], ["vram_gb"])

    # Support legacy RAM/storage fields for backward compatibility.
    def get_memory_gb(product: dict[str, Any]) -> Any:
        value = product.get("memory_gb")
        if value is not None:
            return value

        legacy_ram = str(product.get("ram") or "")
        match = re.search(r"(\d+)\s*gb", legacy_ram, re.IGNORECASE)
        return int(match.group(1)) if match else None

    def get_storage_capacity(product: dict[str, Any]) -> Any:
        value = product.get("storage_capacity_gb")
        if value is not None:
            return value

        legacy_storage = product.get("storage")
        if isinstance(legacy_storage, dict):
            return legacy_storage.get("capacity_gb")
        return None

    def get_storage_type(product: dict[str, Any]) -> Any:
        value = product.get("storage_type")
        if value is not None:
            return value

        legacy_storage = product.get("storage")
        if isinstance(legacy_storage, dict):
            return legacy_storage.get("type")
        return None

    features_a = {
        "cpu": product_a.get("cpu"),
        "gpu": product_a.get("gpu"),
        "vram_gb": vram_a,
        "brand": product_a.get("brand"),
        "gpu_edition": product_a.get("gpu_edition"),
        "ram_type": product_a.get("ram_type"),
        "memory_gb": get_memory_gb(product_a),
        "storage_type": get_storage_type(product_a),
        "storage_capacity_gb": get_storage_capacity(product_a),
    }

    features_b = {
        "cpu": product_b.get("cpu"),
        "gpu": product_b.get("gpu"),
        "vram_gb": vram_b,
        "brand": product_b.get("brand"),
        "gpu_edition": product_b.get("gpu_edition"),
        "ram_type": product_b.get("ram_type"),
        "memory_gb": get_memory_gb(product_b),
        "storage_type": get_storage_type(product_b),
        "storage_capacity_gb": get_storage_capacity(product_b),
    }

    weights = {
        "cpu": 30,
        "gpu": 25,
        "vram_gb": 10,
        "brand": 5,
        "gpu_edition": 5,
        "ram_type": 8,
        "memory_gb": 7,
        "storage_type": 4,
        "storage_capacity_gb": 6,
    }

    matched_features = []
    different_features = []
    earned = 0
    possible = 0

    for feature, weight in weights.items():
        value_a = features_a.get(feature)
        value_b = features_b.get(feature)

        # Unknown information is excluded from the comparison.
        if value_a is None or value_b is None:
            continue

        possible += weight

        if _same(value_a, value_b):
            earned += weight
            matched_features.append(feature)
        else:
            different_features.append(feature)

    return _result(
        matched_features,
        different_features,
        earned,
        possible,
    )


def _compare_gpu(
    product_a: dict[str, Any],
    product_b: dict[str, Any],
) -> ProductMatch:
    # GPU chip model is mandatory.
    if not product_a.get("gpu") or not product_b.get("gpu"):
        return ProductMatch(0, False, [], ["gpu"])

    if not _same(product_a["gpu"], product_b["gpu"]):
        return ProductMatch(0, False, [], ["gpu"])

    # Different known VRAM capacities are not comparable.
    vram_a = product_a.get("vram_gb")
    vram_b = product_b.get("vram_gb")

    if vram_a is not None and vram_b is not None and vram_a != vram_b:
        return ProductMatch(
            0,
            False,
            ["gpu"],
            ["vram_gb"],
        )

    # Manufacturer and board edition are soft matching features.
    # Missing information does not automatically disqualify a match.
    weights = {
        "gpu": 80,
        "vram_gb": 10,
        "brand": 5,
        "gpu_edition": 5,
    }

    return _compare_weighted(
        product_a,
        product_b,
        weights,
        required=("gpu",),
    )



def _compare_cpu(
    product_a: dict[str, Any],
    product_b: dict[str, Any],
) -> ProductMatch:
    if not product_a.get("cpu") or not product_b.get("cpu"):
        return ProductMatch(0, False, [], ["cpu"])

    if not _same(product_a["cpu"], product_b["cpu"]):
        return ProductMatch(0, False, [], ["cpu"])

    return ProductMatch(100, True, ["cpu"], [])


def _compare_ram(
    product_a: dict[str, Any],
    product_b: dict[str, Any],
) -> ProductMatch:
    weights = {
        "ram_type": 40,
        "memory_gb": 40,
        "ram_frequency_mhz": 20,
    }

    return _compare_weighted(
        product_a,
        product_b,
        weights,
        required=("ram_type", "memory_gb"),
    )


def _compare_storage(
    product_a: dict[str, Any],
    product_b: dict[str, Any],
) -> ProductMatch:
    weights = {
        "storage_type": 35,
        "storage_capacity_gb": 45,
        "storage_interface": 20,
    }

    return _compare_weighted(
        product_a,
        product_b,
        weights,
        required=("storage_type", "storage_capacity_gb"),
    )


def _compare_motherboard(
    product_a: dict[str, Any],
    product_b: dict[str, Any],
) -> ProductMatch:
    weights = {
        "socket": 50,
        "chipset": 50,
    }

    return _compare_weighted(
        product_a,
        product_b,
        weights,
        required=("socket", "chipset"),
    )


def _compare_psu(
    product_a: dict[str, Any],
    product_b: dict[str, Any],
) -> ProductMatch:
    weights = {
        "power_w": 60,
        "brand": 20,
        "model": 20,
    }

    return _compare_weighted(
        product_a,
        product_b,
        weights,
        required=("power_w",),
    )


def compare_products(
    product_a: dict[str, Any],
    product_b: dict[str, Any],
    category: str | None = None,
) -> ProductMatch:
    """
    Compare two products using category-specific rules.

    If category is omitted, use the category stored in the feature data.
    """

    category = (
        category
        or product_a.get("category")
        or product_b.get("category")
    )

    if not category or (
        product_a.get("category")
        and product_b.get("category")
        and product_a["category"] != product_b["category"]
    ):
        return ProductMatch(0, False, [], ["category"])

    matchers = {
        "desktop_computers": _compare_desktop_pcs,
        "gpu": _compare_gpu,
        "cpu": _compare_cpu,
        "ram": _compare_ram,
        "storage": _compare_storage,
        "motherboard": _compare_motherboard,
        "psu": _compare_psu,
    }

    matcher = matchers.get(category)

    if matcher is None:
        return ProductMatch(0, False, [], ["category"])

    return matcher(product_a, product_b)

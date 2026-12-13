
import re
from dataclasses import dataclass
from typing import Any


@dataclass
class ProductMatch:
    similarity_score: int
    matched: bool
    matched_features: list[str]
    different_features: list[str]


def normalize_text(value: str) -> str:
    value = value.lower()
    value = re.sub(r"[^a-z0-9а-я\s]", " ", value)
    return " ".join(value.split())


def extract_product_features(
    title: str,
    description: str | None = None,
) -> dict[str, Any]:

    text = normalize_text(f"{title} {description or ''}")

    features = {
        "brand": None,
        "model": None,
        "cpu": None,
        "gpu": None,
        "ram": None,
        "storage": None,
        "condition": None,
    }

    # CPU: AMD Ryzen
    cpu_match = re.search(
        r"ryzen\s*[3579]\s*\d{4,5}[a-z]*",
        text,
    )

    # CPU: Intel Core
    if not cpu_match:
        cpu_match = re.search(
            r"i[3579]\s*[- ]?\s*\d{4,5}[a-z]*",
            text,
        )

    if cpu_match:
        features["cpu"] = cpu_match.group(0).replace(" ", "")

    # GPU: NVIDIA GeForce RTX / GTX
    gpu_match = re.search(
        r"(?:geforce\s*)?(?:rtx|gtx)\s*\d{3,4}(?:\s*ti)?",
        text,
    )

    if gpu_match:
        gpu_value = re.sub(r"\s+", "", gpu_match.group(0))
        gpu_value = gpu_value.replace("geforce", "")
        features["gpu"] = gpu_value

    # RAM
    ram_match = re.search(
        r"(\d{1,3})\s*gb\s*(?:ddr[345]\s*)?ram",
        text,
    )

    if not ram_match:
        ram_match = re.search(
            r"(\d{1,3})\s*gb\s*ddr[345]",
            text,
        )

    if ram_match:
        features["ram"] = f"{ram_match.group(1)}GB"

    # Storage: SSD / HDD
    storage_match = re.search(
        r"(\d+(?:\.\d+)?)\s*(tb|gb)\s*(nvme\s*)?(ssd|hdd)",
        text,
    )

    if storage_match:
        amount = float(storage_match.group(1))
        unit = storage_match.group(2)

        if unit == "tb":
            amount *= 1024

        features["storage"] = {
            "capacity_gb": int(amount),
            "type": storage_match.group(4),
        }

    # Condition
    if re.search(
        r"\b(used|second hand|втора употреба)\b",
        text,
    ):
        features["condition"] = "used"

    elif re.search(
        r"\b(new|brand new|нов)\b",
        text,
    ):
        features["condition"] = "new"

    return features


def compare_products(
    product_a: dict[str, Any],
    product_b: dict[str, Any],
) -> ProductMatch:

    weights = {
        "cpu": 30,
        "gpu": 30,
        "ram": 15,
        "storage": 15,
        "condition": 10,
    }

    # CPU and GPU are mandatory for a valid PC comparison.
    if not product_a.get("cpu") or not product_b.get("cpu"):
        return ProductMatch(0, False, [], [])

    if not product_a.get("gpu") or not product_b.get("gpu"):
        return ProductMatch(0, False, [], [])

    # CPU and GPU must match exactly.
    if normalize_text(str(product_a["cpu"])) != normalize_text(str(product_b["cpu"])):
        return ProductMatch(0, False, [], ["cpu"])

    if normalize_text(str(product_a["gpu"])) != normalize_text(str(product_b["gpu"])):
        return ProductMatch(0, False, [], ["gpu"])

    earned_weight = 0
    matched_features = []
    different_features = []

    for feature, weight in weights.items():

        value_a = product_a.get(feature)
        value_b = product_b.get(feature)

        if value_a is None or value_b is None:
            continue

        if feature == "storage":
            equal = value_a == value_b
        else:
            equal = (
                normalize_text(str(value_a))
                == normalize_text(str(value_b))
            )

        if equal:
            earned_weight += weight
            matched_features.append(feature)
        else:
            different_features.append(feature)

    # Fixed denominator: missing characteristics do not inflate similarity.
    similarity_score = round(earned_weight)

    return ProductMatch(
        similarity_score=similarity_score,
        matched=similarity_score >= 80,
        matched_features=matched_features,
        different_features=different_features,
    )

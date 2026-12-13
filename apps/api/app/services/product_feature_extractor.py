
import re
from typing import Any

from app.services.product_classifier import (
    normalize_text,
    product_classifier,
)


class ProductFeatureExtractor:

    GPU_PATTERN = (
        r"\b(?:geforce\s*)?(?:rtx|gtx)\s*\d{3,4}"
        r"(?:\s*(?:ti\s*super|ti|super))?\b"
        r"|\b(?:radeon\s*)?rx\s*\d{3,4}(?:\s*(?:xt|xtx))?\b"
    )

    GPU_EDITIONS = [
        "gaming x trio",
        "gaming trio",
        "rog strix",
        "tuf gaming",
        "gaming oc",
        "windforce",
        "gaming x",
        "founders edition",
        "nitro+",
        "pulse",
        "ventus",
        "eagle",
        "dual",
        "armor",
        "aorus",
        " suprim",
        "mech",
        "hellhound",
        "red devil",
        "phantom gaming",
        "challenger",
    ]

    BRANDS = [
        "western digital",
        "cooler master",
        "seasonic",
        "powercolor",
        "kingston",
        "corsair",
        "gigabyte",
        "samsung",
        "sapphire",
        "crucial",
        "noctua",
        "seagate",
        "asrock",
        "be quiet",
        "zotac",
        "palit",
        "evga",
        "asus",
        "msi",
        "intel",
        "amd",
        "nvidia",
        "wd",
    ]

    def _find_brand(self, text: str) -> str | None:
        for brand in self.BRANDS:
            if re.search(rf"\b{re.escape(brand)}\b", text):
                return brand.upper()

        return None

    def _extract_cpu(self, text: str) -> str | None:
        patterns = [
            r"\bryzen\s*[3579]\s*\d{4,5}[a-z]*\b",
            r"\bcore\s+i[3579]\s*[- ]?\s*\d{4,5}[a-z]*\b",
            r"\bi[3579]\s*[- ]?\s*\d{4,5}[a-z]*\b",
            r"\bcore\s+ultra\s+[579]\s+\d{3}[a-z]*\b",
            r"\bxeon\s+[a-z0-9-]+\b",
        ]

        for pattern in patterns:
            match = re.search(pattern, text)

            if match:
                value = re.sub(r"\s+", " ", match.group(0)).strip()
                return value.upper() if value.startswith("i") else value.title()

        return None

    def _extract_gpu(self, text: str) -> str | None:
        match = re.search(self.GPU_PATTERN, text)

        if not match:
            return None

        model = re.sub(r"\s+", " ", match.group(0)).strip().upper()

        # Remove marketing prefixes; retain the actual GPU model.
        model = re.sub(r"^(?:GEFORCE|RADEON)\s+", "", model)

        return model


    def _extract_gpu_edition(self, text: str) -> str | None:
        for edition in self.GPU_EDITIONS:
            normalized_edition = edition.strip()

            pattern = (
                rf"(?<!\w){re.escape(normalized_edition)}(?!\w)"
            )

            if re.search(pattern, text):
                return normalized_edition.upper()

        return None

    def _extract_model(
        self,
        text: str,
        category: str | None,
        brand: str | None,
        cpu: str | None,
        gpu: str | None,
    ) -> str | None:

        if category == "gpu":
            return gpu

        if category == "cpu":
            return cpu

        if category == "desktop_computers":
            return None

        if category == "ram":
            patterns = [
                r"\b(?:kingston\s+)?fury(?:\s+beast|\s+renegade)?\b",
                r"\b(?:corsair\s+)?vengeance(?:\s+lp[x])?\b",
                r"\b(?:g\.?skill\s+)?trident\s*z\b",
                r"\b(?:g\.?skill\s+)?ripjaws\b",
            ]

            for pattern in patterns:
                match = re.search(pattern, text)

                if match:
                    return match.group(0).title()

        if category == "storage":
            patterns = [
                r"\b980\s*pro\b",
                r"\b990\s*pro\b",
                r"\b970\s*evo\s*plus\b",
                r"\b870\s*evo\b",
                r"\b990\s*evo\b",
                r"\bblue\s+sn\d{3,4}\b",
                r"\bblack\s+sn\d{3,4}\b",
                r"\bmx\d{3,4}\b",
                r"\bp\d{3,4}\b",
            ]

            for pattern in patterns:
                match = re.search(pattern, text)

                if match:
                    return match.group(0).upper()

        if category == "psu":
            patterns = [
                r"\bfocus\s+(?:gx|px|gm)\s*\d*\b",
                r"\bprime\s+(?:gx|px|tx)\s*\d*\b",
                r"\brm\d{3,4}x?\b",
                r"\brmx\s*\d{3,4}\b",
                r"\bsuper\s+nova\s+[a-z0-9-]+\b",
            ]

            for pattern in patterns:
                match = re.search(pattern, text)

                if match:
                    return match.group(0).upper()

        return None

    def extract(
        self,
        title: str,
        description: str | None = None,
        category: str | None = None,
    ) -> dict[str, Any]:

        if category is None:
            category = product_classifier.classify(title, description)

        text = normalize_text(f"{title} {description or ''}")

        features: dict[str, Any] = {
            "category": category,
            "brand": None,
            "model": None,
            "condition": None,
            "cpu": None,
            "gpu": None,
            "gpu_edition": None,
            "memory_gb": None,
            "ram_type": None,
            "ram_frequency_mhz": None,
            "storage_capacity_gb": None,
            "storage_type": None,
            "storage_interface": None,
            "socket": None,
            "chipset": None,
            "power_w": None,
            "vram_gb": None,
        }


        # Condition - English and Bulgarian.
        new_patterns = [
            r"\bnew\b",
            r"\bbrand new\b",
            r"\bнова?\b",
            r"\bново\b",
            r"\bчисто нов[ао]?\b",
            r"\bнеразпечатан[ао]?\b",
        ]

        used_patterns = [
            r"\bused\b",
            r"\bsecond hand\b",
            r"\bизползван[ао]?\b",
            r"\bупотребяван[ао]?\b",
            r"\bвтора употреба\b",
            r"\bзапазен[ао]?\b",
        ]

        if any(re.search(pattern, text) for pattern in new_patterns):
            features["condition"] = "new"

        elif any(re.search(pattern, text) for pattern in used_patterns):
            features["condition"] = "used"


        # CPU and GPU.
        features["cpu"] = self._extract_cpu(text)
        features["gpu"] = self._extract_gpu(text)
        features["gpu_edition"] = self._extract_gpu_edition(text)

        # Brand.
        features["brand"] = self._find_brand(text)

        # GPU VRAM.
        if features["gpu"]:
            gpu_match = re.search(
                r"\b(?:rtx|gtx|rx)\s*\d{3,4}"
                r"(?:\s*(?:ti|super|xt|xtx))?"
                r"(?:\s+[a-z][a-z+.-]*){0,5}"
                r"\s+(\d{1,2})\s*gb\b",
                text,
            )

            if gpu_match:
                features["vram_gb"] = int(gpu_match.group(1))

        # RAM generation.
        ram_type_match = re.search(r"\bddr\s*([345])\b", text)

        if ram_type_match:
            features["ram_type"] = f"DDR{ram_type_match.group(1)}"

        # RAM capacity.
        ram_patterns = [
            r"\b(\d{1,3})\s*gb\s*ddr\s*[345]\b",
            r"\bddr\s*[345]\s*(\d{1,3})\s*gb\b",
            r"\b(\d{1,3})\s*gb\s*ram\b",
        ]

        for pattern in ram_patterns:
            ram_match = re.search(pattern, text)

            if ram_match:
                features["memory_gb"] = int(ram_match.group(1))
                break

        # RAM frequency.
        frequency_match = re.search(r"\b(\d{4,5})\s*mhz\b", text)

        if frequency_match:
            features["ram_frequency_mhz"] = int(frequency_match.group(1))

        # Storage capacity.
        storage_patterns = [
            r"\b(\d+(?:\.\d+)?)\s*(tb|gb)\s*(?:nvme\s*)?(ssd|hdd)\b",
            r"\b(ssd|hdd)\s*(\d+(?:\.\d+)?)\s*(tb|gb)\b",
        ]

        for pattern in storage_patterns:
            storage_match = re.search(pattern, text)

            if storage_match:
                if storage_match.group(1) in ("ssd", "hdd"):
                    storage_type = storage_match.group(1)
                    amount = float(storage_match.group(2))
                    unit = storage_match.group(3)
                else:
                    amount = float(storage_match.group(1))
                    unit = storage_match.group(2)
                    storage_type = storage_match.group(3)

                if unit == "tb":
                    amount *= 1024

                features["storage_capacity_gb"] = int(amount)
                features["storage_type"] = storage_type.upper()
                break

        if re.search(r"\bnvme\b", text):
            features["storage_type"] = "SSD"
            features["storage_interface"] = "NVMe"

        elif re.search(r"\bsata\b", text) and features["storage_type"] == "SSD":
            features["storage_interface"] = "SATA"

        elif features["storage_type"] == "HDD":
            features["storage_interface"] = "SATA"

        # Motherboard socket.
        socket_match = re.search(r"\b(am[345]|lga\s*\d{3,5})\b", text)

        if socket_match:
            features["socket"] = re.sub(
                r"\s+",
                "",
                socket_match.group(0),
            ).upper()

        # Chipset.
        chipset_match = re.search(r"\b([abzhx]\d{3,4})\b", text)

        if chipset_match:
            features["chipset"] = chipset_match.group(1).upper()

        # PSU wattage.
        power_match = re.search(r"\b(\d{3,4})\s*w\b", text)

        if power_match and (
            category == "psu"
            or re.search(
                r"\b(psu|power supply|захранване)\b",
                text,
            )
        ):
            features["power_w"] = int(power_match.group(1))

        features["model"] = self._extract_model(
            text=text,
            category=category,
            brand=features["brand"],
            cpu=features["cpu"],
            gpu=features["gpu"],
        )

        return features


product_feature_extractor = ProductFeatureExtractor()

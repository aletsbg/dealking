
import re
import unicodedata


PRODUCT_CATEGORIES = {
    "desktop_computers",
    "gpu",
    "cpu",
    "ram",
    "storage",
    "motherboard",
    "psu",
    "cooling",
    "other_components",
    "excluded",
}


def normalize_text(value: str) -> str:
    """
    Normalize Bulgarian and English text without removing Cyrillic.
    """
    value = unicodedata.normalize("NFKC", value or "")
    value = value.lower()
    value = re.sub(r"[^\w\s.+/-]", " ", value, flags=re.UNICODE)
    return " ".join(value.split())


class ProductClassifier:

    def classify(
        self,
        title: str,
        description: str | None = None,
    ) -> str:
        """
        Identify the product category from listing title and description.
        """

        text = normalize_text(f"{title} {description or ''}")

        if not text.strip():
            return "other_components"

        # Laptops are excluded from the current DealKing scope.
        laptop_patterns = [
            r"\blaptop\b",
            r"\bnotebook\b",
            r"\bmacbook\b",
            r"\bchromebook\b",
            r"лаптоп",
            r"преносим компютър",
            r"преносим компютър",
        ]

        if any(re.search(pattern, text) for pattern in laptop_patterns):
            return "excluded"

        # Complete desktop computers take priority over their components.
        desktop_patterns = [
            r"\bdesktop\b",
            r"\bpc\b",
            r"\bкомпютър\b",
            r"\bкомпютърна конфигурация\b",
            r"\bgaming computer\b",
            r"\bgaming pc\b",
            r"\bгеймърски компютър\b",
            r"\bнастолен компютър\b",
            r"\bготова конфигурация\b",
        ]

        if any(re.search(pattern, text) for pattern in desktop_patterns):
            return "desktop_computers"

        # Graphics cards
        gpu_patterns = [
            r"\brtx\s*\d{3,4}\b",
            r"\bgtx\s*\d{3,4}\b",
            r"\bradeon\s*(?:rx\s*)?\d{3,4}\b",
            r"\brx\s*\d{3,4}\b",
            r"\bвидеокарт",
            r"\bграфична карта\b",
            r"\bgraphics card\b",
            r"\bgpu\b",
        ]

        if any(re.search(pattern, text) for pattern in gpu_patterns):
            return "gpu"

        # Processors
        cpu_patterns = [
            r"\bryzen\s*[3579]\b",
            r"\bintel\s+core\b",
            r"\bcore\s+i[3579]\b",
            r"\bxeon\b",
            r"\bпроцесор\b",
            r"\bcpu\b",
        ]

        if any(re.search(pattern, text) for pattern in cpu_patterns):
            return "cpu"

        # RAM memory
        ram_patterns = [
            r"\bddr[345]\b",
            r"\bram\b",
            r"\bram памет\b",
            r"\bоперативна памет\b",
            r"\bkingston fury\b",
            r"\bcorsair vengeance\b",
            r"\bg skill\b",
        ]

        if any(re.search(pattern, text) for pattern in ram_patterns):
            return "ram"

        # Storage devices
        storage_patterns = [
            r"\bssd\b",
            r"\bnvme\b",
            r"\bhdd\b",
            r"\bтвърд диск\b",
            r"\bhard drive\b",
            r"\bsolid state drive\b",
        ]

        if any(re.search(pattern, text) for pattern in storage_patterns):
            return "storage"

        # Motherboards
        motherboard_patterns = [
            r"\bдънна платка\b",
            r"\bдънна\b",
            r"\bmotherboard\b",
            r"\bmainboard\b",
            r"\bb\d{3,4}\b",
            r"\bx\d{3,4}\b",
            r"\bz\d{3,4}\b",
        ]

        if any(re.search(pattern, text) for pattern in motherboard_patterns):
            return "motherboard"

        # Power supplies
        psu_patterns = [
            r"\bзахранване\b",
            r"\bpower supply\b",
            r"\bpsu\b",
            r"\b\d{3,4}\s*w\b",
        ]

        if any(re.search(pattern, text) for pattern in psu_patterns):
            return "psu"

        # Cooling
        cooling_patterns = [
            r"\bохладител\b",
            r"\bcpu cooler\b",
            r"\bcooling\b",
            r"\bwater cooling\b",
            r"\bliquid cooling\b",
            r"\baio\b",
            r"\bрадиатор\b",
            r"\bвентилатор\b",
        ]

        if any(re.search(pattern, text) for pattern in cooling_patterns):
            return "cooling"

        return "other_components"


product_classifier = ProductClassifier()

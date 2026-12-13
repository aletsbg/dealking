
import pytest
from app.services.product_feature_extractor import product_feature_extractor
from app.services.product_matcher import compare_products


def test_identical_gpu_models_match():
    first = {
        "category": "gpu",
        "gpu": "RTX 3070",
        "vram_gb": 8,
        "brand": "MSI",
    }
    second = {
        "category": "gpu",
        "gpu": "RTX 3070",
        "vram_gb": 8,
        "brand": "ASUS",
    }

    result = compare_products(first, second)

    assert result.matched is True


def test_different_gpu_variants_do_not_match():
    first = {
        "category": "gpu",
        "gpu": "RTX 3070",
        "vram_gb": 8,
    }
    second = {
        "category": "gpu",
        "gpu": "RTX 3070 TI",
        "vram_gb": 8,
    }

    result = compare_products(first, second)

    assert result.matched is False


def test_different_vram_does_not_get_full_match():
    first = {
        "category": "gpu",
        "gpu": "RTX 3060",
        "vram_gb": 12,
    }
    second = {
        "category": "gpu",
        "gpu": "RTX 3060",
        "vram_gb": 8,
    }

    result = compare_products(first, second)

    assert result.matched is False


def test_identical_cpu_models_match():
    first = {
        "category": "cpu",
        "cpu": "Ryzen 5 5600X",
    }
    second = {
        "category": "cpu",
        "cpu": "Ryzen 5 5600X",
    }

    result = compare_products(first, second)

    assert result.matched is True


def test_different_cpu_models_do_not_match():
    first = {
        "category": "cpu",
        "cpu": "Ryzen 5 5600X",
    }
    second = {
        "category": "cpu",
        "cpu": "Ryzen 7 5800X",
    }

    result = compare_products(first, second)

    assert result.matched is False


def test_ram_different_generations_do_not_match():
    first = {
        "category": "ram",
        "memory_gb": 16,
        "ram_type": "DDR4",
        "ram_frequency_mhz": 3200,
    }
    second = {
        "category": "ram",
        "memory_gb": 16,
        "ram_type": "DDR5",
        "ram_frequency_mhz": 5600,
    }

    result = compare_products(first, second)

    assert result.matched is False


def test_ram_same_specifications_match():
    first = {
        "category": "ram",
        "memory_gb": 16,
        "ram_type": "DDR4",
        "ram_frequency_mhz": 3200,
    }
    second = {
        "category": "ram",
        "memory_gb": 16,
        "ram_type": "DDR4",
        "ram_frequency_mhz": 3200,
    }

    result = compare_products(first, second)

    assert result.matched is True


def test_storage_different_capacities_do_not_match():
    first = {
        "category": "storage",
        "storage_capacity_gb": 1024,
        "storage_type": "SSD",
        "storage_interface": "NVMe",
    }
    second = {
        "category": "storage",
        "storage_capacity_gb": 2048,
        "storage_type": "SSD",
        "storage_interface": "NVMe",
    }

    result = compare_products(first, second)

    assert result.matched is False


def test_desktop_computers_require_same_cpu_and_gpu():
    first = {
        "category": "desktop_computers",
        "cpu": "Ryzen 5 5600X",
        "gpu": "RTX 3060",
        "ram": "16GB",
        "storage": {"capacity_gb": 1024, "type": "ssd"},
        "condition": "used",
    }
    second = {
        "category": "desktop_computers",
        "cpu": "Ryzen 5 5600X",
        "gpu": "RTX 3060",
        "ram": "16GB",
        "storage": {"capacity_gb": 1024, "type": "ssd"},
        "condition": "used",
    }

    result = compare_products(first, second)

    assert result.matched is True
    assert result.similarity_score == 100


def test_desktop_pcs_with_different_gpu_brands_are_comparable():
    msi = product_feature_extractor.extract(
        "Gaming PC Ryzen 5 5600X MSI RTX 3070 Gaming X Trio 8GB 16GB DDR4 1TB SSD"
    )
    asus = product_feature_extractor.extract(
        "Gaming PC Ryzen 5 5600X ASUS RTX 3070 Dual 8GB 16GB DDR4 1TB SSD"
    )

    result = compare_products(msi, asus, category="desktop_computers")

    assert result.matched is True
    assert result.similarity_score < 100
    assert "gpu" in result.matched_features


def test_same_gpu_different_board_editions_match():
    msi = product_feature_extractor.extract(
        "MSI RTX 3070 Gaming X Trio 8GB"
    )
    asus = product_feature_extractor.extract(
        "ASUS RTX 3070 Dual 8GB"
    )

    result = compare_products(msi, asus, category="gpu")

    assert result.matched is True
    assert result.similarity_score == 90
    assert "gpu" in result.matched_features
    assert "vram_gb" in result.matched_features
    assert "brand" in result.different_features
    assert "gpu_edition" in result.different_features


def test_same_gpu_different_manufacturers_match():
    msi = product_feature_extractor.extract(
        "MSI RTX 3070 Gaming X Trio 8GB"
    )
    gigabyte = product_feature_extractor.extract(
        "Gigabyte RTX 3070 Eagle 8GB"
    )

    result = compare_products(msi, gigabyte, category="gpu")

    assert result.matched is True


def test_different_gpu_vram_does_not_match():
    card_8gb = product_feature_extractor.extract(
        "MSI RTX 3070 Gaming X Trio 8GB"
    )
    card_16gb = product_feature_extractor.extract(
        "MSI RTX 3070 Gaming X Trio 16GB"
    )

    result = compare_products(card_8gb, card_16gb, category="gpu")

    assert result.matched is False

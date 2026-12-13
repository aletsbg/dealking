
import pytest

from app.services.product_feature_extractor import (
    product_feature_extractor,
)


def test_gpu_features():
    result = product_feature_extractor.extract(
        "MSI RTX 3070 Gaming X Trio 8GB"
    )

    assert result["category"] == "gpu"
    assert result["brand"] == "MSI"
    assert result["gpu"] == "RTX 3070"
    assert result["gpu_edition"] == "GAMING X TRIO"
    assert result["vram_gb"] == 8


def test_gpu_ti_variant():
    result = product_feature_extractor.extract(
        "MSI RTX 3070 Ti Ventus 8GB"
    )

    assert result["category"] == "gpu"
    assert result["gpu"] == "RTX 3070 TI"
    assert result["gpu_edition"] == "VENTUS"
    assert result["vram_gb"] == 8


def test_cpu_features():
    result = product_feature_extractor.extract(
        "AMD Ryzen 5 5600X Processor"
    )

    assert result["category"] == "cpu"
    assert result["brand"] == "AMD"
    assert result["cpu"] == "Ryzen 5 5600X"


def test_ram_features():
    result = product_feature_extractor.extract(
        "Kingston Fury Beast 16GB DDR4 3200MHz"
    )

    assert result["category"] == "ram"
    assert result["brand"] == "KINGSTON"
    assert result["memory_gb"] == 16
    assert result["ram_type"] == "DDR4"
    assert result["ram_frequency_mhz"] == 3200


def test_storage_features():
    result = product_feature_extractor.extract(
        "Samsung 980 PRO 1TB NVMe SSD"
    )

    assert result["category"] == "storage"
    assert result["brand"] == "SAMSUNG"
    assert result["storage_capacity_gb"] == 1024
    assert result["storage_type"] == "SSD"
    assert result["storage_interface"] == "NVMe"


def test_psu_features():
    result = product_feature_extractor.extract(
        "Seasonic Focus GX 750W Gold"
    )

    assert result["category"] == "psu"
    assert result["brand"] == "SEASONIC"
    assert result["power_w"] == 750


def test_gpu_models_are_distinguished():
    first = product_feature_extractor.extract(
        "MSI RTX 3070 Gaming X Trio 8GB"
    )
    second = product_feature_extractor.extract(
        "MSI RTX 3070 Ti Ventus 8GB"
    )

    assert first["gpu"] != second["gpu"]


def test_storage_capacity():
    result = product_feature_extractor.extract(
        "WD Black SN850X 2TB SSD"
    )

    assert result["storage_capacity_gb"] == 2048


def test_desktop_pc_extracts_correct_vram():
    result = product_feature_extractor.extract(
        "Gaming PC Ryzen 5 5600X RTX 3060 12GB 16GB DDR4 RAM 1TB NVMe SSD"
    )

    assert result["category"] == "desktop_computers"
    assert result["vram_gb"] == 12
    assert result["memory_gb"] == 16


def test_desktop_pc_extracts_correct_storage_capacity():
    result = product_feature_extractor.extract(
        "Gaming PC Ryzen 5 5600X RTX 3060 12GB 16GB DDR4 RAM 1TB NVMe SSD"
    )

    assert result["storage_capacity_gb"] == 1024
    assert result["storage_type"] == "SSD"
    assert result["storage_interface"] == "NVMe"


# New GPU extraction tests

def test_same_gpu_different_board_manufacturers():
    msi = product_feature_extractor.extract(
        "MSI RTX 3070 Gaming X Trio 8GB"
    )
    asus = product_feature_extractor.extract(
        "ASUS RTX 3070 Dual 8GB"
    )

    assert msi["gpu"] == asus["gpu"]
    assert msi["brand"] == "MSI"
    assert asus["brand"] == "ASUS"
    assert msi["gpu_edition"] != asus["gpu_edition"]


def test_gpu_super_variant():
    result = product_feature_extractor.extract(
        "Gigabyte RTX 4070 SUPER Windforce 12GB"
    )

    assert result["gpu"] == "RTX 4070 SUPER"
    assert result["gpu_edition"] == "WINDFORCE"
    assert result["vram_gb"] == 12


def test_gpu_vram_extraction():
    result = product_feature_extractor.extract(
        "ASUS RTX 3060 12GB Dual"
    )

    assert result["gpu"] == "RTX 3060"
    assert result["vram_gb"] == 12


def test_bulgarian_used_condition():
    result = product_feature_extractor.extract(
        "MSI RTX 3070 8GB втора употреба"
    )

    assert result["condition"] == "used"


def test_bulgarian_new_condition():
    result = product_feature_extractor.extract(
        "MSI RTX 3070 8GB нова"
    )

    assert result["condition"] == "new"


def test_gpu_without_board_edition():
    result = product_feature_extractor.extract(
        "NVIDIA GeForce RTX 4070 Ti SUPER 16GB"
    )

    assert result["gpu"] == "RTX 4070 TI SUPER"
    assert result["gpu_edition"] is None
    assert result["vram_gb"] == 16



@pytest.mark.parametrize(
    ("title", "expected_condition"),
    [
        ("Нова видеокарта RTX 4070", "new"),
        ("Чисто нова видеокарта RTX 4070", "new"),
        ("Неразпечатана видеокарта RTX 4070", "new"),
        ("Използвана видеокарта RTX 4070", "used"),
        ("Използван процесор Ryzen 5 5600", "used"),
        ("Втора употреба RTX 4070", "used"),
        ("Употребявана видеокарта RTX 4070", "used"),
        ("Запазена видеокарта RTX 4070", "used"),
    ],
)
def test_bulgarian_product_conditions(title, expected_condition):
    result = product_feature_extractor.extract(title)

    assert result["condition"] == expected_condition

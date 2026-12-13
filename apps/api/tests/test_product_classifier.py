
import pytest

from app.services.product_classifier import product_classifier


@pytest.mark.parametrize(
    "title, expected_category",
    [
        ("MSI RTX 3070 Gaming X Trio 8GB", "gpu"),
        ("AMD Ryzen 5 5600X Processor", "cpu"),
        ("Kingston Fury Beast 16GB DDR4", "ram"),
        ("Samsung 980 PRO 1TB NVMe SSD", "storage"),
        (
            "Компютър Ryzen 5 5600X / RTX 3060 / 16GB RAM",
            "desktop_computers",
        ),
        ("Dell Latitude 5420 лаптоп", "excluded"),
        ("NVIDIA GeForce RTX 4070 Ti SUPER", "gpu"),
        ("Intel Core i7-12700K", "cpu"),
        ("Corsair Vengeance 32GB DDR5", "ram"),
        ("WD Black SN850X 2TB SSD", "storage"),
    ],
)
def test_product_classification(title, expected_category):
    result = product_classifier.classify(title)

    assert result == expected_category


def test_empty_title():
    result = product_classifier.classify("")

    assert result == "other_components"


def test_laptop_is_excluded():
    result = product_classifier.classify(
        "Gaming laptop with RTX 4060"
    )

    assert result == "excluded"

"""Regression coverage for local CSV readers."""

import pytest

from fashion_pairing.data import CatalogRepository, DataValidationError, PairLabelRepository


def test_catalog_treats_omitted_optional_trailing_cell_as_missing(tmp_path):
    catalog_path = tmp_path / "catalog.csv"
    catalog_path.write_text(
        "item_id,category,display_name,color,pattern,formality,image_path\n"
        "T001,top,White tee,white,solid,casual\n"
        "B001,bottom,Black pants,black,solid,casual\n",
        encoding="utf-8",
    )

    items = CatalogRepository().load(catalog_path)

    assert [item.image_path for item in items] == [None, None]


def test_catalog_reports_missing_required_cell_as_validation_error(tmp_path):
    catalog_path = tmp_path / "catalog.csv"
    catalog_path.write_text(
        "item_id,category,display_name,color,pattern,formality,image_path\n"
        "T001,top\n",
        encoding="utf-8",
    )

    with pytest.raises(DataValidationError, match="display_name is required"):
        CatalogRepository().load(catalog_path)


def test_label_reports_omitted_judgment_as_validation_error(tmp_path):
    catalog = CatalogRepository().load(_write_catalog(tmp_path))
    labels_path = tmp_path / "labels.csv"
    labels_path.write_text(
        "top_id,bottom_id,judgment\n"
        "T001,B001\n",
        encoding="utf-8",
    )

    with pytest.raises(DataValidationError, match="judgment must be integer 0, 1, or 2"):
        PairLabelRepository().load(labels_path, catalog)


def _write_catalog(tmp_path):
    catalog_path = tmp_path / "complete-catalog.csv"
    catalog_path.write_text(
        "item_id,category,display_name,color,pattern,formality,image_path\n"
        "T001,top,White tee,white,solid,casual,\n"
        "B001,bottom,Black pants,black,solid,casual,\n",
        encoding="utf-8",
    )
    return catalog_path

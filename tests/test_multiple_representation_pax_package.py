import zipfile

import pytest

from pyPreservica.uploadAPI import multiple_representation_pax_package


@pytest.mark.parametrize(
    (
        "descent_level",
        "preservation_path",
        "supplementary_path",
        "access_path",
    ),
    [
        (
            "representation",
            "Preservation/master.txt",
            "Supplementary/notes.txt",
            "Access/access.txt",
        ),
        (
            "content",
            "Preservation/master/master.txt",
            "Supplementary/notes/notes.txt",
            "Access/access/access.txt",
        ),
        (
            "generation",
            "Preservation/master/v1/master.txt",
            "Supplementary/notes/v1/notes.txt",
            "Access/access/web/access.txt",
        ),
    ],
)
def test_multiple_representation_pax_package_layout(
    tmp_path, descent_level, preservation_path, supplementary_path, access_path
):
    source_dir = tmp_path / "source"
    source_dir.mkdir()
    preservation_file = source_dir / "master.txt"
    preservation_file.write_text("preservation data", encoding="utf-8")
    supplementary_file = source_dir / "notes.txt"
    supplementary_file.write_text("supplementary data", encoding="utf-8")
    access_file = source_dir / "access.txt"
    access_file.write_text("access data", encoding="utf-8")

    package = multiple_representation_pax_package(
        preservation_files_dict={
            "Preservation": [str(preservation_file)],
            "Supplementary": [str(supplementary_file)],
        },
        access_files_dict={"Access": [str(access_file)]},
        export_folder=str(tmp_path),
        pax_name="test-package",
        descent_level=descent_level,
        Preservation_Generation_Label="v1",
        Access_Generation_Label="web",
    )

    assert (tmp_path / "test-package.pax" / preservation_path).read_text(
        encoding="utf-8"
    ) == "preservation data"
    assert (tmp_path / "test-package.pax" / supplementary_path).read_text(
        encoding="utf-8"
    ) == "supplementary data"
    assert (tmp_path / "test-package.pax" / access_path).read_text(
        encoding="utf-8"
    ) == "access data"
    assert package == str(tmp_path / "test-package.pax")


def test_multiple_representation_pax_package_creates_zip(tmp_path):
    source_file = tmp_path / "item.txt"
    source_file.write_text("sample data", encoding="utf-8")

    package = multiple_representation_pax_package(
        preservation_files_dict={"Preservation": [str(source_file)]},
        export_folder=str(tmp_path),
        pax_name="zipped-package",
        zip_pax=True,
        Preservation_Generation_Label="v1",
    )

    assert package == str(tmp_path / "zipped-package.pax.zip")
    assert not (tmp_path / "zipped-package.pax").exists()
    with zipfile.ZipFile(package) as archive:
        assert archive.read("Preservation/item/v1/item.txt") == b"sample data"


def test_multiple_representation_pax_package_requires_files(tmp_path):
    with pytest.raises(RuntimeError, match="No files provided"):
        multiple_representation_pax_package(
            export_folder=str(tmp_path),
            pax_name="empty-package",
        )


def test_multiple_representation_pax_package_rejects_invalid_descent_level(
    tmp_path,
):
    with pytest.raises(ValueError, match="Invalid descent level"):
        multiple_representation_pax_package(
            preservation_files_dict={"Preservation": []},
            export_folder=str(tmp_path),
            pax_name="invalid-package",
            descent_level="file",
        )

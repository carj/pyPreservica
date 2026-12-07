import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import pytest

from pyPreservica.uploadAPI import (
    complex_pax_package,
    complex_pax_package_with_xip,
    multiple_representation_pax_package,
    simple_pax_package,
)

XIP_NAMESPACE = {"xip": "http://preservica.com/XIP/v6.0"}


@pytest.fixture
def pax_inputs(tmp_path):
    preservation_dir = tmp_path / "preservation"
    access_dir = tmp_path / "access"
    export_dir = tmp_path / "output"
    preservation_dir.mkdir()
    access_dir.mkdir()
    export_dir.mkdir()

    preservation_files = []
    access_files = []
    for index in range(2):
        preservation_file = preservation_dir / f"preservation_file_{index}.txt"
        preservation_file.write_text(
            f"Preservation file {index}\nTest content\n", encoding="utf-8"
        )
        preservation_files.append(str(preservation_file))

        access_file = access_dir / f"access_file_{index}.txt"
        access_file.write_text(f"Access file {index}\nTest content\n", encoding="utf-8")
        access_files.append(str(access_file))

    return preservation_files, access_files, export_dir


def _read_pax_files(pax_folder):
    return {
        path.relative_to(pax_folder).as_posix(): path.read_text(encoding="utf-8")
        for path in Path(pax_folder).rglob("*")
        if path.is_file()
    }


def test_simple_pax_package_preservation_only(pax_inputs):
    preservation_files, _, export_dir = pax_inputs

    package = simple_pax_package(
        preservation_files_list=preservation_files,
        export_folder=str(export_dir),
        pax_name="simple-preservation",
    )

    assert _read_pax_files(package) == {
        f"Preservation/{Path(filename).name}": Path(filename).read_text(
            encoding="utf-8"
        )
        for filename in preservation_files
    }


def test_simple_pax_package_with_access_files(pax_inputs):
    preservation_files, access_files, export_dir = pax_inputs

    package = simple_pax_package(
        preservation_files_list=preservation_files,
        access_files_list=access_files,
        export_folder=str(export_dir),
        pax_name="simple-both",
    )

    expected = {
        f"{representation}/{Path(filename).name}": Path(filename).read_text(
            encoding="utf-8"
        )
        for representation, filenames in (
            ("Preservation", preservation_files),
            ("Access", access_files),
        )
        for filename in filenames
    }
    assert _read_pax_files(package) == expected


def test_simple_pax_package_creates_zip_with_package_contents(pax_inputs):
    preservation_files, access_files, export_dir = pax_inputs

    package = simple_pax_package(
        preservation_files_list=preservation_files,
        access_files_list=access_files,
        export_folder=str(export_dir),
        pax_name="simple-zip",
        zip_pax=True,
    )

    expected = {
        f"{representation}/{Path(filename).name}": Path(filename).read_bytes()
        for representation, filenames in (
            ("Preservation", preservation_files),
            ("Access", access_files),
        )
        for filename in filenames
    }
    assert package == str(export_dir / "simple-zip.pax.zip")
    with zipfile.ZipFile(package) as archive:
        assert {name: archive.read(name) for name in archive.namelist() if not name.endswith("/")} == expected


def test_simple_pax_package_custom_representation_names(pax_inputs):
    preservation_files, access_files, export_dir = pax_inputs

    package = simple_pax_package(
        preservation_files_list=preservation_files,
        access_files_list=access_files,
        export_folder=str(export_dir),
        pax_name="simple-custom",
        Preservation_Representation_Name="Master",
        Access_Representation_Name="Derivative",
    )

    files = _read_pax_files(package)
    assert all(f"Master/{Path(filename).name}" in files for filename in preservation_files)
    assert all(
        f"Derivative/{Path(filename).name}" in files for filename in access_files
    )


def test_complex_pax_package_preservation_only(pax_inputs):
    preservation_files, _, export_dir = pax_inputs

    package = complex_pax_package(
        preservation_files_list=preservation_files,
        export_folder=str(export_dir),
        pax_name="complex-preservation",
        descent_level="representation",
    )

    assert _read_pax_files(package) == {
        f"Preservation/{Path(filename).name}": Path(filename).read_text(
            encoding="utf-8"
        )
        for filename in preservation_files
    }


def test_complex_pax_package_custom_content_titles(pax_inputs):
    preservation_files, access_files, export_dir = pax_inputs

    package = complex_pax_package(
        preservation_files_list=preservation_files,
        access_files_list=access_files,
        export_folder=str(export_dir),
        pax_name="complex-content",
        descent_level="content",
        Preservation_Content_Title="PreservationContent",
        Access_Content_Title="AccessContent",
    )

    expected = {
        f"{representation}/{content_title}/{Path(filename).name}": Path(
            filename
        ).read_text(encoding="utf-8")
        for representation, content_title, filenames in (
            ("Preservation", "PreservationContent", preservation_files),
            ("Access", "AccessContent", access_files),
        )
        for filename in filenames
    }
    assert _read_pax_files(package) == expected


def test_complex_pax_package_creates_zip_with_package_contents(pax_inputs):
    preservation_files, access_files, export_dir = pax_inputs

    package = complex_pax_package(
        preservation_files_list=preservation_files,
        access_files_list=access_files,
        export_folder=str(export_dir),
        pax_name="complex-zip",
        zip_pax=True,
        descent_level="representation",
    )

    expected = {
        f"{representation}/{Path(filename).name}": Path(filename).read_bytes()
        for representation, filenames in (
            ("Preservation", preservation_files),
            ("Access", access_files),
        )
        for filename in filenames
    }
    assert package == str(export_dir / "complex-zip.pax.zip")
    with zipfile.ZipFile(package) as archive:
        assert {
            name: archive.read(name)
            for name in archive.namelist()
            if not name.endswith("/")
        } == expected


@pytest.mark.parametrize(
    ("descent_level", "preservation_path", "access_path"),
    [
        (
            "representation",
            "Preservation/preservation_file_0.txt",
            "Access/access_file_0.txt",
        ),
        (
            "content",
            "Preservation/PreservationContent/preservation_file_0.txt",
            "Access/AccessContent/access_file_0.txt",
        ),
        (
            "generation",
            (
                "Preservation/PreservationContent/PreservationGeneration/"
                "preservation_file_0.txt"
            ),
            "Access/AccessContent/AccessGeneration/access_file_0.txt",
        ),
    ],
)
def test_complex_pax_package_with_xip_creates_layout_and_metadata(
    descent_level, preservation_path, access_path, pax_inputs
):
    preservation_files, access_files, export_dir = pax_inputs

    package = complex_pax_package_with_xip(
        preservation_files_list=preservation_files[:1],
        access_files_list=access_files[:1],
        export_folder=str(export_dir),
        parent_folder="parent-reference",
        pax_name=f"xip-{descent_level}",
        descent_level=descent_level,
        Preservation_Content_Title="PreservationContent",
        Access_Content_Title="AccessContent",
        Preservation_Generation_Label="PreservationGeneration",
        Access_Generation_Label="AccessGeneration",
    )

    files = _read_pax_files(package)
    assert set(files) == {"metadata.xml", preservation_path, access_path}
    assert files[preservation_path] == Path(preservation_files[0]).read_text(
        encoding="utf-8"
    )
    assert files[access_path] == Path(access_files[0]).read_text(encoding="utf-8")

    metadata = ET.parse(Path(package) / "metadata.xml").getroot()
    parent = metadata.find(
        ".//xip:InformationObject/xip:Parent", XIP_NAMESPACE
    )
    assert parent is not None
    assert parent.text == "parent-reference"


def test_complex_pax_package_with_xip_supports_access_only(pax_inputs, caplog):
    _, access_files, export_dir = pax_inputs

    package = complex_pax_package_with_xip(
        access_files_list=access_files[:1],
        export_folder=str(export_dir),
        parent_folder="parent-reference",
        pax_name="xip-access-only",
        descent_level="representation",
    )

    assert set(_read_pax_files(package)) == {
        "metadata.xml",
        f"Access/{Path(access_files[0]).name}",
    }
    assert "No preservation files provided" in caplog.text


def test_complex_pax_package_with_xip_supports_per_file_content_titles_and_metadata(
    pax_inputs,
):
    preservation_files, _, export_dir = pax_inputs
    metadata_xml = "<document><title>Asset metadata</title></document>"

    package = complex_pax_package_with_xip(
        preservation_files_list=preservation_files,
        export_folder=str(export_dir),
        parent_folder="parent-reference",
        pax_name="xip-custom-metadata",
        descent_level="content",
        Preservation_Content_Title={
            preservation_files[0]: "FirstContent",
            preservation_files[1]: "SecondContent",
        },
        Identifiers={"External ID": "asset-123"},
        Asset_Metadata={"urn:example:metadata": metadata_xml},
    )

    files = _read_pax_files(package)
    assert set(files) == {
        "metadata.xml",
        f"Preservation/FirstContent/{Path(preservation_files[0]).name}",
        f"Preservation/SecondContent/{Path(preservation_files[1]).name}",
    }

    metadata = ET.parse(Path(package) / "metadata.xml").getroot()
    identifier = metadata.find(".//xip:Identifier", XIP_NAMESPACE)
    assert identifier is not None
    assert identifier.findtext("xip:Type", namespaces=XIP_NAMESPACE) == "External ID"
    assert identifier.findtext("xip:Value", namespaces=XIP_NAMESPACE) == "asset-123"

    descriptive_metadata = metadata.find(
        ".//xip:Metadata[@schemaUri='urn:example:metadata']/"
        "xip:Content/document/title",
        XIP_NAMESPACE,
    )
    assert descriptive_metadata is not None
    assert descriptive_metadata.text == "Asset metadata"


@pytest.mark.parametrize(
    ("compress", "expected_compression"),
    [(True, zipfile.ZIP_DEFLATED), (False, zipfile.ZIP_STORED)],
)
def test_complex_pax_package_with_xip_zip_compression(
    compress, expected_compression, pax_inputs
):
    preservation_files, _, export_dir = pax_inputs

    package = complex_pax_package_with_xip(
        preservation_files_list=preservation_files[:1],
        export_folder=str(export_dir),
        parent_folder="parent-reference",
        pax_name=f"xip-zip-{compress}",
        zip_pax=True,
        compress=compress,
        descent_level="representation",
    )

    assert package == str(export_dir / f"xip-zip-{compress}.pax.zip")
    with zipfile.ZipFile(package) as archive:
        files = {
            entry.filename: entry
            for entry in archive.infolist()
            if not entry.is_dir()
        }
        assert set(files) == {
            "metadata.xml",
            f"Preservation/{Path(preservation_files[0]).name}",
        }
        assert all(
            entry.compress_type == expected_compression for entry in files.values()
        )
        ET.fromstring(archive.read("metadata.xml"))


def test_complex_pax_package_with_xip_requires_parent_folder(pax_inputs):
    preservation_files, _, export_dir = pax_inputs

    with pytest.raises(RuntimeError, match="You must specify a parent folder"):
        complex_pax_package_with_xip(
            preservation_files_list=preservation_files,
            export_folder=str(export_dir),
            pax_name="xip-missing-parent",
        )


def test_complex_pax_package_with_xip_rejects_empty_file_lists(pax_inputs):
    _, _, export_dir = pax_inputs

    with pytest.raises(RuntimeError, match="No files provided"):
        complex_pax_package_with_xip(
            export_folder=str(export_dir),
            parent_folder="parent-reference",
            pax_name="xip-empty",
        )


def test_complex_pax_package_with_xip_rejects_invalid_descent_level(pax_inputs):
    preservation_files, _, export_dir = pax_inputs

    with pytest.raises(ValueError, match="Invalid descent level"):
        complex_pax_package_with_xip(
            preservation_files_list=preservation_files,
            export_folder=str(export_dir),
            parent_folder="parent-reference",
            pax_name="xip-invalid-level",
            descent_level="bitstream",
        )


def test_complex_pax_package_with_xip_rejects_missing_export_folder(pax_inputs):
    preservation_files, _, export_dir = pax_inputs

    with pytest.raises(RuntimeError, match="Export Folder Does Not Exist"):
        complex_pax_package_with_xip(
            preservation_files_list=preservation_files,
            export_folder=str(export_dir / "missing"),
            parent_folder="parent-reference",
            pax_name="xip-invalid-export",
        )


def test_complex_pax_package_with_xip_defaults_export_folder_and_name(
    pax_inputs, tmp_path, monkeypatch
):
    preservation_files, _, _ = pax_inputs
    monkeypatch.chdir(tmp_path)

    package = complex_pax_package_with_xip(
        preservation_files_list=preservation_files[:1],
        parent_folder="parent-reference",
    )

    expected_package = tmp_path / "preservation_file_0.pax"
    assert Path(package) == expected_package
    assert set(_read_pax_files(package)) == {
        "metadata.xml",
        "Preservation/preservation_file_0/preservation_file_0.txt",
    }


def test_simple_pax_package_access_only_logs_warning(pax_inputs, caplog):
    _, access_files, export_dir = pax_inputs

    package = simple_pax_package(
        access_files_list=access_files,
        export_folder=str(export_dir),
        pax_name="simple-access-only",
    )

    assert set(_read_pax_files(package)) == {
        f"Access/{Path(filename).name}" for filename in access_files
    }
    assert "No preservation files provided" in caplog.text


@pytest.mark.parametrize("package_builder", [simple_pax_package, complex_pax_package])
def test_pax_package_rejects_empty_file_lists(package_builder, pax_inputs):
    _, _, export_dir = pax_inputs

    with pytest.raises(RuntimeError, match="No files provided"):
        package_builder(export_folder=str(export_dir), pax_name="empty-package")


@pytest.mark.parametrize("package_builder", [simple_pax_package, complex_pax_package])
def test_pax_package_rejects_nonexistent_export_folder(package_builder, pax_inputs):
    preservation_files, _, _ = pax_inputs
    invalid_export_dir = Path(preservation_files[0]).parent / "missing" / "output"

    with pytest.raises(RuntimeError, match="Export Folder Does Not Exist"):
        package_builder(
            preservation_files_list=preservation_files,
            export_folder=str(invalid_export_dir),
            pax_name="invalid-export",
        )


@pytest.mark.parametrize(
    ("package_builder", "expected_content_path"),
    [
        (simple_pax_package, "Preservation/preservation_file_0.txt"),
        (complex_pax_package, "Preservation/preservation_file_0.txt"),
        (complex_pax_package_with_xip, "Preservation/preservation_file_0.txt"),
        (multiple_representation_pax_package, "Preservation/preservation_file_0/preservation_file_0.txt"),
    ],
)
def test_pax_name_relative_path_sets_export_folder_when_unspecified(
    package_builder, expected_content_path, pax_inputs, tmp_path, monkeypatch
):
    preservation_files, _, _ = pax_inputs
    relative_export_dir = tmp_path / "relative-export"
    relative_export_dir.mkdir()
    monkeypatch.chdir(tmp_path)
    pax_name = str(Path("relative-export") / "relative-name")

    if package_builder is multiple_representation_pax_package:
        package = package_builder(
            preservation_files_dict={"Preservation": preservation_files[:1]},
            pax_name=pax_name,
        )
    else:
        kwargs = {}
        if package_builder is complex_pax_package:
            kwargs["descent_level"] = "representation"
        if package_builder is complex_pax_package_with_xip:
            kwargs.update(
                parent_folder="parent-reference",
                descent_level="representation",
            )
        package = package_builder(
            preservation_files_list=preservation_files[:1],
            pax_name=pax_name,
            **kwargs,
        )

    expected_package = relative_export_dir / "relative-name.pax"
    assert Path(package) == expected_package
    assert (expected_package / Path(expected_content_path)).is_file()

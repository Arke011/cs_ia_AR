import pytest
from PIL import Image
from images import image_check, save_image, delete_image, convert_heic

"""the functions below cover the file handling in row 2 from the testing plan seen in Table 8."""

@pytest.mark.parametrize("name", [
    "photo.png",
    "photo.heic",
    "photo.PNG"
])
def test_image_check(tmp_path, name):
    image = tmp_path / name
    image.write_bytes(b"test")
    assert image_check(image) == image

def test_invalid_image_check(tmp_path):
    image = tmp_path / "notes.txt"
    image.write_bytes(b"test")

    with pytest.raises(ValueError, match = "Unsupported image type"):
        image_check(image)

def test_missing_image_check(tmp_path):
    image = tmp_path / "missing.png"

    with pytest.raises(ValueError, match = "The selected path is not a file"):
        image_check(image)

def test_image_copy(tmp_path):
    image = tmp_path / "photo.png"
    image_dir = tmp_path / "images"
    image.write_bytes(b"test")
    name = save_image(image, image_dir)
    copied_image = image_dir / name

    assert copied_image.read_bytes() == b"test"

    # check if the original file still has its contents
    assert image.read_bytes() == b"test"

def test_delete_image(tmp_path):
    image = tmp_path / "photo.png"
    image_dir = tmp_path / "images"
    image.write_bytes(b"test")

    name = save_image(image, image_dir)
    copied_image = image_dir / name
    assert copied_image.exists()

    delete_image(name, image_dir)

    assert not copied_image.exists()

def test_delete_image_nothing_to_delete(tmp_path):
    image_dir = tmp_path / "images"

    assert delete_image(None, image_dir) == None
    assert delete_image("missing.png", image_dir) == None

def test_convert_heic(tmp_path):
    photo = tmp_path / "photo.heic"
    Image.new("RGB", (40, 30), "red").save(photo, format="HEIF")

    converted = convert_heic(photo, tmp_path)

    with Image.open(converted) as opened:
        assert opened.format == "JPEG"
        assert opened.size == (40, 30)

def test_unique_image_naming(tmp_path):
    image = tmp_path / "photo.png"
    image_dir = tmp_path / "images"
    image.write_bytes(b"test")

    name1 = save_image(image, image_dir)
    name2 = save_image(image, image_dir)
    
    assert name1 != name2

def test_wrong_file_type_saving(tmp_path):
    image = tmp_path / "notes.txt"
    image_dir = tmp_path / "images"
    image.write_bytes(b"test")

    with pytest.raises(ValueError, match = "Unsupported image type"):
        save_image(image, image_dir)
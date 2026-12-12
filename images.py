from pathlib import Path
import shutil
import uuid

supported_image_types = (".png", ".jpg", ".jpeg")


def image_check(file_path):
    path = Path(file_path) # turn input into a Path so we can inspect its filesystem state and suffix

    if not path.exists() or not path.is_file(): # reject missing path
        raise ValueError("Selected image file does not exist.")
    
    suffix = path.suffix.lower() # normalize suffix case so extensions match supported types (.JPG to match .jpg)
    if suffix not in supported_image_types: # reject unsupported extension
        raise ValueError("Unsupported image type (please use .png, .jpg, .jpeg)")

    return path # return the validated path


def save_image(file_path, images_dir):
    source = image_check(file_path) # validate source file and get a Path object

    dest_dir = Path(images_dir) # ensure images_dir is a Path
    dest_dir.mkdir(parents=True, exist_ok=True) # create folder and missing parents

    suffix = source.suffix.lower() # lowercase the extension of the valid source
    unique_name = f"{uuid.uuid4().hex}{suffix}" # create a 32 char hex name and add extension
    destination = dest_dir / unique_name

    shutil.copy2(source, destination) # copy file into app storage
    return unique_name # return the file name


def delete_image(image_name, images_dir):
    if image_name is None: # if a receipt does not have an image, do nothing
        return

    target = Path(images_dir) / image_name # create a full path from folder and stored file name
    target.unlink(missing_ok=True) # delete file if it exists and avoid crashing if it does not
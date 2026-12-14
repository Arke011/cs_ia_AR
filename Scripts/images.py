from pathlib import Path
import shutil
import uuid
from PIL import Image
import pillow_heif

IMAGE_TYPES = (
    ".heic", ".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp", 
    ".tif", ".tiff", ".ico", ".cur", ".tga", ".wbmp", 
    ".pbm", ".pgm", ".ppm", ".xbm", ".xpm", ".svg", 
    ".svgz",
)  # image types that are supported # image types that are supported

pillow_heif.register_heif_opener() # allow pillow to open HEIC images

def image_check(file_path): # check whether selected image exists and has supported extension
    path = Path(file_path) # convert path into Path object

    if not path.is_file():
        raise ValueError("The selected path is not a file.")
    
    suffix = path.suffix.lower() # extract file extension and make it lowercase

    if suffix not in IMAGE_TYPES: # reject unsupported extension
        extensions = ", ".join(IMAGE_TYPES) # combine strings into one string and separate with a comma + space
        raise ValueError(f"Unsupported image type (please use {extensions})")

    return path # return the validated path

def convert_heic(path, folder):
    destination_ = Path(folder) / f"{uuid.uuid4().hex}.jpg" # generate random file name and attach the .jpg suffix

    with Image.open(path) as image: # open the image
        image.convert("RGB").save(destination_, "JPEG", quality = 95) # convert the image to a JPEG

    return destination_ # return the path to the image

def save_image(file_path, images_dir): # copy image into the application's storage
    source = image_check(file_path) # validate the Path of an image file and store the Path

    destination_ = Path(images_dir) # convert destination directory into a Path object
    destination_.mkdir(parents = True, exist_ok = True) # create folder if needed

    suffix = source.suffix.lower() # extract and lowercase the extension of the source
    unique_name = f"{uuid.uuid4().hex}{suffix}" # generate random file name and keep image extension
    destination = destination_ / unique_name # combine destination folder and the created filename into one path

    shutil.copy2(source, destination) # copy file into app storage
    return unique_name # return the file name

def delete_image(image_name, images_dir): # delete a stored image
    if image_name == None: # if a receipt does not have an image, do nothing
        return

    target = Path(images_dir) / image_name # create path of the image that needs to be deleted
    target.unlink(missing_ok = True) # delete target file and ignore error if file does not exist
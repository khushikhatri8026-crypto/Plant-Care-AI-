
from flask import Flask, render_template, request
from PIL import Image
import numpy as np
import os
import uuid

app = Flask(__name__)

UPLOAD_FOLDER = "static/uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


def analyze_plant(image_path):
    """
    Basic visual screening demonstration.
    This is NOT a trained AI disease classifier.
    """

    image = Image.open(image_path).convert("RGB")
    image.thumbnail((500, 500))

    pixels = np.array(image).astype(float)

    red = pixels[:, :, 0]
    green = pixels[:, :, 1]
    blue = pixels[:, :, 2]

    # Estimate green and yellow/brown pixel proportions
    green_mask = (
        (green > red * 1.05)
        & (green > blue * 1.05)
        & (green > 45)
    )

    yellow_brown_mask = (
        (red > green * 0.85)
        & (green > blue * 1.15)
        & (red > 70)
        & (green > 45)
    )

    total = pixels.shape[0] * pixels.shape[1]

    green_percent = np.sum(green_mask) / total * 100
    yellow_percent = np.sum(yellow_brown_mask) / total * 100

    if green_percent > 20 and yellow_percent < 15:
        result = "Mostly Green Appearance"
        status = "No obvious discoloration detected"
        care = [
            "Continue regular watering.",
            "Provide sufficient sunlight.",
            "Check the underside of leaves regularly.",
            "Maintain good soil drainage."
        ]

    elif yellow_percent > 20:
        result = "Yellow or Brown Discoloration"
        status = "Possible leaf stress"
        care = [
            "Check whether the soil is too wet or too dry.",
            "Inspect leaves for pests and spots.",
            "Avoid excessive fertilizer.",
            "Remove severely damaged leaves using clean tools.",
            "Check whether the plant receives suitable sunlight."
        ]

    else:
        result = "Uncertain Plant Condition"
        status = "The image needs closer examination"
        care = [
            "Upload a clearer photograph of the leaf.",
            "Check the upper and lower leaf surfaces.",
            "Inspect soil moisture and drainage.",
            "Look for insects, spots and unusual patterns."
        ]

    return {
        "result": result,
        "status": status,
        "green": round(green_percent, 1),
        "yellow": round(yellow_percent, 1),
        "care": care
    }


@app.route("/", methods=["GET", "POST"])
def home():

    analysis = None
    image_url = None
    error = None

    if request.method == "POST":

        if "plant_image" not in request.files:
            error = "Please select an image."
            return render_template(
                "index.html",
                error=error
            )

        file = request.files["plant_image"]

        if file.filename == "":
            error = "Please select an image first."

        elif not allowed_file(file.filename):
            error = "Please upload JPG, JPEG, PNG or WEBP."

        else:
            try:
                image = Image.open(file.stream)
                image.verify()

                # Generate a safe unique filename
                extension = file.filename.rsplit(".", 1)[1].lower()
                filename = str(uuid.uuid4()) + "." + extension

                image_path = os.path.join(
                    app.config["UPLOAD_FOLDER"],
                    filename
                )

                file.stream.seek(0)
                image = Image.open(file.stream).convert("RGB")
                image.save(image_path, format="JPEG")

                image_url = "/" + image_path.replace("\\", "/")
                analysis = analyze_plant(image_path)

            except Exception:
                error = "Invalid image. Please upload a valid plant photo."

    return render_template(
        "index.html",
        analysis=analysis,
        image_url=image_url,
        error=error
    )


@app.errorhandler(413)
def too_large(error):
    return render_template(
        "index.html",
        error="Image is too large. Maximum size is 5 MB."
    ), 413


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
)

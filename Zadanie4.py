from PySide6.QtWidgets import (
    QDialog, 
    QLabel, 
    QCheckBox, 
    QSlider, 
    QPushButton,
    QVBoxLayout, 
    QHBoxLayout, 
)

from PySide6.QtCore import Qt

from PySide6.QtGui import (
    QImage,
    QPixmap,
)

from Zadanie3 import (
    read_image, 
    make_image, 
    R, G, B, A, 
    to_grayscale_average, 
    round_value, 
)

# ZADANIE 4 - Przekształcenia Punktowe


# zwraca nowy obraz dla operacji: 
# brightness, contrast, negative, gamma, threshold
def adjust_image(image, operation, parameter=0):
    
    if image.isNull():
        return QImage()

    # progowanie najpierw zamienia obraz na średnią szarość
    if operation == "threshold":
        image = to_grayscale_average(image)

    raw, width, height = read_image(image)
    data = bytearray(len(raw))

    for i in range(0, len(raw), 4):
        r, g, b = raw[i + R], raw[i + G], raw[i + B]

        if operation == "brightness":
            r, g, b = r + parameter, g + parameter, b + parameter

        elif operation == "contrast":
            # parameter od 0 do 3, gdzie 1 to brak zmiany
            r = (r - 127.5) * parameter + 127.5
            g = (g - 127.5) * parameter + 127.5
            b = (b - 127.5) * parameter + 127.5

        elif operation == "negative":
            r, g, b = 255 - r, 255 - g, 255 - b

        elif operation == "gamma":
            # parameter gamma > 0 
            # wartości wejściowe normalizowane do 0–1
            gamma = max(0.1, float(parameter))
            r = 255 * ((r / 255) ** (1 / gamma))
            g = 255 * ((g / 255) ** (1 / gamma))
            b = 255 * ((b / 255) ** (1 / gamma))

        elif operation == "threshold":
            threshold = int(parameter)
            gray = raw[i + R]
            value = 255 if gray >= threshold else 0
            r = g = b = value

        else:
            raise ValueError("Nieznana operacja: " + str(operation))

        data[i + R] = round_value(r)
        data[i + G] = round_value(g)
        data[i + B] = round_value(b)
        data[i + A] = 255

    return make_image(width, height, data)


# okno dialogowe z opcjami edycji obrazu
class ImageAdjustDialog(QDialog):

    def __init__(self, original_image, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Edycja obrazu")
        self.original_image = original_image.copy() # kopia obrazu
        self.result_image = None

        # podgląd obrazu
        self.preview = QLabel()
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setMinimumSize(400, 300)

        # suwak jasności
        self.brightness_slider = QSlider(Qt.Orientation.Horizontal)
        self.brightness_slider.setRange(-255, 255)
        self.brightness_slider.setValue(0)
        self.brightness_value = QLabel("0")

        # suwak kontrastu
        self.contrast_slider = QSlider(Qt.Orientation.Horizontal)
        self.contrast_slider.setRange(0, 300)
        self.contrast_slider.setValue(100)
        self.contrast_value = QLabel("1.00")

        # suwak gamma
        self.gamma_slider = QSlider(Qt.Orientation.Horizontal)
        self.gamma_slider.setRange(10, 500)
        self.gamma_slider.setValue(100)
        self.gamma_value = QLabel("1.00")

        # przycisk negatywu
        self.negative_button = QPushButton("Negatyw")
        self.negative_button.setCheckable(True)
        self.negative_button.toggled.connect(self.update_preview)

        # progowanie
        self.threshold_enabled = QCheckBox("Włącz progowanie")
        self.threshold_enabled.setChecked(False)

        self.threshold_slider = QSlider(Qt.Orientation.Horizontal)
        self.threshold_slider.setRange(0, 255)
        self.threshold_slider.setValue(128)
        self.threshold_value = QLabel("128")

        # layout formularza
        form = QVBoxLayout()

        form.addLayout(self.slider_section(
            "Jasność:",
            self.brightness_slider,
            self.brightness_value
        ))

        form.addLayout(self.slider_section(
            "Kontrast:",
            self.contrast_slider,
            self.contrast_value
        ))

        form.addLayout(self.slider_section(
            "Korekcja Gamma:",
            self.gamma_slider,
            self.gamma_value
        ))

        form.addWidget(self.negative_button)

        form.addWidget(self.threshold_enabled)
        form.addLayout(self.slider_section(
            "Progowanie:",
            self.threshold_slider,
            self.threshold_value
        ))

        # połączenia sygnałów i slotów
        for slider in (
            self.brightness_slider,
            self.contrast_slider,
            self.gamma_slider,
            self.threshold_slider
        ):
            slider.valueChanged.connect(self.update_preview)

        self.threshold_enabled.toggled.connect(self.update_preview)

        # przyciski Zastosuj i Anuluj
        apply_button = QPushButton("Zastosuj")
        cancel_button = QPushButton("Anuluj")
        apply_button.clicked.connect(self.apply)
        cancel_button.clicked.connect(self.reject)

        buttons = QHBoxLayout()
        buttons.addWidget(apply_button)
        buttons.addWidget(cancel_button)

        layout = QVBoxLayout(self)
        layout.addWidget(self.preview)
        layout.addLayout(form)
        layout.addLayout(buttons)

        self.update_preview()

    def slider_section(self, title, slider, value_label):
        section = QVBoxLayout()

        header = QHBoxLayout()
        header.addWidget(QLabel(title))
        header.addStretch()
        header.addWidget(value_label)

        section.addLayout(header)
        section.addWidget(slider)

        return section

    # tworzy nowy obraz z zastosowanymi zmianami 
    def create_adjusted_image(self): 
        result = self.original_image.copy()

        brightness = self.brightness_slider.value()
        contrast = self.contrast_slider.value() / 100
        gamma = self.gamma_slider.value() / 100

        if brightness != 0:
            result = adjust_image(result, "brightness", brightness)

        if contrast != 1:
            result = adjust_image(result, "contrast", contrast)

        if gamma != 1:
            result = adjust_image(result, "gamma", gamma)

        if self.negative_button.isChecked():
            result = adjust_image(result, "negative")

        if self.threshold_enabled.isChecked():
            result = adjust_image(
                result, "threshold", self.threshold_slider.value()
            )

        return result

    def update_preview(self, value=None):
        self.brightness_value.setText(
            str(self.brightness_slider.value())
        )
        self.contrast_value.setText(
            f"{self.contrast_slider.value() / 100:.2f}"
        )
        self.gamma_value.setText(
            f"{self.gamma_slider.value() / 100:.2f}"
        )
        self.threshold_value.setText(
            str(self.threshold_slider.value())
        )

        self.threshold_slider.setEnabled(
            self.threshold_enabled.isChecked()
        )

        result = self.create_adjusted_image()

        pixmap = QPixmap.fromImage(result).scaled(
            self.preview.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.FastTransformation
        )
        self.preview.setPixmap(pixmap)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_preview()

    def apply(self):
        self.result_image = self.create_adjusted_image()
        self.accept()


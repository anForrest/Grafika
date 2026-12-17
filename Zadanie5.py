import math
import random

from PySide6.QtWidgets import (
    QDialog, 
    QLabel, 
    QComboBox, 
    QSlider, 
    QPushButton, 
    QVBoxLayout, 
    QHBoxLayout, 
    QFormLayout, 
    QGridLayout, 
    QDoubleSpinBox, 
    QMessageBox, 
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
    round_value, 
    to_grayscale_average, 
)


# ZADANIE 5 - Metody polepszania jakości obrazów: 
    # uniwersalny splot - uśredniający, Gaussa, wyostrzanie Laplace'a, własna maska
    # filtr medianowy
    # Sobel filtr (wykrywanie krawędzi)
    # szum sól i pieprz



# uniwersalna funkcja splotu dla dowolnej maski 3x3 i dzielnika
# dla pikseli skrajnych, elementy maski poza obrazem zastępujemy 
# najbliższym pikselem (metoda powielania krawędzi)
def convolution(image, mask, divider=1):
    
    if mask is None or len(mask) != 3 or any(len(row) != 3 for row in mask):
        raise ValueError("Maska musi być wielkości 3x3")
    if divider == 0:
        raise ValueError("Dzielnik nie może być równy zero")

    raw, width, height = read_image(image)
    output = bytearray(len(raw))

    # iteracja po pikselach obrazu
    for y in range(height):
        for x in range(width):
            sums = [0.0, 0.0, 0.0] # sumy dla kanałów R G B
            
            # iteracja po sąsiednich pikselach (masce) 3x3
            for ky in range(3):
                for kx in range(3):

                    # poza obrazem zastępujemy najbliższym pikselem
                    # współrzędne sąsiada (elementu maski)
                    px = max(0, min(width - 1, x + kx - 1))
                    py = max(0, min(height - 1, y + ky - 1))
                    p = (py * width + px) * 4 # pozycja piksela w tablicy bajtów

                    # mnożymy wartość piksela przez odpowiedni współczynnik maski
                    multiplier = mask[ky][kx]
                    # i sumujemy dla każdego kanału oddzielnie
                    sums[0] += raw[p + R] * multiplier
                    sums[1] += raw[p + G] * multiplier
                    sums[2] += raw[p + B] * multiplier

            # zapisujemy wynik w obrazie wyjściowym
            i = (y * width + x) * 4 # pozycja piksela w tablicy wyjściowej
            output[i + R] = round_value(sums[0] / divider)
            output[i + G] = round_value(sums[1] / divider)
            output[i + B] = round_value(sums[2] / divider)
            output[i + A] = 255

    return make_image(width, height, output)


# filtr medianowy 3x3 - liczony niezależnie dla kanałów RGB
def median_filter(image):
    
    if image.isNull():
        return QImage()

    raw, width, height = read_image(image)
    output = bytearray(len(raw)) 

    # iteracja po pikselach obrazu
    for y in range(height):
        for x in range(width):
            # listy wartości kanałów RGB
            red_values = []
            green_values = []
            blue_values = []

            # iteracja po sąsiednich pikselach (masce) 3x3
            for ky in range(3):
                for kx in range(3):
                    
                    # poza obrazem zastępujemy najbliższym pikselem
                    px = max(0, min(width - 1, x + kx - 1)) 
                    py = max(0, min(height - 1, y + ky - 1))
                    p = (py * width + px) * 4 # pozycja piksela w tablicy bajtów

                    # dodajemy wartości kanałów do odpowiednich list
                    red_values.append(raw[p + R])
                    green_values.append(raw[p + G])
                    blue_values.append(raw[p + B])

            # sortowanie wartości każdego kanału
            red_values.sort()
            green_values.sort()
            blue_values.sort()
            
            i = (y * width + x) * 4 # pozycja piksela w tablicy wyjściowej

            # mediana
            output[i + R] = red_values[4]
            output[i + G] = green_values[4]
            output[i + B] = blue_values[4]
            
            output[i + A] = 255

    return make_image(width, height, output)


# sobel na obrazie w skali szarości
# sobel analizuje zmiany jasności a nie poszczególnych kolorów
def sobel_filter(image):
   
    if image.isNull():
        return QImage()

    raw, width, height = read_image(to_grayscale_average(image))
    output = bytearray(len(raw))

    # maska wykrywająca zmiany poziome
    gx_mask = ((-1, 0, 1), 
               (-2, 0, 2), 
               (-1, 0, 1))
    # maska wykrywająca zmiany pionowe
    gy_mask = ((-1, -2, -1), 
               (0, 0, 0), 
               (1, 2, 1))

    for y in range(height):
        for x in range(width):
            gx = 0
            gy = 0

            for ky in range(3):
                for kx in range(3):
                    # poza obrazem zastępujemy najbliższym pikselem
                    px = max(0, min(width - 1, x + kx - 1))
                    py = max(0, min(height - 1, y + ky - 1))
                    p = (py * width + px) * 4
                    value = raw[p + R] # wartość piksela w skali szarości (R=G=B)

                    # obliczamy składowe gradientu dla obu masek
                    gx += value * gx_mask[ky][kx]
                    gy += value * gy_mask[ky][kx]

            # obliczamy moduł gradientu (pierwiastek z sumy kwadratów)
            gradient_module = round_value(math.sqrt( gx*gx + gy*gy ))
            i = (y * width + x) * 4 # pozycja piksela w tablicy wyjściowej
            output[i + R] = gradient_module
            output[i + G] = gradient_module
            output[i + B] = gradient_module
            output[i + A] = 255

    return make_image(width, height, output)


# dodaje losowy szum sól i pieprz do podanego procentu pikseli
def salt_and_pepper_noise(image, noise_percent):

    if image.isNull():
        return QImage()

    raw, width, height = read_image(image)
    output = bytearray(raw)

    # liczba pikseli i pikseli do zaszumienia
    pixel_count = width * height
    amount = max(0.0, min(100.0, float(noise_percent))) # obcięcie do zakresu 0-100
    noisy_count = int(pixel_count * amount / 100.0 + 0.5)

    if noisy_count == 0:
        return make_image(width, height, output)

    # losujemy unikalne pozycje pikseli do zaszumienia
    positions = random.sample(range(pixel_count), min(noisy_count, pixel_count))
    for position in positions:
        color = 0 if random.random() < 0.5 else 255 # losowany biały lub czarny
        i = position * 4
        output[i + R] = color
        output[i + G] = color
        output[i + B] = color
        output[i + A] = 255

    return make_image(width, height, output)



# wybór i wywołanie filtra
def apply_filter(image, filter_name, mask=None, divider=1, noise_percent=10):

    # wygładzenie przez uśrednianie sąsiadów
    if filter_name == "Uśredniający":
        return convolution(image, ((1, 1, 1), 
                                   (1, 1, 1), 
                                   (1, 1, 1)), 9)

    # delikatniejsze wygładzenie - większy wpływ mają bliższe piksele
    if filter_name == "Gaussa":
        return convolution(image, ((1, 2, 1), 
                                   (2, 4, 2), 
                                   (1, 2, 1)), 16)

    if filter_name == "Medianowy":
        return median_filter(image)

    # wzmocnienie wartości piksela przez odjęcie wpływu sąsiadów
    if filter_name == "Wyostrzanie Laplace'a":
        return convolution(image, ((0, -1, 0), 
                                   (-1, 5, -1), 
                                   (0, -1, 0)), 1)

    if filter_name == "Sobel":
        return sobel_filter(image)
    
    if filter_name == "Własna maska":
        return convolution(image, mask, divider)

    if filter_name == "Szum sól i pieprz":
        return salt_and_pepper_noise(image, noise_percent)
   
    else:
        raise ValueError("Nieznany filtr: " + str(filter_name))


# okno dialogowe filtrów
class FilterDialog(QDialog):

    FILTERS = (
        "Uśredniający", 
        "Gaussa", 
        "Medianowy", 
        "Wyostrzanie Laplace'a", 
        "Sobel", 
        "Własna maska", 
        "Szum sól i pieprz" 
    )

    def __init__(self, original_image, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Filtry")
        self.resize(850, 650)
        self.original_image = original_image.copy()
        self.result_image = None
        self.preview_result = None

        self.preview = QLabel()
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setMinimumSize(400, 300)

        self.filter_box = QComboBox()
        self.filter_box.addItems(self.FILTERS)
        self.filter_box.currentTextChanged.connect(self.change_filter)

        self.noise_slider = QSlider(Qt.Orientation.Horizontal)
        self.noise_slider.setRange(0, 100)
        self.noise_slider.setValue(10)
        self.noise_percent = QLabel("10%")
        self.noise_slider.valueChanged.connect(self.update_preview)

        self.mask_inputs = []
        mask_layout = QGridLayout()
        for row in range(3):
            for column in range(3):
                field = QDoubleSpinBox()
                field.setRange(-1000, 1000)
                field.setDecimals(3)
                field.setValue(1 if row == 1 and column == 1 else 0)
                field.valueChanged.connect(self.update_preview)
                self.mask_inputs.append(field)
                mask_layout.addWidget(field, row, column)

        self.divider_input = QDoubleSpinBox()
        self.divider_input.setRange(-1000, 1000)
        self.divider_input.setDecimals(3)
        self.divider_input.setValue(1)
        self.divider_input.valueChanged.connect(self.update_preview)

        settings = QFormLayout()
        settings.addRow("Filtr: ", self.filter_box)
        settings.addRow("Natężenie szumu (% pikseli): ", self.noise_row())
        settings.addRow("Współczynniki własnej maski 3x3: ", mask_layout)
        settings.addRow("Dzielnik: ", self.divider_input)

        apply_button = QPushButton("Zastosuj")
        cancel_button = QPushButton("Anuluj")
        apply_button.clicked.connect(self.apply)
        cancel_button.clicked.connect(self.reject)

        buttons = QHBoxLayout()
        buttons.addWidget(apply_button)
        buttons.addWidget(cancel_button)

        layout = QVBoxLayout(self)
        layout.addWidget(self.preview, 1)
        layout.addLayout(settings)
        layout.addLayout(buttons)

        self.change_filter(self.filter_box.currentText())

    def noise_row(self):
        row = QHBoxLayout()
        row.addWidget(self.noise_slider, 1)
        row.addWidget(self.noise_percent)
        from PySide6.QtWidgets import QWidget
        container = QWidget()
        container.setLayout(row)
        return container

    def get_mask(self):
        values = [field.value() for field in self.mask_inputs]
        return [values[0:3], values[3:6], values[6:9]]

    def change_filter(self, name):
        is_custom = name == "Własna maska"
        is_noise = name == "Szum sól i pieprz"
        for field in self.mask_inputs:
            field.setEnabled(is_custom)
        self.divider_input.setEnabled(is_custom)
        self.noise_slider.setEnabled(is_noise)
        self.update_preview()

    def create_result(self):
        return apply_filter(
            self.original_image,
            self.filter_box.currentText(),
            self.get_mask(),
            self.divider_input.value(),
            self.noise_slider.value()
        )

    def update_preview(self, value=None):
        self.noise_percent.setText(f"{self.noise_slider.value()}%")
        try:
            result = self.create_result()
        except ValueError as error:
            self.preview.setText(str(error))
            return

        self.preview_result = result.copy()
        pixmap = QPixmap.fromImage(result).scaled(
            self.preview.size(), Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.FastTransformation
        )
        self.preview.setPixmap(pixmap)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_preview()

    def apply(self):
        try:
            if self.preview_result is None:
                self.preview_result = self.create_result()
            self.result_image = self.preview_result.copy()
        except ValueError as error:
            QMessageBox.warning(self, "Nieprawidłowe ustawienia", str(error))
            return
        self.accept()

import sys

from PySide6.QtWidgets import (
    QWidget,        # baza panelu
    QLabel,         # podpisy, próbka koloru
    QSlider,        # suwaki kanałów
    QSpinBox,       # pola liczbowe kanałów
    QGroupBox,      # ramka wokół modelu barw
    QGridLayout,    # siatka suwak + pole liczbowe
    QVBoxLayout,    # układ pionowy
    QHBoxLayout,    # układ poziomy
    QPushButton,    # przyciski
    QDialog,        # okno porównania skal szarości
)

from PySide6.QtGui import (
    QImage,
    QPixmap,
)

from PySide6.QtCore import (
    Qt,
    Signal,
)


# ZADANIE 3 - Przestrzenie Barw

#   RGB     - każdy kanał 0-255
#   CMYK    - każdy kanał 0-100 %
#   HSV     - H: 0-360 (stopni), S: 0-100%, V: 0-100%



# konwersje modeli

def rgb_to_cmyk(r, g, b):
    # RGB (0-255) -> CMYK (0-100)
    r, g, b = r / 255, g / 255, b / 255

    max_c = max(r, g, b)

    # czarny: max = 0 -> K = 100%, a C, M, Y = 0 (bez dzielenia przez 0)
    if max_c == 0:
        return 0.0, 0.0, 0.0, 100.0

    k = 1 - max_c
    c = (1 - r - k) / (1 - k)
    m = (1 - g - k) / (1 - k)
    y = (1 - b - k) / (1 - k)

    return c * 100, m * 100, y * 100, k * 100


def cmyk_to_rgb(c, m, y, k):
    # CMYK (0-100) -> RGB (0-255)
    c, m, y, k = c / 100, m / 100, y / 100, k / 100

    r = 255 * (1 - c) * (1 - k)
    g = 255 * (1 - m) * (1 - k)
    b = 255 * (1 - y) * (1 - k)

    return r, g, b


def rgb_to_hsv(r, g, b):
    # RGB (0-255) -> HSV (H: 0-360, S: 0-100, V: 0-100)
    r, g, b = r / 255, g / 255, b / 255

    max_c = max(r, g, b)
    min_c = min(r, g, b)
    delta = max_c - min_c

    # odcień
    if delta == 0:
        h = 0.0     # odcienie szarości - H nieokreślone
    elif max_c == r:
        h = 60 * (((g - b) / delta) % 6)
    elif max_c == g:
        h = 60 * ((b - r) / delta + 2)
    else:
        h = 60 * ((r - g) / delta + 4)

    # nasycenie (dla czarnego max = 0, więc nie dzielimy)
    s = 0.0 if max_c == 0 else delta / max_c

    # jasność
    v = max_c

    return h, s * 100, v * 100


def hsv_to_rgb(h, s, v):
    # HSV (H: 0-360, S: 0-100, V: 0-100) -> RGB (0-255)
    h = h % 360     # 360 stopni == 0
    s, v = s / 100, v / 100

    chroma = v * s
    x = chroma * (1 - abs((h / 60) % 2 - 1))
    m = v - chroma

    sector = int(h // 60)

    if sector == 0:
        r, g, b = chroma, x, 0
    elif sector == 1:
        r, g, b = x, chroma, 0
    elif sector == 2:
        r, g, b = 0, chroma, x
    elif sector == 3:
        r, g, b = 0, x, chroma
    elif sector == 4:
        r, g, b = x, 0, chroma
    else:
        r, g, b = chroma, 0, x

    return (r + m) * 255, (g + m) * 255, (b + m) * 255


def round_value(value):
    # zaokrągla i obcina wartość do zakresu 0-255
    return max(0, min(255, round(value)))



# dostęp do pikseli (RGB32) i odczyt obrazu (bajty)

# kolejność bajtów zależy od endianowości
if sys.byteorder == "little":
    R, G, B, A = 2, 1, 0, 3     # bajty: B G R A
else:
    R, G, B, A = 1, 2, 3, 0     # bajty: A R G B

# odczyt bajtów, szerokości i wysokości obrazu w RGB32
def read_image(image):  

    image = image.convertToFormat(QImage.Format.Format_RGB32)
    width, height = image.width(), image.height()

    # RGB32 ma zawsze 4 bajty na piksel, więc wiersze nie mają dopełnienia
    data = bytes(image.constBits())[:width * height * 4]

    return data, width, height

# tworzy obraz RGB32 z bufora bajtów
def make_image(width, height, data):    

    image = QImage(width, height, QImage.Format.Format_RGB32)
    buffer = image.bits()
    buffer[:len(data)] = data
    return image

# zwraca R G B piksela o współrzędnych x, y
def get_pixel_rgb(image, x, y): 
    value = image.pixel(x, y)   # format 0xAARRGGBB
    return (value >> 16) & 255, (value >> 8) & 255, value & 255 # przesuwamy bity




# operacje na całym obrazie


# skala szarości z wagami z polecenia: 0,299 R + 0,587 G + 0,114 B
def to_grayscale_weighted(image):

    raw_data, width, height = read_image(image)
    data = bytearray(len(raw_data))

    for i in range(0, len(raw_data), 4): # każdy piksel zajmuje 4 bajty - idziemy po obrazie co 4 bajty (i)
        r = raw_data[i + R]
        g = raw_data[i + G]
        b = raw_data[i + B]

        gray = int(0.299 * r + 0.587 * g + 0.114 * b + 0.5)  # + 0.5 zaokrągla

        data[i + R] = gray
        data[i + G] = gray
        data[i + B] = gray
        data[i + A] = 255

    return make_image(width, height, data)


# skala szarości - średnia arytmetyczna (R + G + B) / 3
def to_grayscale_average(image):

    raw_data, width, height = read_image(image)
    data = bytearray(len(raw_data))

    for i in range(0, len(raw_data), 4):
        r = raw_data[i + R]
        g = raw_data[i + G]
        b = raw_data[i + B]

        gray = int((r + g + b) / 3 + 0.5)   # + 0.5 zaokrągla

        data[i + R] = gray
        data[i + G] = gray
        data[i + B] = gray
        data[i + A] = 255

    return make_image(width, height, data)


# podgląd pojedynczego kanału (w kolorze lub grayscale)
def channel_image(image, channel, in_color=False):

    if channel == "R":
        offset = R
    elif channel == "G":
        offset = G
    elif channel == "B":
        offset = B
    else:
        raise ValueError("Kanał musi być równy R, G albo B")

    raw_data, width, height = read_image(image)
    data = bytearray(len(raw_data))      # na start same zera (czarny)

    for i in range(0, len(raw_data), 4):
        value = raw_data[i + offset]

        if in_color:
            data[i + offset] = value    # tylko wybrany kanał, reszta = 0
        else:
            data[i + R] = value
            data[i + G] = value
            data[i + B] = value

        data[i + A] = 255

    return make_image(width, height, data)


# porównanie obrazu w 2 skalach szarości
def compare_grayscales(gray_a, gray_b):

    raw_a, width, height = read_image(gray_a)
    raw_b, _, _ = read_image(gray_b)

    data = bytearray(len(raw_a))    # obraz różnicy

    sum_diff = 0
    max_diff = 0
    different = 0   # ile pikseli się różni

    for i in range(0, len(raw_a), 4):
        diff = abs(raw_a[i + R] - raw_b[i + R])

        sum_diff += diff
        if diff > max_diff:
            max_diff = diff
        if diff != 0:
            different += 1

        shown = min(255, diff)  # różnica skal szarości

        data[i + R] = shown
        data[i + G] = shown
        data[i + B] = shown
        data[i + A] = 255

    pixels = width * height
    mean_diff = sum_diff / pixels if pixels > 0 else 0.0

    return mean_diff, max_diff, different, make_image(width, height, data)


# panel kolorów

class ColorPanel(QWidget):

    colorChanged = Signal(int, int, int)    # R G B po każdej zmianie

    MODELS = {
        "RGB": [("R", 0, 255), ("G", 0, 255), ("B", 0, 255)],
        "CMYK": [("C", 0, 100), ("M", 0, 100), ("Y", 0, 100), ("K", 0, 100)],
        "HSV": [("H (°)", 0, 360), ("S (%)", 0, 100), ("V (%)", 0, 100)],
    }

    def __init__(self, parent=None):
        super().__init__(parent)

        # aktualny kolor jako float 0-255
        self._rgb = (0.0, 0.0, 0.0)

        self.controls = {}      # model -> lista (suwak i pole liczbowe)

        layout = QVBoxLayout(self)

        # próbka koloru
        self.swatch = QLabel()
        self.swatch.setFixedHeight(60)
        layout.addWidget(self.swatch)

        # grupy modeli
        for model, channels in self.MODELS.items():
            box = QGroupBox(model)
            grid = QGridLayout(box)
            self.controls[model] = []

            for row, (name, low, high) in enumerate(channels):
                slider = QSlider(Qt.Orientation.Horizontal)
                slider.setRange(low, high)

                spin = QSpinBox()
                spin.setRange(low, high)

                # suwak i pole liczbowe zmieniają się razem
                slider.valueChanged.connect(spin.setValue)
                spin.valueChanged.connect(slider.setValue)

                # każdy model ma własną funkcję reagującą na zmianę
                if model == "RGB":
                    spin.valueChanged.connect(self.rgb_changed)
                elif model == "CMYK":
                    spin.valueChanged.connect(self.cmyk_changed)
                else:
                    spin.valueChanged.connect(self.hsv_changed)

                grid.addWidget(QLabel(name), row, 0)
                grid.addWidget(slider, row, 1)
                grid.addWidget(spin, row, 2)

                self.controls[model].append((slider, spin))

            layout.addWidget(box)

        # tekstowe podsumowanie koloru we wszystkich modelach
        self.info_label = QLabel()
        self.info_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        layout.addWidget(self.info_label)

        layout.addStretch(1)

        self.set_rgb(0, 0, 0)


    def current_rgb(self):
        r, g, b = self._rgb
        return round_value(r), round_value(g), round_value(b)


    def set_rgb(self, r, g, b):
        # ustawia kolor z zewnątrz (pipeta/pen) i odświeża wszystkie modele
        self._rgb = (float(r), float(g), float(b))
        self.refresh(skip=None)

        r, g, b = self.current_rgb()
        self.colorChanged.emit(r, g, b)


    def read_values(self, model):   # odczyt wartości pól liczbowych danego modelu

        values = []
        for slider, spin in self.controls[model]:
            values.append(spin.value())
        return values


    # użytkownik zmienił wartość kontrolek RGB / CMYK / HSV

    def rgb_changed(self):
        r, g, b = self.read_values("RGB")
        self._rgb = (float(r), float(g), float(b))
        self.after_user_change("RGB")


    def cmyk_changed(self):
        c, m, y, k = self.read_values("CMYK")
        self._rgb = cmyk_to_rgb(c, m, y, k)
        self.after_user_change("CMYK")


    def hsv_changed(self):
        h, s, v = self.read_values("HSV")
        self._rgb = hsv_to_rgb(h, s, v)
        self.after_user_change("HSV")


    def after_user_change(self, model):
        # pomijamy model który użytkownik zmienia
        self.refresh(skip=model)

        r, g, b = self.current_rgb()
        self.colorChanged.emit(r, g, b)


    def set_controls(self, model, values):
        
        for i in range(len(values)):
            slider, spin = self.controls[model][i]

            slider.blockSignals(True)   # żeby nie wywołać zmiany koloru w kółko
            spin.blockSignals(True)
            slider.setValue(values[i])
            spin.setValue(values[i])
            slider.blockSignals(False)
            spin.blockSignals(False)


    def refresh(self, skip):

        r, g, b = self._rgb
        cmyk = rgb_to_cmyk(r, g, b)
        hsv = rgb_to_hsv(r, g, b)

        if skip != "RGB":
            self.set_controls("RGB", [round_value(r), round_value(g), round_value(b)])
        if skip != "CMYK":
            self.set_controls("CMYK", [round(cmyk[0]), round(cmyk[1]), round(cmyk[2]), round(cmyk[3])])
        if skip != "HSV":
            self.set_controls("HSV", [round(hsv[0]), round(hsv[1]), round(hsv[2])])

        ri, gi, bi = self.current_rgb()

        self.swatch.setStyleSheet(
            f"background-color: rgb({ri}, {gi}, {bi});"
            "border: 1px solid black;"
        )

        self.info_label.setText(
            f"HEX: #{ri:02X}{gi:02X}{bi:02X}\n"
            f"RGB: {ri}, {gi}, {bi}\n"
            f"CMYK: {cmyk[0]:.1f}%, {cmyk[1]:.1f}%, "
            f"{cmyk[2]:.1f}%, {cmyk[3]:.1f}%\n"
            f"HSV: {hsv[0]:.1f}°, {hsv[1]:.1f}%, {hsv[2]:.1f}%"
        )


# okno porównania skal szarości

class GrayscaleCompareDialog(QDialog):

    def __init__(self, image, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Porównanie skal szarości")

        self.choice = None      # "weighted" / "average" / None

        weighted = to_grayscale_weighted(image)
        average = to_grayscale_average(image)
        mean_diff, max_diff, different, diff_image = compare_grayscales(
            weighted, average
        )

        total = image.width() * image.height()
        percent = 100 * different / total if total > 0 else 0

        images_layout = QHBoxLayout()
        for title, picture in (
            ("Oryginał", image),
            ("Wagi 0,299 / 0,587 / 0,114", weighted),
            ("Średnia arytmetyczna", average),
            ("Różnica", diff_image),
        ):
            column = QVBoxLayout()

            label = QLabel()
            label.setPixmap(QPixmap.fromImage(
                picture.scaled(
                    260, 260,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.FastTransformation
                )
            ))
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)

            caption = QLabel(title)
            caption.setAlignment(Qt.AlignmentFlag.AlignCenter)

            column.addWidget(label)
            column.addWidget(caption)
            images_layout.addLayout(column)

        stats = QLabel(
            f"Średnia różnica jasności: {mean_diff:.2f} (w skali 0-255)\n"
            f"Maksymalna różnica: {max_diff}\n"
            f"Piksele o różnej jasności: {different} z {total} ({percent:.1f}%)"
        )

        buttons = QHBoxLayout()

        apply_weighted = QPushButton("Użyj skali szarości z wagami")
        apply_weighted.clicked.connect(self.choose_weighted)
        buttons.addWidget(apply_weighted)

        apply_average = QPushButton("Użyj skali szarości średniej")
        apply_average.clicked.connect(self.choose_average)
        buttons.addWidget(apply_average)

        close = QPushButton("Zamknij")
        close.clicked.connect(self.reject)
        buttons.addWidget(close)

        layout = QVBoxLayout(self)
        layout.addLayout(images_layout)
        layout.addWidget(stats)
        layout.addLayout(buttons)


    def choose_weighted(self):
        self.choice = "weighted"
        self.accept()


    def choose_average(self):
        self.choice = "average"
        self.accept()



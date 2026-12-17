from PySide6.QtCore import Qt

from PySide6.QtGui import (
    QPainter,
    QColor,
    QPen,
    QBrush,
    QFont,
)

from PySide6.QtWidgets import (
    QDialog,
    QWidget,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QComboBox,
    QSlider,
    QGroupBox,
    QSplitter,
    QSizePolicy,
)

from Zadanie3 import (
    read_image, 
    make_image, 
    R, G, B, A, 
    round_value, 
    to_grayscale_average, 
)

from Zadanie4 import adjust_image   # progowanie (threshold)


# ZADANIE 6 - Histogram i binaryzacja
    # histogram jasności i kanałów
    # progowanie ręczne i automatyczny dobór progu - średnia i Otsu
    # rozciąganie i wyrównanie (equalizacja) histogramu



# oblicza ilość pikseli każdej wartości jasności dla R G B i szarości
def calculate_histogram(image, channel="gray"):

    histogram = [0] * 256 # 256 przedziałów jasności

    # dla histogramu jasności - funkcja sklali szarości z Zadania 3
    if channel == "gray":
        image = to_grayscale_average(image)

    raw, width, height = read_image(image)

    for i in range(0, width * height * 4, 4): 

        if channel == "R":
            value = raw[i + R]

        elif channel == "G":
            value = raw[i + G]

        elif channel == "B":
            value = raw[i + B]

        else: # channel == "gray":
            value = raw[i + R]

        histogram[value] += 1

    return histogram


# oblicza min, max i średnią jasność
def calculate_statistics(histogram):
    
    total = sum(histogram)

    if total == 0:
        return 0, 0, 0.0

    minimum = 0 # pierwszy niepusty przedział histogramu (najmniejsza występująca jasność)
    maximum = 255 # ostatni niepusty przedział histogramu

    for i in range(256): # od 0 do 255
        if histogram[i] > 0:
            minimum = i
            break

    for i in range(255, -1, -1): # od 255 do 0
        if histogram[i] > 0:
            maximum = i
            break

    weighted_sum = sum( # suma wszystkich (wartość * ilość) pikseli
        value * count 
        for value, count in enumerate(histogram) # enumerate zwraca indeks i wartość z listy
    )

    average = weighted_sum / total

    return minimum, maximum, average


# progowanie funkcją z Zadania 4
def threshold_image(image, threshold):

    return adjust_image( image, "threshold", int(threshold))


# wyznacza próg średnią jasnością obrazu
def mean_threshold(histogram):

    _, _, average = calculate_statistics(histogram) # potrzebujemy tylko average

    return round_value(average)


# wyznacza próg Otsu
def otsu_threshold(histogram):

    total = sum(histogram)

    if total == 0:
        return 0

    weighted_sum = sum( # suma ważona jasności
        value * count
        for value, count in enumerate(histogram)
    )

    background_count = 0 # liczba pikseli należących do tła (1 grupa)
    background_sum = 0 # suma jasności ^

    maximum_variance = -1 # największa dotychczasowa wariancja międzyklasowa
    best_threshold = 0 # najlepszy dotychczasowy próg


    for threshold in range(256): # sprawdza wszystkie możliwe progi

        background_count += histogram[threshold]
        if background_count == 0:
            continue

        foreground_count = total - background_count
        if foreground_count == 0:
            break

        background_sum += threshold * histogram[threshold] 

        # średnie jasności obu grup
        background_mean = (background_sum / background_count)
        foreground_mean = ( (weighted_sum - background_sum) / foreground_count)

        # wariancja międzyklasowa - sprawdza jak bardzo różnią się grupy
        variance = ( background_count * foreground_count * 
                    (background_mean - foreground_mean) ** 2 )

        # zapamiętanie największej wariancji i najlepszego threshold
        if variance > maximum_variance:
            maximum_variance = variance
            best_threshold = threshold

    return best_threshold


# rozciąganie histogramu do pełnego zakresu 0-255
def stretch_histogram(image):

    gray_image = to_grayscale_average(image)

    histogram = calculate_histogram(gray_image, "gray")
    minimum, maximum, _ = calculate_statistics(histogram)

    if minimum == maximum: # nie ma zakresu do rozciągnięcia (obraz jednolity)
        return gray_image

    raw, width, height = read_image(gray_image)
    data = bytearray(len(raw))

    for i in range(0, width * height * 4, 4):

        old_value = raw[i + R]

        # obliczenie nowej jasności piksela
        new_value = round_value((old_value - minimum) * 255 / (maximum - minimum))

        # zapis nowej jasności
        data[i + R] = new_value
        data[i + G] = new_value
        data[i + B] = new_value
        data[i + A] = 255

    return make_image(width, height, data)


# wyrównanie histogramu - Cumulative Distribution Function
def equalize_histogram(image):

    gray = to_grayscale_average(image)

    histogram = calculate_histogram(gray, "gray")
    minimum, maximum, _ = calculate_statistics(histogram)

    total_pixels = sum(histogram)
    if total_pixels == 0:
        return gray

    raw, width, height = read_image(gray)

    if minimum == maximum: # obraz jednolity
        return gray

    # pusta lista w której będziemy zapisywać dystrybuantę CDF
    # przechowuje skumulowaną liczbę pikseli o jasności <= danej wartości
    cumulative = [0] * 256
    running_sum = 0 # bieżąca suma pikseli

    for i in range(256):
        running_sum += histogram[i]
        cumulative[i] = running_sum

    # pierwsza niezerowa wart. cdf (liczba pikseli o najmniejszej jasności)
    cdf_min = cumulative[minimum]
    denominator = total_pixels - cdf_min

    if denominator <= 0:
        return gray

    data = bytearray(len(raw))

    for i in range(0, width * height * 4, 4):

        old_value = raw[i + R]

        # obliczenie nowej jasności
        new_value = round_value((cumulative[old_value] - cdf_min) * 255 / denominator)

        # zapis nowej jasności
        data[i + R] = new_value
        data[i + G] = new_value
        data[i + B] = new_value
        data[i + A] = 255

    return make_image(width, height, data)





# WIDGET HISTOGRAMU

class HistogramWidget(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.histogram = [0] * 256
        self.threshold = None
        self.channel = "gray"

        self.setMinimumHeight(190)
        self.setMinimumWidth(300)

        self.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Expanding
        )

    def set_histogram(self, histogram, threshold=None, channel="gray"):

        self.histogram = histogram
        self.threshold = threshold
        self.channel = channel

        self.update()

    def paintEvent(self, event):

        painter = QPainter(self)

        # kolor tła
        painter.fillRect(self.rect(), QColor(255, 255, 255))

        # wielkości
        left = 45
        right = self.width() - 15
        top = 20
        bottom = self.height() - 30

        graph_width = right - left
        graph_height = bottom - top

        if graph_width <= 0 or graph_height <= 0:
            return

        # osie wykresu
        painter.setPen(QPen(Qt.black, 1))
        painter.drawLine(left, bottom, left, top)
        painter.drawLine(left, bottom, right, bottom)

        maximum = max(self.histogram)

        if maximum == 0:
            maximum = 1

        # kolor histogramu
        if self.channel == "R":
            bar_color = QColor(255, 0, 0)
        elif self.channel == "G":
            bar_color = QColor(0, 255, 0)
        elif self.channel == "B":
            bar_color = QColor(0, 0, 255)
        else:
            bar_color = QColor(0, 0, 0)

        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(bar_color))

        bar_width = graph_width / 256

        # rysowanie histogramu
        for value in range(256):

            bar_height = (self.histogram[value] / maximum * graph_height)

            x = left + value * bar_width
            y = bottom - bar_height

            painter.drawRect( # rysowanie słupków prymitywem - prostokąt
                int(x), 
                int(y), 
                max(1, int(bar_width + 1)), 
                int(bar_height)
            )

        # linia progu
        if self.threshold is not None:

            x = left + (self.threshold / 255) * graph_width

            pen = QPen(QColor(200, 200, 200), 2, Qt.DashLine)

            painter.setPen(pen)

            painter.drawLine(int(x), top, int(x), bottom) # rysowanie linii progu

        # opisy osi X
        painter.setPen(QPen(Qt.black))

        font = QFont()
        font.setPointSize(8)
        painter.setFont(font)

        painter.drawText(left - 5, bottom + 18, "0")
        painter.drawText(right - 25, bottom + 18, "255")

        painter.drawText(left + graph_width // 2 - 25, bottom + 18, "Jasność")

        # opis osi Y
        painter.drawText(5, top + 10, str(maximum))
        painter.drawText(20, bottom, "0")

        painter.drawText(10, graph_height // 2 + 25, "Ilość")



# WIDGET PODGLĄDU OBRAZU

class ImagePreview(QWidget):

    def __init__(self, image=None, parent=None):
        super().__init__(parent)

        self.image = image.copy()


    def paintEvent(self, event):

        painter = QPainter(self)

        painter.fillRect( self.rect(), QColor(225, 225, 225) )

        scaled = self.image.scaled(
            self.size(),
            Qt.KeepAspectRatio
        )

        x = (self.width() - scaled.width()) // 2
        y = (self.height() - scaled.height()) // 2

        painter.drawImage(x, y, scaled)




# GŁÓWNY DIALOG

class HistogramDialog(QDialog):

    def __init__(self, image, parent=None):

        super().__init__(parent)

        self.setWindowTitle("Histogram i binaryzacja")

        self.resize(1050, 750)

        self.original_image = image.copy()

        self.result_image = None

        self.current_image = image.copy()

        self.current_operation = "none"

        self.current_threshold = 128

        self.original_histogram = calculate_histogram(self.original_image,"gray")

        self.interface_setup()
        self.refresh()

    # interfejs
    def interface_setup(self):

        main_layout = QVBoxLayout(self)

        splitter = QSplitter(Qt.Horizontal)

        # LEWA STRONA - obrazy

        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)


        self.preview_mode_combo = QComboBox()
        self.preview_mode_combo.addItems([
            "Kolor",
            "Skala szarości"
        ])
        self.preview_mode_combo.currentIndexChanged.connect(self.change_preview_mode)
        left_layout.addWidget(self.preview_mode_combo)


        original_group = QGroupBox("Obraz oryginalny")
        original_layout = QVBoxLayout(original_group)

        self.original_preview = ImagePreview(self.original_image)

        original_layout.addWidget(self.original_preview)

        result_group = QGroupBox("Podgląd wyniku")
        result_layout = QVBoxLayout(result_group)

        self.result_preview = ImagePreview(self.current_image)

        result_layout.addWidget(self.result_preview)

        left_layout.addWidget(original_group)
        left_layout.addWidget(result_group)

        splitter.addWidget(left_widget)

        # PRAWA STRONA - histogram i operacje

        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)

        histogram_group = QGroupBox("Histogram")
        histogram_layout = QVBoxLayout(histogram_group)

        self.channel_combo = QComboBox()

        self.channel_combo.addItems([
            "Jasność",
            "Czerwony",
            "Zielony",
            "Niebieski"
        ])

        self.channel_combo.currentIndexChanged.connect(self.refresh_histogram)

        histogram_layout.addWidget(self.channel_combo)

        self.histogram_widget = HistogramWidget()

        histogram_layout.addWidget(self.histogram_widget)

        right_layout.addWidget(histogram_group)

        # statystyki

        statistics_group = QGroupBox("Statystyki jasności")
        statistics_layout = QGridLayout(statistics_group)

        self.minimum_label = QLabel()
        self.maximum_label = QLabel()
        self.average_label = QLabel()

        statistics_layout.addWidget(QLabel("Minimum:"), 0, 0)

        statistics_layout.addWidget(self.minimum_label, 0, 1)

        statistics_layout.addWidget(QLabel("Maksimum:"), 1, 0)

        statistics_layout.addWidget(self.maximum_label, 1, 1)

        statistics_layout.addWidget(QLabel("Średnia:"), 2, 0)

        statistics_layout.addWidget(self.average_label, 2, 1)

        right_layout.addWidget(statistics_group)

        # progowanie

        threshold_group = QGroupBox("Progowanie")
        threshold_layout = QVBoxLayout(threshold_group)

        self.threshold_value_label = QLabel("Próg: 128")

        self.threshold_slider = QSlider(Qt.Horizontal)

        self.threshold_slider.setRange(0, 255)
        self.threshold_slider.setValue(128)

        self.threshold_slider.valueChanged.connect(self.manual_threshold_changed)

        threshold_layout.addWidget(self.threshold_value_label)

        threshold_layout.addWidget(self.threshold_slider)

        buttons_layout = QHBoxLayout()

        mean_button = QPushButton("Próg średni")
        mean_button.clicked.connect(self.apply_mean_threshold)

        otsu_button = QPushButton("Metoda Otsu")
        otsu_button.clicked.connect(self.apply_otsu_threshold)

        buttons_layout.addWidget(mean_button)
        buttons_layout.addWidget(otsu_button)

        threshold_layout.addLayout(buttons_layout)

        right_layout.addWidget(threshold_group)

        # normalizacja

        normalization_group = QGroupBox("Normalizacja histogramu")

        normalization_layout = QVBoxLayout(normalization_group)

        stretch_button = QPushButton("Rozciągnij histogram")
        stretch_button.clicked.connect(self.apply_stretch)

        equalize_button = QPushButton("Wyrównaj histogram")
        equalize_button.clicked.connect(self.apply_equalization)

        normalization_layout.addWidget(stretch_button)
        normalization_layout.addWidget(equalize_button)

        right_layout.addWidget(normalization_group)

        # reset

        reset_button = QPushButton("Przywróć oryginał")

        reset_button.clicked.connect(self.reset_image)

        right_layout.addWidget(reset_button)

        right_layout.addStretch()

        splitter.addWidget(right_widget)

        splitter.setSizes([500, 500])

        main_layout.addWidget(splitter)

        # przyciski zastosuj/anuluj

        bottom_layout = QHBoxLayout()

        self.apply_button = QPushButton("Zastosuj")
        self.cancel_button = QPushButton("Anuluj")

        self.apply_button.clicked.connect(self.accept_result)
        self.cancel_button.clicked.connect(self.reject)

        bottom_layout.addStretch()

        bottom_layout.addWidget(self.apply_button)
        bottom_layout.addWidget(self.cancel_button)

        main_layout.addLayout(bottom_layout)


    # podgląd w kolorze / skali szarości
    def change_preview_mode(self):

        # podgląd kolorowy
        if self.preview_mode_combo.currentIndex() == 0: 
            original = self.original_image
            result = self.current_image
        
        # podgląd w skali szarości
        else: 
            original = to_grayscale_average(
                self.original_image
            )
            result = to_grayscale_average(
                self.current_image
            )

        self.original_preview.image = original.copy()
        self.original_preview.update()

        self.result_preview.image = result.copy()
        self.result_preview.update()

    
    # odświeżenie
    def refresh(self):

        self.change_preview_mode()

        histogram = calculate_histogram(self.current_image, "gray")

        minimum, maximum, average = calculate_statistics(histogram)

        self.minimum_label.setText(str(minimum))
        self.maximum_label.setText(str(maximum))
        self.average_label.setText(f"{average:.2f}")

        self.refresh_histogram()

    
    # odświeżenie histogramu
    def refresh_histogram(self):

        index = self.channel_combo.currentIndex()

        channels = ["gray", "R", "G", "B"]
        channel = channels[index]

        histogram = calculate_histogram(self.current_image, channel)

        threshold = None

        if self.current_operation == "threshold":
            threshold = self.current_threshold

        self.histogram_widget.set_histogram(
            histogram,
            threshold,
            channel
        )


    # zmiana obrazu
    def set_current_image(self, image, operation):

        self.current_image = image.copy()
        self.current_operation = operation

        self.refresh()


    # progowanie ręczne
    def manual_threshold_changed(self, value):

        self.current_threshold = value

        self.threshold_value_label.setText(f"Próg: {value}")

        result = threshold_image(self.original_image, value)

        self.set_current_image(result,"threshold")


    # progowanie średnią jasnością
    def apply_mean_threshold(self):

        histogram = calculate_histogram(self.original_image, "gray")

        threshold = mean_threshold(histogram)

        self.current_threshold = threshold

        self.threshold_slider.setValue(threshold)

        result = threshold_image(self.original_image, threshold)

        self.set_current_image(result, "threshold")


    # progowanie Otsu
    def apply_otsu_threshold(self):

        histogram = calculate_histogram(self.original_image,"gray")

        threshold = otsu_threshold(histogram)

        self.current_threshold = threshold

        self.threshold_slider.setValue(threshold)

        result = threshold_image(self.original_image, threshold)

        self.set_current_image(result, "threshold")


    # rozciąganie histogramu
    def apply_stretch(self):
        result = stretch_histogram(self.original_image)
        self.set_current_image(result, "stretch")


    # wyrównanie histogramu
    def apply_equalization(self):
        result = equalize_histogram( self.original_image )
        self.set_current_image(result, "equalization")


    # resetowanie obrazu do oryginału
    def reset_image(self):

        self.threshold_slider.blockSignals(True)

        self.threshold_slider.setValue(128)

        self.threshold_slider.blockSignals(False)

        self.current_image = self.original_image.copy()

        self.current_operation = "none"

        self.current_threshold = 128

        self.threshold_value_label.setText("Próg: 128")

        self.refresh()


    # zastosowanie zmian i zamknięcie dialogu
    def accept_result(self):
        self.result_image = self.current_image.copy()
        self.accept()




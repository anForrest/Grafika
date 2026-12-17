import sys

from PySide6.QtWidgets import (     # elementy interfejsu
    QApplication,   # aplikacja
    QMainWindow,    # okno główne
    QLabel,         # wyświetlanie obrazu
    QScrollArea,    # do skalowania kanwy
    QWidget,        # baza do kanwy
    QPushButton,    # przyciski
    QButtonGroup,   # grupowanie przycisków
    QVBoxLayout,    # układ elementów (piownowo)
    QHBoxLayout,    # układ elementów (poziomo)
    QColorDialog,   # wybór koloru
    QFileDialog,    # otwieranie i zapisywanie plików
    QSpinBox,       # pole numeryczne (wymiar kanwy i grubość linii)
    QMessageBox,    # komunikaty o błędach i informacje o pliku PPM
    QGroupBox,      # ramka operacji na obrazie
    QCheckBox,      # wybór: kanał w kolorze czy w skali szarości
)

from PySide6.QtGui import (     # rysowanie i grafika
    QPainter,       # linie i kształty
    QPen,           # kolor i grubość linii
    QBrush,         # kolor wypełnienia figur
    QColor,         # kolor
    QImage,         # edycja obrazu
    QUndoStack,     # historia zmian
    QUndoCommand,   # polecenia cofania i ponawiania
)

from PySide6.QtCore import (    # podstawowe elementy
    Qt,             # stałe
    QPointF,        # współrzędne punktu (float)
    QRectF,         # prostokąt (float)
    Signal,         # sygnały (pipeta)
)

from collections import deque


# import funkcji z Zadania 2 - format PPM 3 i PPM 6
from Zadanie2 import (
    import_ppm,
    export_ppm,
)

# import funkcji z Zadania 3 - panel kolorów, operacje na obrazie
from Zadanie3 import (
    ColorPanel,
    GrayscaleCompareDialog,
    to_grayscale_weighted,
    to_grayscale_average,
    channel_image,
    get_pixel_rgb,
)

# import funkcji z Zadania 4 - dialog korekcji obrazu
from Zadanie4 import ImageAdjustDialog

# import funkcji z Zadania 5 - dialog filtrów
from Zadanie5 import FilterDialog

# import funkcji z Zadania 6 - dialog histogramu
from Zadanie6 import HistogramDialog

# import funkcji z Zadania 7 - dialog krzywej Beziera
from Zadanie7 import BezierDialog

# import funkcji z Zadania 8 - dialog przekształceń geometrycznych
from Zadanie8 import TransformDialog



# opisuje pojedynczą zmianę obrazu (do historii)
class ChangeImage(QUndoCommand): 
    
    def __init__(self, canvas, before, after, description="Zmiana obrazu"):
        super().__init__(description)
        self.canvas = canvas
        self.before = before.copy()
        self.after = after.copy()

    def undo(self):
        self.canvas.set_image(self.before.copy())

    def redo(self):
        self.canvas.set_image(self.after.copy())


# klasa kanwy
class Canvas(QWidget):  

    # pipeta - współrzędne piksela i jego kolor (x, y, R, G, B)
    color_picked = Signal(int, int, int, int, int)

    def __init__(self, parent=None):
        super().__init__(parent)

        self.image = QImage()
        self.undo_stack = QUndoStack(self)

        # aktualnie wybrane narzędzie
        self.tool = "pencil"

        # parametry rysowania
        self.pen_color = QColor("black")
        self.pen_width = 3
        self.brush_color = QColor("white")

        # punkty rysowania
        self.start_point = QPointF()
        self.last_point = QPointF()
        self.current_point = QPointF()

        self.drawing = False
        self.before_image = QImage()

        self.setMinimumSize(1, 1)
        self.setMouseTracking(True)


    def set_image(self, image):     # ustawia obraz na kanwie
        self.image = image.copy()
        self.update()


    def commit_change(self, before, description="Zmiana obrazu"):   # zapis zmiany do historii
        if before.isNull() or self.image.isNull():
            return

        self.undo_stack.push(
            ChangeImage(self, before, self.image.copy(), description)
        )


    def get_image_rect(self):   # wielkość wyświetlanego obszaru roboczego

        if self.image.isNull():
            return QRectF()

        scale = min(
            self.width() / self.image.width(),
            self.height() / self.image.height()
        )

        display_width = self.image.width() * scale
        display_height = self.image.height() * scale

        x = (self.width() - display_width) / 2
        y = (self.height() - display_height) / 2

        return QRectF(
            x, y,
            display_width,
            display_height
        )


    def widget_to_image(self, point):   # skalowanie widgetu do obrazu

        rect = self.get_image_rect()

        if rect.isEmpty() or self.image.isNull():
            return QPointF()

        scale_x = self.image.width() / rect.width()
        scale_y = self.image.height() / rect.height()

        return QPointF(
            (point.x() - rect.left()) * scale_x,
            (point.y() - rect.top()) * scale_y
        )


    def paintEvent(self, event):    # wyświetla obraz i podgląd aktualnie rysowanej figury

        painter = QPainter(self)

        painter.fillRect(self.rect(), QColor(200, 200, 200))

        # obliczenie obszaru roboczego 
        rect = self.get_image_rect()

        # wyświetlenie przeskalowanego obrazu
        painter.fillRect(rect, Qt.GlobalColor.white)
        painter.drawImage(rect, self.image)

        # podgląd figury przed zatwierdzeniem
        if self.drawing and self.tool in ("line", "rectangle", "ellipse"):
            painter.save()

            # przejście do współrzędnych obrazu
            painter.translate(rect.topLeft())

            painter.scale(
                rect.width() / self.image.width(),
                rect.height() / self.image.height()
            )

            pen = QPen(self.pen_color, self.pen_width)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)

            painter.setPen(pen)

            painter.setBrush(
                QBrush(self.brush_color)
                if self.tool in ("rectangle", "ellipse")
                else Qt.BrushStyle.NoBrush
            )

            if self.tool == "line":
                painter.drawLine(
                    self.start_point,
                    self.current_point
                )

            elif self.tool == "rectangle":
                painter.drawRect(
                    QRectF(
                        self.start_point,
                        self.current_point
                    ).normalized()
                )

            elif self.tool == "ellipse":
                painter.drawEllipse(
                    QRectF(
                        self.start_point,
                        self.current_point
                    ).normalized()
                )

            painter.restore()

        painter.end()


    def mousePressEvent(self, event):   # start rysowania po naciśnięciu

        # wraca kiedy: nie było naciśnięcia/ kursor poza kanwą
        if event.button() != Qt.MouseButton.LeftButton:
            return
        if not self.get_image_rect().contains(event.position()):
            return

        point = self.widget_to_image(event.position())

        # pipeta - odczyt koloru piksela bez rysowania/zmiany obrazu
        if self.tool == "picker":
            x = max(0, min(int(point.x()), self.image.width() - 1))
            y = max(0, min(int(point.y()), self.image.height() - 1))
            r, g, b = get_pixel_rgb(self.image, x, y)
            self.color_picked.emit(x, y, r, g, b)
            return

        self.start_point = point
        self.last_point = point
        self.current_point = point

        self.before_image = self.image.copy()

        if self.tool == "fill":
            self.fill_with_color(
                int(point.x()),
                int(point.y()),
                self.brush_color
            )
            self.commit_change(self.before_image, "Wypełnienie obszaru")
            self.before_image = QImage()
            self.update()
            return

        self.drawing = True

        # rysowanie pojedynczego punktu
        if self.tool in ("pencil", "eraser"):
            self.draw_on_image(point, point)

        self.update()


    def mouseMoveEvent(self, event):    # obsługa przeciągania myszy

        # wraca kiedy: nie rysuje/ nie było naciśnięcia
        if not self.drawing:
            return
        if event.buttons() != Qt.MouseButton.LeftButton:
            return

        point = self.widget_to_image(event.position())

        # ograniczenie rysowania do granic obrazu
        point.setX(max(0, min(point.x(), self.image.width() - 1)))
        point.setY(max(0, min(point.y(), self.image.height() - 1)))

        self.current_point = point

        if self.tool in ("pencil", "eraser"):
            self.draw_on_image(self.last_point, point)
            self.last_point = point

        self.update()


    def mouseReleaseEvent(self, event): # zatwierdzenie rysowanej figury

        # wraca kiedy: nie było naciśnięcia/ nie rysuje
        if event.button() != Qt.MouseButton.LeftButton:
            return
        if not self.drawing:
            return

        point = self.widget_to_image(event.position())

        point.setX(max(0, min(point.x(), self.image.width() - 1)))
        point.setY(max(0, min(point.y(), self.image.height() - 1)))

        self.current_point = point

        if self.tool in ("line", "rectangle", "ellipse"):
            painter = QPainter(self.image)
            

            pen = QPen(self.pen_color, self.pen_width)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)

            painter.setPen(pen)
            painter.setBrush(
                QBrush(self.brush_color)
                if self.tool in ("rectangle", "ellipse")
                else Qt.BrushStyle.NoBrush
            )

            if self.tool == "line":
                painter.drawLine(
                    self.start_point,
                    self.current_point
                )

            elif self.tool == "rectangle":
                painter.drawRect(
                    QRectF(
                        self.start_point,
                        self.current_point
                    ).normalized()
                )

            elif self.tool == "ellipse":
                painter.drawEllipse(
                    QRectF(
                        self.start_point,
                        self.current_point
                    ).normalized()
                )

            painter.end()

        self.drawing = False

        if self.tool in ("pencil", "eraser", "line", "rectangle", "ellipse"):
            self.commit_change(self.before_image, "Rysowanie")

        self.before_image = QImage()
        self.update()


    # rysowanie na rzeczywistym obrazie
    
    def draw_on_image(self, start, end):    
        
        painter = QPainter(self.image)
        
        color = (QColor("white") if self.tool == "eraser" else self.pen_color)

        pen = QPen(color, self.pen_width)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)

        painter.setPen(pen)
        painter.drawLine(start, end)
        painter.end()


    # wypełnianie obszaru kolorem

    def fill_with_color(self, x, y, new_color): 

        old_color = self.image.pixelColor(x, y)

        if old_color == new_color:
            return

        width = self.image.width()
        height = self.image.height()

        queue = deque([(x, y)]) # piksele do sprawdzenia
        visited = set() # odwiedzone piksele

        while queue:
            px, py = queue.popleft()

            if (px, py) in visited: 
                # już odwiedzony
                continue

            if not (0 <= px < width and 0 <= py < height): 
                # poza granicą obrazu
                continue

            if self.image.pixelColor(px, py) != old_color: 
                # poza obszarem do wypełnienia
                continue

            visited.add((px, py))
            self.image.setPixelColor(px, py, new_color)

            queue.append((px + 1, py))
            queue.append((px - 1, py))
            queue.append((px, py + 1))
            queue.append((px, py - 1))


# okno główne aplikacji

class MainWindow(QMainWindow):

    def __init__(self):     # konstruktor klasy
        
        super().__init__()  # wywołuje konstruktor klasy nadrzędnej (QMainWindow)

        self.setWindowTitle("PaintInator ^TM")
        self.resize(1000, 800)


        # kanwa (własna klasa)
        self.canvas = Canvas()

        # przewijanie
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidget(self.canvas)
        self.scroll_area.setWidgetResizable(True) 
        self.scroll_area.setAlignment(Qt.AlignmentFlag.AlignCenter)
        

        # układ ustawień

        settings_layout = QHBoxLayout() # układ poziomy

        self.width_input = QSpinBox()
        self.width_input.setRange(1, 5000)
        self.width_input.setValue(800)  # domyślna szerokość
        settings_layout.addWidget(QLabel("Szerokość:"))
        settings_layout.addWidget(self.width_input)

        self.height_input = QSpinBox()
        self.height_input.setRange(1, 5000)
        self.height_input.setValue(600)  # domyślna wysokość
        settings_layout.addWidget(QLabel("Wysokość:"))
        settings_layout.addWidget(self.height_input)

        self.create_canva_button = QPushButton("Nowa kanwa")
        self.create_canva_button.clicked.connect(self.create_canvas)
        settings_layout.addWidget(self.create_canva_button)

        self.clear_button = QPushButton("Wyczyść kanwę")
        self.clear_button.clicked.connect(self.clear_canvas)
        settings_layout.addWidget(self.clear_button)

        self.import_picture_button = QPushButton("Wczytaj/Importuj")
        self.import_picture_button.clicked.connect(self.import_image)
        settings_layout.addWidget(self.import_picture_button)

        self.undo_button = QPushButton("Cofnij")
        self.undo_button.clicked.connect(self.canvas.undo_stack.undo)
        settings_layout.addWidget(self.undo_button)

        self.redo_button = QPushButton("Ponów")
        self.redo_button.clicked.connect(self.canvas.undo_stack.redo)
        settings_layout.addWidget(self.redo_button)

        self.save_button = QPushButton("Zapisz/Eksportuj")
        self.save_button.clicked.connect(self.export_image)
        settings_layout.addWidget(self.save_button)


        # układ narzędzi
        
        tools_layout = QHBoxLayout() # układ poziomy

        self.tool_group = QButtonGroup(self)
        self.tool_group.setExclusive(True) # tylko jedno narzędzie może być aktywne

        tools = [
            ("Ołówek", "pencil"),
            ("Gumka", "eraser"),
            ("Linia", "line"),
            ("Prostokąt", "rectangle"),
            ("Elipsa", "ellipse"),
            ("Narzędzie wypełnienia", "fill"),
            ("Pipeta", "picker"),
        ]

        for label, tool_name in tools:
            button = QPushButton(label)
            button.setCheckable(True)

            self.tool_group.addButton(button)
            tools_layout.addWidget(button)

            # przekazanie nazwy narzędzia do kanwy
            button.clicked.connect(
                lambda checked=False, name=tool_name:
                self.select_tool(name)
            )

            if tool_name == "pencil":
                button.setChecked(True)

   
        # grubość linii

        tools_layout.addWidget(QLabel("Grubość linii:"))

        self.width_pen_input = QSpinBox()
        self.width_pen_input.setRange(1, 50)
        self.width_pen_input.setValue(3)

        self.width_pen_input.valueChanged.connect(
            self.change_pen_width
        )

        tools_layout.addWidget(self.width_pen_input)


        # kolor

        self.color_button = QPushButton("Kolor obrysu")
        self.color_button.clicked.connect(self.choose_color)

        tools_layout.addWidget(self.color_button)

        self.inside_color_button = QPushButton("Kolor wypełnienia")
        self.inside_color_button.clicked.connect(self.choose_brush_color)

        tools_layout.addWidget(self.inside_color_button)
        

        # układ całościowy (ustawienia + narzędzia + kanwa)
        
        main_layout = QVBoxLayout() # układ pionowy

        main_layout.addLayout(settings_layout)
        main_layout.addLayout(tools_layout)

        # kanwa po lewej, panel kolorów i operacji po prawej
        content_layout = QHBoxLayout()
        content_layout.addWidget(self.scroll_area, 1)
        content_layout.addWidget(self.create_side_panel())

        main_layout.addLayout(content_layout, 1)

        central_widget = QWidget()
        central_widget.setLayout(main_layout)

        self.setCentralWidget(central_widget)

        self.create_canvas()  # tworzenie kanwy przy starcie aplikacji


    # Zadanie 3: panel boczny - panel kolorów, operacje na całym obrazie
    
    def create_side_panel(self):

        # panel kolorów (RGB, CMYK, HSV)
        self.color_panel = ColorPanel()
        self.color_panel.colorChanged.connect(self.set_pen_color_from_panel)

        # pipeta wysyła kolor piksela do panelu
        self.canvas.color_picked.connect(self.on_color_picked)

        # operacje na obrazie
        operations_box = QGroupBox("Operacje na obrazie")
        operations_layout = QVBoxLayout(operations_box)

        adjust_button = QPushButton("Jasność / Kontrast / Negatyw / Gamma / Progowanie")
        adjust_button.clicked.connect(self.show_image_adjustments)
        operations_layout.addWidget(adjust_button)

        filter_button = QPushButton("Filtry")
        filter_button.clicked.connect(self.show_filters)
        operations_layout.addWidget(filter_button)

        compare_button = QPushButton("Skale szarości - Średnia vs Wagi")
        compare_button.clicked.connect(self.show_grayscale_comparison)
        operations_layout.addWidget(compare_button)

        histogram_button = QPushButton("Histogramy i normalizacja")
        histogram_button.clicked.connect(self.show_histogram)
        operations_layout.addWidget(histogram_button)

        bezier_button = QPushButton("Krzywe Beziera")
        bezier_button.clicked.connect(self.show_bezier_dialog)
        operations_layout.addWidget(bezier_button)

        transform_button = QPushButton("Przekształcenia geometryczne")
        transform_button.clicked.connect(self.show_transform_dialog)
        operations_layout.addWidget(transform_button)

        # podgląd kanałów
        operations_layout.addWidget(QLabel("Podgląd kanału:"))

        self.channel_color_box = QCheckBox("W kolorze kanału")
        operations_layout.addWidget(self.channel_color_box)

        channels_layout = QHBoxLayout()

        red_button = QPushButton("Kanał R")
        red_button.clicked.connect(self.show_channel_r)
        channels_layout.addWidget(red_button)

        green_button = QPushButton("Kanał G")
        green_button.clicked.connect(self.show_channel_g)
        channels_layout.addWidget(green_button)

        blue_button = QPushButton("Kanał B")
        blue_button.clicked.connect(self.show_channel_b)
        channels_layout.addWidget(blue_button)

        operations_layout.addLayout(channels_layout)

        # wszystko w jednej przewijanej kolumnie po prawej
        side_widget = QWidget()
        side_layout = QVBoxLayout(side_widget)
        side_layout.addWidget(self.color_panel)
        side_layout.addWidget(operations_box)
        side_layout.addStretch(1)

        side_scroll = QScrollArea()
        side_scroll.setWidget(side_widget)
        side_scroll.setWidgetResizable(True)
        side_scroll.setFixedWidth(340)
        side_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        return side_scroll


    # kolor z panelu kolorów staje się kolorem ołówka
    def set_pen_color_from_panel(self, r, g, b):
        color = QColor(r, g, b)
        self.canvas.pen_color = color

        # podgląd aktualnego koloru na przycisku
        text_color = "white"
        if r + g + b > 380:     # jasny kolor -> czarny napis
            text_color = "black"
        self.color_button.setStyleSheet(
            f"background-color: {color.name()}; color: {text_color};")


    # pipeta - kliknięty piksel trafia do panelu kolorów (wszystkie modele)
    def on_color_picked(self, x, y, r, g, b):
        self.color_panel.set_rgb(r, g, b)
        self.statusBar().showMessage(
            f"Pipeta: piksel ({x}, {y}) -> RGB({r}, {g}, {b})"
        )


    # zapis wyniku operacji na obrazie (można cofnąć)
    def update_image(self, before, after, description):
        self.canvas.set_image(after)
        self.canvas.commit_change(before, description)
        self.statusBar().showMessage(description)


    def gray_weighted(self):
        if self.canvas.image.isNull():
            return

        before = self.canvas.image.copy()
        after = to_grayscale_weighted(before)
        self.update_image(before, after, "Skala szarości (wagi)")


    def gray_average(self):
        if self.canvas.image.isNull():
            return

        before = self.canvas.image.copy()
        after = to_grayscale_average(before)
        self.update_image(before, after, "Skala szarości (średnia)")


    def show_channel(self, channel):
        if self.canvas.image.isNull():
            return

        before = self.canvas.image.copy()
        after = channel_image(before, channel, self.channel_color_box.isChecked())
        self.update_image(before, after, "Podgląd kanału " + channel)


    def show_channel_r(self):
        self.show_channel("R")

    def show_channel_g(self):
        self.show_channel("G")

    def show_channel_b(self):
        self.show_channel("B")


    def show_image_adjustments(self):
        if self.canvas.image.isNull():
            return

        before = self.canvas.image.copy()

        dialog = ImageAdjustDialog(before, self)    # dialog dostaje kopię oryginału
        
        if dialog.exec():
            after = dialog.result_image
            if after is not None:
                self.update_image(before, after, "Korekcja obrazu")


    def show_grayscale_comparison(self):
        if self.canvas.image.isNull():
            return

        dialog = GrayscaleCompareDialog(self.canvas.image, self)
        dialog.exec()

        if dialog.choice == "weighted":
            self.gray_weighted()
        elif dialog.choice == "average":
            self.gray_average()


    # Zadanie 5 - filtry
    def show_filters(self):
        if self.canvas.image.isNull():
            return

        before = self.canvas.image.copy()

        dialog = FilterDialog(before, self)

        if dialog.exec():
            after = dialog.result_image
            if after is not None:
                filter_name = dialog.filter_box.currentText()
                self.update_image(before, after, "Zastosowano filtr: " + filter_name)


    # Zadanie 6 - histogramy i binaryzacja 
    def show_histogram(self):
        if self.canvas.image.isNull():
            return

        before = self.canvas.image.copy()

        dialog = HistogramDialog(before, self)

        if dialog.exec():
            after = dialog.result_image

            if after is not None:
                self.update_image(before, after, "Operacja histogramowa") 


    # Zadanie 7 - krzywa Beziera
    def show_bezier_dialog(self):
        if self.canvas.image.isNull():
            return

        before = self.canvas.image.copy()

        dialog = BezierDialog(before, self.canvas.pen_color, 
                              self.canvas.pen_width, self)

        if dialog.exec():
            after = dialog.result_image

            if after is not None:
                self.update_image(before, after, "Krzywa Beziera" )


    # Zadanie 8 - przekształcenia geometryczne
    def show_transform_dialog(self):
        dialog = TransformDialog(self)
        dialog.exec()

 
    # tworzenie kanwy
    def create_canvas(self):
        width = self.width_input.value()
        height = self.height_input.value()

        image = QImage(width, height, QImage.Format.Format_RGB32) 

        image.fill(Qt.GlobalColor.white) # wypełnienie białym tłem

        if self.canvas.image.isNull():
            self.canvas.set_image(image)
        else:
            before = self.canvas.image.copy()
            self.canvas.set_image(image)
            self.canvas.commit_change(before, "Nowa kanwa")


    # czyszczenie kanwy
    def clear_canvas(self):
        if self.canvas.image.isNull():
            return

        before = self.canvas.image.copy()
        self.canvas.image.fill(Qt.GlobalColor.white)
        self.canvas.commit_change(before, "Wyczyszczenie kanwy")
        self.canvas.update()


    # zmiana grubości linii
    def change_pen_width(self, value):
        self.canvas.pen_width = value


    # wybór narzędzia
    def select_tool(self, tool_name):
        self.canvas.tool = tool_name
        self.canvas.update()
        print("Wybrane narzędzie:", self.canvas.tool)


    # wybór koloru obrysu
    def choose_color(self):
        color = QColorDialog.getColor(
            self.canvas.pen_color, self, "Wybierz kolor")

        if color.isValid():
            self.color_panel.set_rgb(color.red(), color.green(), color.blue())

            # podgląd aktualnego koloru
            self.color_button.setStyleSheet(
                f"background-color: {color.name()};" "color: white;")


    # wybór koloru wypełnienia figury
    def choose_brush_color(self):
        color = QColorDialog.getColor(
            self.canvas.brush_color, self, "Wybierz kolor wypełnienia")

        if color.isValid():
            self.canvas.brush_color = color

            self.inside_color_button.setStyleSheet(
                f"background-color: {color.name()};" "color: white;")




    # Zadanie 2 - import i export dostosowane do PPM

    def import_image(self):
        
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Wczytaj obraz",
            "",
            "Pliki (*.png *.jpg *.jpeg *.ppm)"
        )

        if not file_path:
            return

        try:
            with open(file_path, "rb") as file:
                signature = file.read(2)

            metadata = None

            if signature in (b"P3", b"P6"):
                image, metadata = import_ppm(file_path)
            else:
                image = QImage(file_path)

                if image.isNull():
                    raise ValueError(
                        "Nie można odczytać pliku. Format jest nieobsługiwany "
                        "albo plik jest uszkodzony."
                    )

                image = image.convertToFormat(QImage.Format.Format_RGB32)

            before = self.canvas.image.copy()
            self.canvas.set_image(image)

            if not before.isNull():
                self.canvas.commit_change(before, "Import obrazu")

            self.width_input.setValue(image.width())
            self.height_input.setValue(image.height())

            if metadata:
                info = (
                    f"PPM {metadata['type']}\n"
                    f"{metadata['width']} x {metadata['height']}\n"
                    f"maxval = {metadata['maxval']}"
                )
                self.statusBar().showMessage(info)
                QMessageBox.information(self, "Informacje o pliku PPM", info)
            else:
                self.statusBar().showMessage(
                    f"Wczytano obraz: {image.width()} x {image.height()}"
                )

        except (OSError, ValueError, MemoryError) as error:
            QMessageBox.critical(
                self,
                "Błąd wczytywania",
                f"Nie udało się wczytać obrazu:\n{error}"
            )


    def export_image(self):
        
        if self.canvas.image.isNull():
            QMessageBox.warning(
                self, "Brak obrazu", "Nie ma obrazu do zapisania"
            )
            return

        file_path, selected_filter = QFileDialog.getSaveFileName(
            self,
            "Zapisz obraz",
            "obraz.png",
            "PNG (*.png);;"
            "JPG (*.jpg *.jpeg);;"
            "PPM P3 - tekstowy (*.ppm);;"
            "PPM P6 - binarny (*.ppm)"
        )

        if not file_path:
            return

        try:
            if selected_filter.startswith("PPM P3"):
                if not file_path.lower().endswith((".ppm", ".pnm")):
                    file_path += ".ppm"

                export_ppm(file_path, self.canvas.image, "P3")
                self.statusBar().showMessage("Zapisano obraz PPM P3")

            elif selected_filter.startswith("PPM P6"):
                if not file_path.lower().endswith((".ppm", ".pnm")):
                    file_path += ".ppm"

                export_ppm(file_path, self.canvas.image, "P6")
                self.statusBar().showMessage("Zapisano obraz PPM P6")

            elif selected_filter.startswith("PNG"):
                if not file_path.lower().endswith(".png"):
                    file_path += ".png"

                if not self.canvas.image.save(file_path, "PNG"):
                    raise OSError("Nie udało się zapisać pliku PNG.")

                self.statusBar().showMessage("Zapisano obraz PNG")

            else:
                if not file_path.lower().endswith((".jpg", ".jpeg")):
                    file_path += ".jpg"

                if not self.canvas.image.save(file_path, "JPG"):
                    raise OSError("Nie udało się zapisać pliku JPG.")

                self.statusBar().showMessage("Zapisano obraz JPG")

            QMessageBox.information(
                self, "Zapis zakończony",
                f"Obraz zapisano do pliku:\n{file_path}"
            )
            
        except (OSError, ValueError, MemoryError) as error:
            QMessageBox.critical(
                self,
                "Błąd zapisu",
                f"Nie udało się zapisać obrazu:\n{error}"
            )


    # koniec Zadania 2




# PROGRAM

if __name__ == "__main__":
    app = QApplication(sys.argv)    # app instance

    window = MainWindow()
    window.show()

    sys.exit(app.exec())



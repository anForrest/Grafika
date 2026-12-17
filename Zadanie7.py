from PySide6.QtCore import Qt, QPointF

from PySide6.QtGui import QColor, QImage, QPainter, QPen

from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)


# ZADANIE 7 - Krzywa Beziera 



# kanwa edytora (punkty przechowywane we współrzędnych obrazu)
class BezierCanvas(QWidget):

    def __init__(self, image, parent=None):
        super().__init__(parent)
        self.image = image.copy() if image is not None else QImage()
        self.points = []
        self.show_polygon = True
        self.segments = 50
        self.selected_point = -1
        self.setMinimumSize(500, 350)
        self.setMouseTracking(True)

    def image_rect(self):
        if self.image.isNull():
            return self.rect()
        scaled = self.image.size()
        scaled.scale(self.size(), Qt.KeepAspectRatio)
        x = (self.width() - scaled.width()) / 2
        y = (self.height() - scaled.height()) / 2
        return scaled, x, y

    def widget_to_image(self, position):
        if self.image.isNull():
            return QPointF(position.x(), position.y())

        scaled, left, top = self.image_rect()
        if scaled.width() == 0 or scaled.height() == 0:
            return QPointF()

        x = (position.x() - left) * self.image.width() / scaled.width()
        y = (position.y() - top) * self.image.height() / scaled.height()
        x = max(0.0, min(float(self.image.width() - 1), x))
        y = max(0.0, min(float(self.image.height() - 1), y))
        return QPointF(x, y)

    def image_to_widget(self, point):
        if self.image.isNull():
            return QPointF(point.x(), point.y())

        scaled, left, top = self.image_rect()
        return QPointF(
            left + point.x() * scaled.width() / self.image.width(),
            top + point.y() * scaled.height() / self.image.height(),
        )


    # algorytm de Casteljau
    # oblicza współrzędne jednego punktu krzywej dla parametru t (zakres <0, 1>)
    def bezier_point(self, t): 
        
        point = [QPointF(p.x(), p.y()) for p in self.points] # tworzy kopię punktów kontrolnych

        while len(point) > 1:
            next_level = []
            for i in range(len(point) - 1):
                x = (1.0 - t) * point[i].x() + t * point[i + 1].x()
                y = (1.0 - t) * point[i].y() + t * point[i + 1].y()
                next_level.append(QPointF(x, y))
            point = next_level

        return point[0]

    # wyznaczenie punktów krzywej  - 0, 1 lub 2
    def curve_points(self):
        count = len(self.points)
        if count == 0:
            return []
        if count == 1:
            return [QPointF(self.points[0])]
        if self.segments <= 1:
            return [QPointF(self.points[0]), QPointF(self.points[-1])]

        # tworzy listę punktów krzywej dla kolejnych wartości parametru t
        return [ self.bezier_point(i / self.segments)  
                for i in range(self.segments + 1) ]

    # najbliższy punkt (do 10 pikseli) lub -1 jeśli brak
    def nearest_point(self, position, radius=10):
        best_index = -1
        best_distance = radius
        for i, point in enumerate(self.points):
            screen_point = self.image_to_widget(point)
            distance = ((screen_point.x() - position.x()) ** 2
                        + (screen_point.y() - position.y()) ** 2) ** 0.5
            if distance <= best_distance:
                best_distance = distance
                best_index = i
        return best_index


    def mousePressEvent(self, event):
        
        if event.button() == Qt.LeftButton:
            index = self.nearest_point(event.position())
            # zaznaczanie istniejącego punktu
            if index >= 0:
                self.selected_point = index
            # dodawanie nowego punktu do listy
            else:
                self.points.append(self.widget_to_image(event.position()))
                self.selected_point = len(self.points) - 1
            self.update()
            self.points_changed()
        
        # usuwanie punktu
        elif event.button() == Qt.RightButton:
            index = self.nearest_point(event.position(), radius=14)
            if index >= 0:
                self.points.pop(index)
                self.selected_point = -1
                self.update()
                self.points_changed()

    def mouseMoveEvent(self, event):
        if self.selected_point >= 0 and event.buttons() & Qt.LeftButton:
            self.points[self.selected_point] = self.widget_to_image(event.position())
            self.update()
            self.points_changed()

    def mouseReleaseEvent(self, event):
        # pozostawiamy zaznaczenie żeby delete usuwał wybrany punkt
        pass

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Delete and self.points:
            if 0 <= self.selected_point < len(self.points):
                self.points.pop(self.selected_point)
            else:
                self.points.pop()
            self.selected_point = -1
            self.update()
            self.points_changed()
        else:
            super().keyPressEvent(event)

    def points_changed(self):
        # nadpisywana przez okno dialogowe
        pass


    # wyświetlanie krzywej
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(225, 225, 225))

        if not self.image.isNull():
            scaled, left, top = self.image_rect()
            painter.drawImage(QPointF(left, top), self.image.scaled(
                scaled, Qt.IgnoreAspectRatio, Qt.SmoothTransformation
            ))

        # wielokąt kontrolny
        if self.show_polygon and len(self.points) >= 2:
            pen = QPen(QColor(200, 200, 200), 1, Qt.DashLine)
            painter.setPen(pen)
            for i in range(len(self.points) - 1):
                painter.drawLine(
                    self.image_to_widget(self.points[i]),
                    self.image_to_widget(self.points[i + 1]),
                )

        # łamana aproksymująca krzywą
        curve = self.curve_points()
        if len(curve) >= 2:
            painter.setPen(QPen(QColor(100, 100, 100), 2))
            for i in range(len(curve) - 1):
                painter.drawLine(
                    self.image_to_widget(curve[i]),
                    self.image_to_widget(curve[i + 1]),
                )
        elif len(curve) == 1:
            painter.setPen(QPen(QColor(100, 100, 100), 2))
            p = self.image_to_widget(curve[0])
            painter.drawEllipse(p, 2.5, 2.5)

        # punkty kontrolne
        painter.setPen(QPen(QColor(50, 50, 50), 1))
        painter.setBrush(QColor(200, 200, 200))
        for point in self.points:
            painter.drawEllipse(self.image_to_widget(point), 5, 5)



# edytor Beziera
class BezierDialog(QDialog):

    def __init__(self, image, color=QColor(0, 0, 0), line_width=2, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Krzywa Béziera")
        self.resize(850, 650)

        self.original_image = image.copy() if image is not None else QImage()
        self.result_image = self.original_image.copy()
        self.pen_color = QColor(color)
        self.line_width = max(1, int(line_width))

        self.canvas = BezierCanvas(self.original_image)
        self.canvas.points_changed = self.update_info

        self.polygon_checkbox = QCheckBox("Pokaż wielokąt kontrolny")
        self.polygon_checkbox.setChecked(True)
        self.polygon_checkbox.toggled.connect(self.set_polygon_visible)

        self.segment_label = QLabel("Liczba odcinków: 50")
        self.segment_slider = QSlider(Qt.Horizontal)
        self.segment_slider.setRange(1, 200)
        self.segment_slider.setValue(50)
        self.segment_slider.valueChanged.connect(self.set_segments)

        self.info_label = QLabel("Liczba punktów: 0, Stopień: brak")

        self.clear_button = QPushButton("Wyczyść")
        self.clear_button.clicked.connect(self.clear_points)
        self.save_button = QPushButton("Zapisz punkty")
        self.save_button.clicked.connect(self.save_points)
        self.load_button = QPushButton("Wczytaj punkty")
        self.load_button.clicked.connect(self.load_points)
        self.ok_button = QPushButton("Zatwierdź")
        self.ok_button.clicked.connect(self.commit_curve)
        self.cancel_button = QPushButton("Anuluj")
        self.cancel_button.clicked.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addWidget(self.canvas, 1)
        layout.addWidget(self.polygon_checkbox)
        layout.addWidget(self.segment_label)
        layout.addWidget(self.segment_slider)
        layout.addWidget(self.info_label)

        buttons = QHBoxLayout()
        for button in (
            self.clear_button, self.save_button, self.load_button,
            self.ok_button, self.cancel_button
        ):
            buttons.addWidget(button)
        layout.addLayout(buttons)

        self.canvas.setFocusPolicy(Qt.StrongFocus)
        self.canvas.setFocus()

    def update_info(self):
        count = len(self.canvas.points)
        degree = str(count - 1) if count else "brak"
        self.info_label.setText(
            f"Liczba punktów: {count}, Stopień: {degree}"
        )

    def set_polygon_visible(self, checked):
        self.canvas.show_polygon = checked
        self.canvas.update()

    def set_segments(self, value):
        self.canvas.segments = value
        self.segment_label.setText(f"Liczba odcinków: {value}")
        self.canvas.update()

    def clear_points(self):
        self.canvas.points.clear()
        self.canvas.selected_point = -1
        self.canvas.update()
        self.update_info()

    def save_points(self):
        path, _ = QFileDialog.getSaveFileName(self, "Zapisz punkty", "", "Pliki tekstowe (*.txt);;Wszystkie pliki (*)")
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as file:
                file.write(f"{len(self.canvas.points)}\n")
                for point in self.canvas.points:
                    file.write(f"{point.x():.6f} {point.y():.6f}\n")
        except OSError as error:
            QMessageBox.critical(self, "Błąd zapisu", str(error))

    def load_points(self):
        path, _ = QFileDialog.getOpenFileName(self, "Wczytaj punkty", "", "Pliki tekstowe (*.txt);;Wszystkie pliki (*)")
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as file:
                lines = [line.strip() for line in file if line.strip()]
            if not lines:
                raise ValueError("Plik jest pusty.")

            count = int(lines[0])
            if count < 0 or len(lines) - 1 != count:
                raise ValueError("Nieprawidłowa liczba punktów w pliku.") 

            # wczytywanie punktów
            points = []
            for line in lines[1:]:
                values = line.split()
                if len(values) != 2:
                    raise ValueError("Każdy punkt musi zawierać współrzędne x y.")
                x, y = map(float, values)
                if not (0 <= x < self.original_image.width()
                        and 0 <= y < self.original_image.height()):
                    raise ValueError("Punkt znajduje się poza obrazem.")
                points.append(QPointF(x, y))

            self.canvas.points = points
            self.canvas.selected_point = -1
            self.canvas.update()
            self.update_info()
        except (OSError, ValueError) as error:
            QMessageBox.critical(self, "Błąd odczytu", str(error))

    def commit_curve(self):

        result = self.original_image.copy()
        points = self.canvas.curve_points()

        if points:
            painter = QPainter(result)
            pen = QPen(self.pen_color)
            pen.setWidth(self.line_width)
            pen.setCapStyle(Qt.RoundCap)
            pen.setJoinStyle(Qt.RoundJoin)
            painter.setPen(pen)

            if len(points) == 1:
                painter.drawPoint(points[0])
            else:
                for i in range(len(points) - 1):
                    painter.drawLine(points[i], points[i + 1])

            painter.end()

        self.result_image = result
        self.canvas.points.clear()
        self.canvas.update()
        self.update_info()
        self.accept()

    def get_result_image(self):
        return self.result_image.copy()



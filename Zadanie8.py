import math

from PySide6.QtCore import Qt, QPointF

from PySide6.QtGui import QColor, QPainter, QPen, QBrush, QFont, QPolygonF

from PySide6.QtWidgets import (
    QCheckBox, 
    QComboBox, 
    QDialog, 
    QDoubleSpinBox,
    QFormLayout, 
    QGroupBox, 
    QHBoxLayout, 
    QLabel,
    QLayout,
    QListWidget, 
    QMessageBox, 
    QPushButton,
    QScrollArea, 
    QSlider,
    QSplitter, 
    QTableWidget, 
    QTableWidgetItem, 
    QTextEdit, 
    QVBoxLayout,
    QWidget, 
    QHeaderView
)




# ZADANIE 8 - Przekształcenia geometryczne


# macierz jednostkowa 3x3
def identity_matrix():
    return [
        [1.0, 0.0, 0.0],
        [0.0, 1.0, 0.0],
        [0.0, 0.0, 1.0],
    ]


# iloczyn dwóch macierzy 3x3 (a*b) 
def multiply_matrices(a, b):
    result = [[0.0 for _ in range(3)] for _ in range(3)]
    for row in range(3):
        for col in range(3):
            for k in range(3):
                result[row][col] += a[row][k] * b[k][col]
    return result


def translation_matrix(tx, ty):
    return [
        [1.0, 0.0, float(tx)],
        [0.0, 1.0, float(ty)],
        [0.0, 0.0, 1.0],
    ]


def scaling_matrix(sx, sy):
    return [
        [float(sx), 0.0, 0.0],
        [0.0, float(sy), 0.0],
        [0.0, 0.0, 1.0],
    ]


# dodatni kąt obraca przeciwnie do ruchu wskazówek zegara
def rotation_matrix(angle_degrees):
    angle = math.radians(float(angle_degrees))
    c = math.cos(angle)
    s = math.sin(angle)
    return [
        [c, -s, 0.0],
        [s,  c, 0.0],
        [0.0, 0.0, 1.0],
    ]


def reflection_x_matrix():
    return [
        [1.0, 0.0, 0.0],
        [0.0, -1.0, 0.0],
        [0.0, 0.0, 1.0],
    ]


def reflection_y_matrix():
    return [
        [-1.0, 0.0, 0.0],
        [0.0, 1.0, 0.0],
        [0.0, 0.0, 1.0],
    ]


# buduje macierz pojedynczej operacji z parametrów słownika
def matrix_for_operation(operation):
    kind = operation["type"]
    px = operation.get("px", 0.0) 
    py = operation.get("py", 0.0)

    if kind == "Przesunięcie":
        return translation_matrix(operation["tx"], operation["ty"])

    # T(p) * S * T(-p)
    if kind == "Skalowanie":
        return multiply_matrices(
            translation_matrix(px, py),
            multiply_matrices(
                scaling_matrix(operation["sx"], operation["sy"]),
                translation_matrix(-px, -py),
            ),
        )

    # T(p) * R * T(-p)
    if kind == "Obrót":
        return multiply_matrices(
            translation_matrix(px, py),
            multiply_matrices(
                rotation_matrix(operation["angle"]),
                translation_matrix(-px, -py),
            ),
        )

    if kind == "Odbicie względem osi X":
        return reflection_x_matrix()

    if kind == "Odbicie względem osi Y":
        return reflection_y_matrix()

    return identity_matrix()


# mnoży macierz 3x3 przez wektor kolumnowy punktu [x, y, 1]
def apply_matrix_to_point(matrix, point):
    x, y = point
    vector = [float(x), float(y), 1.0]
    result = [0.0, 0.0, 0.0]
    for row in range(3):
        for col in range(3):
            result[row] += matrix[row][col] * vector[col]
    if abs(result[2]) < 1e-12:
        return result[0], result[1]
    return result[0] / result[2], result[1] / result[2]


# tworzy macierz wypadkową na podstawie listy operacji
def combined_matrix(operations):
    result = identity_matrix()
    last_matrix = result
    for operation in operations:
        last_matrix = matrix_for_operation(operation)
        result = multiply_matrices(last_matrix, result)
    return result, last_matrix



# kanwa układu współrzędnych
class TransformCanvas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.original_points = [(0.0, 0.0), (4.0, 0.0), (2.0, 4.0)]
        self.result_points = list(self.original_points)
        self.reference_point = (0.0, 0.0)
        self.pick_reference = False
        self.draw_polygon = False
        self.setMinimumSize(520, 440)
        self.setMouseTracking(True)

    def set_geometry(self, original, result, reference):
        self.original_points = list(original)
        self.result_points = list(result)
        self.reference_point = reference
        self.update()

    # osobna funkcja konwersji - oś Y jest odwracana dla ekranu
    def world_to_screen(self, x, y):
        
        scale = min(self.width(), self.height()) / 22.0
        center_x = self.width() / 2.0
        center_y = self.height() / 2.0
        return QPointF(center_x + x * scale, center_y - y * scale)

    def screen_to_world(self, position):
        scale = min(self.width(), self.height()) / 22.0
        if scale == 0:
            return 0.0, 0.0
        x = (position.x() - self.width() / 2.0) / scale
        y = (self.height() / 2.0 - position.y()) / scale
        return x, y

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            point = self.screen_to_world(event.position())
            if self.pick_reference:
                self.reference_point = point
                self.pick_reference = False
                self.update()
                parent = self.parent()
                while parent is not None and not hasattr(parent, "reference_picked"):
                    parent = parent.parent()
                if parent is not None:
                    parent.reference_picked(point)
            elif self.draw_polygon:
                self.original_points.append(point)
                self.result_points = list(self.original_points)
                self.update()
                parent = self.parent()
                while parent is not None and not hasattr(parent, "vertices_changed"):
                    parent = parent.parent()
                if parent is not None:
                    parent.vertices_changed(self.original_points)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(250, 250, 250))
        painter.setRenderHint(QPainter.Antialiasing)

        scale = min(self.width(), self.height()) / 22.0
        cx, cy = self.width() / 2.0, self.height() / 2.0

        # siatka matematyczna
        painter.setPen(QPen(QColor(225, 225, 225), 1))
        step = max(1, int(scale))
        x = int(cx) % step
        while x < self.width():
            painter.drawLine(x, 0, x, self.height())
            x += step
        y = int(cy) % step
        while y < self.height():
            painter.drawLine(0, y, self.width(), y)
            y += step

        # osie i oznaczenia
        painter.setPen(QPen(QColor(50, 50, 50), 2))
        painter.drawLine(0, int(cy), self.width(), int(cy))
        painter.drawLine(int(cx), 0, int(cx), self.height())
        painter.drawLine(self.width() - 12, int(cy), self.width() - 20, int(cy) - 5)
        painter.drawLine(self.width() - 12, int(cy), self.width() - 20, int(cy) + 5)
        painter.drawLine(int(cx), 12, int(cx) - 5, 20)
        painter.drawLine(int(cx), 12, int(cx) + 5, 20)
        painter.setFont(QFont("Arial", 9))
        painter.drawText(self.width() - 24, int(cy) - 9, "X")
        painter.drawText(int(cx) + 8, 18, "Y")
        painter.drawText(int(cx) + 7, int(cy) + 16, "0")

        # numery na osiach
        painter.setPen(QPen(QColor(110, 110, 110), 1))
        for value in range(-10, 11):
            sx = self.world_to_screen(value, 0).x()
            sy = self.world_to_screen(0, value).y()
            painter.drawLine(int(sx), int(cy) - 3, int(sx), int(cy) + 3)
            painter.drawLine(int(cx) - 3, int(sy), int(cx) + 3, int(sy))
            if value and value % 2 == 0:
                painter.drawText(int(sx) - 7, int(cy) + 16, str(value))
                painter.drawText(int(cx) + 6, int(sy) + 4, str(value))

        self._draw_polygon(painter, self.original_points, QColor(200, 200, 200), "Oryginał")
        self._draw_polygon(painter, self.result_points, QColor(50, 100, 200), "Wynik")

        ref = self.world_to_screen(*self.reference_point)
        painter.setPen(QPen(QColor(200, 100, 50), 2))
        painter.setBrush(QBrush(QColor(255, 110, 90)))
        painter.drawEllipse(ref, 5, 5)
        painter.drawText(ref + QPointF(7, -7), "P")

        if self.pick_reference:
            painter.setPen(QPen(QColor(190, 50, 40), 1, Qt.DashLine))
            painter.drawText(12, 22, "Kliknij kanwę, aby wskazać punkt odniesienia")
        elif self.draw_polygon:
            painter.setPen(QPen(QColor(20, 120, 70), 1))
            painter.drawText(12, 22, "Klikaj, aby dodawać wierzchołki wielokąta")

    def _draw_polygon(self, painter, points, color, label):
        if not points:
            return
        screen_points = [self.world_to_screen(x, y) for x, y in points]
        painter.setPen(QPen(color, 2))
        painter.setBrush(QBrush(QColor(color.red(), color.green(), color.blue(), 35)))
        if len(screen_points) >= 3:
            painter.drawPolygon(QPolygonF(screen_points))
        elif len(screen_points) == 2:
            painter.drawLine(screen_points[0], screen_points[1])
        for index, point in enumerate(screen_points):
            painter.setBrush(QBrush(color))
            painter.drawEllipse(point, 4, 4)
            painter.drawText(point + QPointF(6, -6), str(index + 1))
        painter.drawText(12, self.height() - (12 if label == "Oryginał" else 28), label)



# okno dialogowe przekształceń
class TransformDialog(QDialog):
    OPERATION_TYPES = [
        "Przesunięcie",
        "Skalowanie",
        "Obrót",
        "Odbicie względem osi X",
        "Odbicie względem osi Y",
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Przekształcenia geometryczne 2D")
        self.resize(1100, 700)
        self.operations = []
        self.original_points = [(0.0, 0.0), (4.0, 0.0), (2.0, 4.0)]
        self.reference_point = (0.0, 0.0)

        self.canvas = TransformCanvas()
        self.canvas.setParent(self)

        self.shape_combo = QComboBox()
        self.shape_combo.addItems(["Trójkąt", "Prostokąt", "Własny wielokąt"])
        self.shape_combo.currentTextChanged.connect(self.choose_shape)

        self.vertices_edit = QTextEdit()
        self.vertices_edit.setMaximumHeight(75)
        self.vertices_edit.setPlainText("0 0\n4 0\n2 4")
        self.apply_vertices_button = QPushButton("Ustaw wierzchołki z tekstu")
        self.apply_vertices_button.clicked.connect(self.set_vertices_from_text)
        self.draw_vertices_button = QPushButton("Rysuj własny wielokąt klikaniem")
        self.draw_vertices_button.clicked.connect(self.start_polygon_drawing)

        self.reference_x = self._spin(-1000, 1000, self.reference_point[0])
        self.reference_y = self._spin(-1000, 1000, self.reference_point[1])
        self.pick_reference_button = QPushButton("Wskaż punkt myszą")
        self.pick_reference_button.clicked.connect(self.start_reference_pick)

        self.operation_combo = QComboBox()
        self.operation_combo.addItems(self.OPERATION_TYPES)
        self.operation_combo.currentTextChanged.connect(self.update_parameter_visibility)

        self.tx = self._spin(-1000, 1000, 2)
        self.ty = self._spin(-1000, 1000, 1)
        self.sx = self._spin(-10, 10, 1.5)
        self.sy = self._spin(-10, 10, 1.5)
        self.angle = self._spin(-3600, 3600, 45)
        self.parameter_widgets = {
            "tx": self.tx, "ty": self.ty, "sx": self.sx,
            "sy": self.sy, "angle": self.angle,
        }

        self.angle_slider = QSlider(Qt.Horizontal)
        self.angle_slider.setRange(-180, 180)
        self.angle_slider.setValue(45)
        self.angle_slider.valueChanged.connect(self.angle.setValue)
        self.angle.valueChanged.connect(self._sync_angle_slider)

        self.tx_slider = QSlider(Qt.Horizontal)
        self.tx_slider.setRange(-100, 100)
        self.tx_slider.setValue(2)
        self.tx_slider.valueChanged.connect(lambda v: self.tx.setValue(v / 10.0))
        self.tx.valueChanged.connect(lambda v: self.tx_slider.setValue(int(v * 10)))

        self.ty_slider = QSlider(Qt.Horizontal)
        self.ty_slider.setRange(-100, 100)
        self.ty_slider.setValue(1)
        self.ty_slider.valueChanged.connect(lambda v: self.ty.setValue(v / 10.0))
        self.ty.valueChanged.connect(lambda v: self.ty_slider.setValue(int(v * 10)))

        self.live_preview = QCheckBox("Podgląd bieżących parametrów (przed dodaniem)")
        self.live_preview.setChecked(False)
        self.live_preview.toggled.connect(self.update_preview)

        self.add_button = QPushButton("Dodaj przekształcenie")
        self.add_button.clicked.connect(self.add_operation)
        self.remove_button = QPushButton("Usuń zaznaczone")
        self.remove_button.clicked.connect(self.remove_operation)
        self.up_button = QPushButton("W górę")
        self.up_button.clicked.connect(lambda: self.move_operation(-1))
        self.down_button = QPushButton("W dół")
        self.down_button.clicked.connect(lambda: self.move_operation(1))
        self.undo_button = QPushButton("Cofnij")
        self.undo_button.clicked.connect(self.undo_operation)
        self.reset_button = QPushButton("Resetuj")
        self.reset_button.clicked.connect(self.reset_all)

        self.operation_list = QListWidget()
        self.operation_list.currentRowChanged.connect(self.update_preview)

        self.matrix_table = QTableWidget(3, 3)
        self.matrix_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.matrix_table.verticalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.matrix_table.setMaximumHeight(120)
        self.matrix_table.setEditTriggers(QTableWidget.NoEditTriggers)

        self.last_matrix_table = QTableWidget(3, 3)
        self.last_matrix_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.last_matrix_table.verticalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.last_matrix_table.setMaximumHeight(120)
        self.last_matrix_table.setEditTriggers(QTableWidget.NoEditTriggers)

        self.vertices_table = QTableWidget(0, 2)
        self.vertices_table.setHorizontalHeaderLabels(["Oryginał (X, Y)", "Wynik (X, Y)"])
        self.vertices_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.vertices_table.setMaximumHeight(120)

        self.status_label = QLabel()
        self.status_label.setWordWrap(True)

        self._build_layout()
        self.update_parameter_visibility()
        self.update_preview()

        # podgląd na żywo przy zmianie parametrów
        for widget in self.parameter_widgets.values():
            widget.valueChanged.connect(self.update_preview)
        self.reference_x.valueChanged.connect(self._reference_fields_changed)
        self.reference_y.valueChanged.connect(self._reference_fields_changed)

    @staticmethod
    def _spin(minimum, maximum, value):
        spin = QDoubleSpinBox()
        spin.setRange(minimum, maximum)
        spin.setDecimals(3)
        spin.setSingleStep(0.1)
        spin.setValue(value)
        return spin

    def _build_layout(self):
        main = QHBoxLayout(self)
        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(self.canvas)

        panel = QWidget()
        panel_layout = QVBoxLayout(panel)
        panel_layout.setSizeConstraint(QLayout.SetMinimumSize)

        shape_group = QGroupBox("Figura i wierzchołki")
        shape_layout = QVBoxLayout(shape_group)
        shape_layout.addWidget(self.shape_combo)
        shape_layout.addWidget(QLabel("Jeden wierzchołek w wierszu: x y"))
        shape_layout.addWidget(self.vertices_edit)
        shape_layout.addWidget(self.apply_vertices_button)
        shape_layout.addWidget(self.draw_vertices_button)
        panel_layout.addWidget(shape_group)

        ref_group = QGroupBox("Punkt odniesienia")
        ref_layout = QFormLayout(ref_group)
        ref_layout.addRow("X:", self.reference_x)
        ref_layout.addRow("Y:", self.reference_y)
        ref_layout.addRow(self.pick_reference_button)
        panel_layout.addWidget(ref_group)

        operation_group = QGroupBox("Parametry przekształcenia")
        operation_layout = QFormLayout(operation_group)
        operation_layout.addRow("Rodzaj:", self.operation_combo)
        operation_layout.addRow("tx:", self.tx)
        operation_layout.addRow("ty:", self.ty)
        operation_layout.addRow("Suwak tx:", self.tx_slider)
        operation_layout.addRow("Suwak ty:", self.ty_slider)
        operation_layout.addRow("sx:", self.sx)
        operation_layout.addRow("sy:", self.sy)
        operation_layout.addRow("Kąt alfa:", self.angle)
        operation_layout.addRow("Suwak kąta:", self.angle_slider)
        operation_layout.addRow(self.live_preview)
        operation_layout.addRow(self.add_button)
        panel_layout.addWidget(operation_group)

        sequence_group = QGroupBox("Sekwencja przekształceń (od góry)")
        sequence_layout = QVBoxLayout(sequence_group)
        sequence_layout.addWidget(self.operation_list)
        row = QHBoxLayout()
        for button in (self.remove_button, self.up_button, self.down_button):
            row.addWidget(button)
        sequence_layout.addLayout(row)
        row2 = QHBoxLayout()
        row2.addWidget(self.undo_button)
        row2.addWidget(self.reset_button)
        sequence_layout.addLayout(row2)
        panel_layout.addWidget(sequence_group, 1)

        panel_layout.addWidget(QLabel("Macierz wypadkowa 3x3:"))
        panel_layout.addWidget(self.matrix_table)
        panel_layout.addWidget(QLabel("Macierz aktualnego przekształcenia 3x3:"))
        panel_layout.addWidget(self.last_matrix_table)
        panel_layout.addWidget(QLabel("Współrzędne wierzchołków:"))
        panel_layout.addWidget(self.vertices_table)
        panel_layout.addWidget(self.status_label)

        # pasek przewijania obejmuje cały panel opcji po prawej stronie
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll_area.setWidget(panel)
        scroll_area.setMinimumWidth(350)

        splitter.addWidget(scroll_area)
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 1)
        main.addWidget(splitter)

    def choose_shape(self, shape):
        if shape == "Trójkąt":
            points = [(0.0, 0.0), (4.0, 0.0), (2.0, 4.0)]
        elif shape == "Prostokąt":
            points = [(0.0, 0.0), (4.0, 0.0), (4.0, 2.0), (0.0, 2.0)]
        else:
            points = []
        self.original_points = points
        self.vertices_edit.setPlainText("\n".join(f"{x:g} {y:g}" for x, y in points))
        self.reset_all()

    def set_vertices_from_text(self):
        points = []
        try:
            for line in self.vertices_edit.toPlainText().splitlines():
                line = line.strip()
                if not line:
                    continue
                values = line.replace(",", ".").split()
                if len(values) != 2:
                    raise ValueError("Każdy wiersz musi zawierać dokładnie x i y.")
                points.append((float(values[0]), float(values[1])))
            if len(points) < 2:
                raise ValueError("Wielokąt musi mieć co najmniej dwa wierzchołki.")
        except ValueError as error:
            QMessageBox.warning(self, "Niepoprawne współrzędne", str(error))
            return
        self.original_points = points
        self.shape_combo.blockSignals(True)
        self.shape_combo.setCurrentText("Własny wielokąt")
        self.shape_combo.blockSignals(False)
        self.reset_all()

    def start_polygon_drawing(self):
        self.original_points = []
        self.vertices_edit.clear()
        self.shape_combo.blockSignals(True)
        self.shape_combo.setCurrentText("Własny wielokąt")
        self.shape_combo.blockSignals(False)
        self.canvas.draw_polygon = True
        self.canvas.pick_reference = False
        self.canvas.update()

    def vertices_changed(self, points):
        self.original_points = list(points)
        self.vertices_edit.setPlainText("\n".join(f"{x:.3f} {y:.3f}" for x, y in points))
        self.update_preview()

    def start_reference_pick(self):
        self.canvas.pick_reference = True
        self.canvas.draw_polygon = False
        self.canvas.update()

    def reference_picked(self, point):
        self.reference_x.setValue(point[0])
        self.reference_y.setValue(point[1])

    def _reference_fields_changed(self):
        self.reference_point = (self.reference_x.value(), self.reference_y.value())
        self.update_preview()

    def _sync_angle_slider(self, value):
        self.angle_slider.blockSignals(True)
        self.angle_slider.setValue(max(-180, min(180, int(value))))
        self.angle_slider.blockSignals(False)

    def update_parameter_visibility(self):
        kind = self.operation_combo.currentText()
        self.tx.setEnabled(kind == "Przesunięcie")
        self.ty.setEnabled(kind == "Przesunięcie")
        self.tx_slider.setEnabled(kind == "Przesunięcie")
        self.ty_slider.setEnabled(kind == "Przesunięcie")
        self.sx.setEnabled(kind == "Skalowanie")
        self.sy.setEnabled(kind == "Skalowanie")
        self.angle.setEnabled(kind == "Obrót")
        self.angle_slider.setEnabled(kind == "Obrót")
        self.reference_x.setEnabled(kind in ("Skalowanie", "Obrót"))
        self.reference_y.setEnabled(kind in ("Skalowanie", "Obrót"))
        self.pick_reference_button.setEnabled(kind in ("Skalowanie", "Obrót"))

    def current_operation(self):
        kind = self.operation_combo.currentText()
        return {
            "type": kind,
            "tx": self.tx.value(),
            "ty": self.ty.value(),
            "sx": self.sx.value(),
            "sy": self.sy.value(),
            "angle": self.angle.value(),
            "px": self.reference_x.value(),
            "py": self.reference_y.value(),
        }

    def add_operation(self):
        operation = self.current_operation()
        self.operations.append(operation)
        self.live_preview.setChecked(False)
        self.operation_list.addItem(self._operation_description(operation))
        self.operation_list.setCurrentRow(len(self.operations) - 1)
        self.update_preview()

    @staticmethod
    def _operation_description(operation):
        kind = operation["type"]
        if kind == "Przesunięcie":
            return f"Przesunięcie ({operation['tx']:.2f}, {operation['ty']:.2f})"
        if kind == "Skalowanie":
            return (f"Skalowanie ({operation['sx']:.2f}, {operation['sy']:.2f}) "
                    f"wokół ({operation['px']:.2f}, {operation['py']:.2f})")
        if kind == "Obrót":
            return (f"Obrót {operation['angle']:.2f}° wokół "
                    f"({operation['px']:.2f}, {operation['py']:.2f})")
        return kind

    def remove_operation(self):
        index = self.operation_list.currentRow()
        if 0 <= index < len(self.operations):
            self.operations.pop(index)
            self.operation_list.takeItem(index)
            self.update_preview()

    def move_operation(self, direction):
        index = self.operation_list.currentRow()
        target = index + direction
        if 0 <= index < len(self.operations) and 0 <= target < len(self.operations):
            self.operations[index], self.operations[target] = (
                self.operations[target], self.operations[index]
            )
            item = self.operation_list.takeItem(index)
            self.operation_list.insertItem(target, item)
            self.operation_list.setCurrentRow(target)
            self.update_preview()

    def undo_operation(self):
        if self.operations:
            self.operations.pop()
            self.operation_list.takeItem(self.operation_list.count() - 1)
            self.update_preview()

    def reset_all(self):
        self.operations.clear()
        self.operation_list.clear()
        self.live_preview.setChecked(False)
        self.reference_point = (self.reference_x.value(), self.reference_y.value())
        self.update_preview()

    def update_preview(self, *args):
        preview_operations = list(self.operations)
        if self.live_preview.isChecked():
            preview_operations.append(self.current_operation())
        matrix, last_matrix = combined_matrix(preview_operations)
        result = [apply_matrix_to_point(matrix, point) for point in self.original_points]
        self.reference_point = (self.reference_x.value(), self.reference_y.value())
        self.canvas.set_geometry(self.original_points, result, self.reference_point)

        for row in range(3):
            for col in range(3):
                value = matrix[row][col]
                item = QTableWidgetItem(f"{value:.5f}")
                item.setTextAlignment(Qt.AlignCenter)
                self.matrix_table.setItem(row, col, item)

        for row in range(3):
            for col in range(3):
                value = last_matrix[row][col]
                item = QTableWidgetItem(f"{value:.5f}")
                item.setTextAlignment(Qt.AlignCenter)
                self.last_matrix_table.setItem(row, col, item)

        self.vertices_table.setRowCount(len(self.original_points))
        for index, (original, transformed) in enumerate(zip(self.original_points, result)):
            values = [
                f"({original[0]:.3f}, {original[1]:.3f})",
                f"({transformed[0]:.3f}, {transformed[1]:.3f})",
            ]
            for col, value in enumerate(values):
                self.vertices_table.setItem(index, col, QTableWidgetItem(value))

        self.status_label.setText(
            f"Liczba wierzchołków: {len(self.original_points)} \n"
            f"Przekształcenia w sekwencji: {len(self.operations)}\n"
            "Dodatni kąt alfa - obrót przeciwnie do ruchu wskazówek zegara"
        )



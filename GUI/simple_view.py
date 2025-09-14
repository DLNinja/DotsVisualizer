import sys
from PySide6.QtWidgets import (
    QApplication, QWidget, QPushButton, QGridLayout, QStackedLayout, QLabel,
    QVBoxLayout, QHBoxLayout, QSlider, QStackedWidget, QSizePolicy, QScrollArea
)
from PySide6.QtGui import QIcon, QPixmap, QFont, QImage, QPainter
from PySide6.QtCore import QSize, Qt
from eeg_view import EEGViewer

stimuli = [
    "butterfly", "banana", "chair", "table", "cooking pot", "helicopter",
    "pistol", "hatchet", "polar bear", "cow", "dog", "elephant", "fish",
    "giraffe", "horse", "rabbit", "deer", "hat", "shorts", "lamp", "fork",
    "glass", "bottle", "bike", "car", "electric guitar", "piano",
    "scissors", "purse", "umbrella"
]

class DotsExperiment(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Dots Experiment")
        self.setStyleSheet("background-color: black; color: white;")
        self.resize(1500, 750)

        self.stimulus_code = None
        self.stimulus_name = None
        self.stimulus_image = None

        self.stack = QStackedWidget()
        self.layout = QVBoxLayout()
        self.layout.addWidget(self.stack)
        self.setLayout(self.layout)

        self.create_stimuli_page()
        self.create_visibility_page()
        self.create_selection_page()   

    def create_stimuli_page(self):
        page = QWidget()
        outer_layout = QVBoxLayout()

        title = QLabel("Dots Experiment")
        title.setFont(QFont("Arial", 22, QFont.Weight.Bold))  # Qt6 uses QFont.Weight
        title.setStyleSheet("color: white; margin: 10px;")
        title.setAlignment(Qt.AlignCenter)
        outer_layout.addWidget(title)

        subtitle = QLabel("Please select one of the following stimuli")
        subtitle.setFont(QFont("Arial", 14))
        subtitle.setStyleSheet("color: white; margin-bottom: 20px;")
        subtitle.setAlignment(Qt.AlignCenter)
        outer_layout.addWidget(subtitle)

        # Scroll area for stimuli buttons
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll_content = QWidget()
        grid = QGridLayout()
        grid.setSpacing(15)

        for i, stim in enumerate(stimuli):
            button = QPushButton(stim)
            button.setStyleSheet(self.button_style())
            path = f"images/{stim}.png"
            pixmap = QPixmap(path)
            if not pixmap.isNull():
                button.setIcon(QIcon(pixmap))
                button.setIconSize(QSize(100, 100))
            button.clicked.connect(lambda checked, s=stim, code=i+1, b=button: self.on_stimulus_click(s, code, b))
            grid.addWidget(button, i // 5, i % 5)

        scroll_content.setLayout(grid)
        scroll.setWidget(scroll_content)
        scroll.setStyleSheet("""
            QScrollArea { border: none; }
            QScrollBar:vertical {
                width: 12px;
                background: #222;
                margin: 0px 0px 0px 0px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical {
                background: lightgreen;
                min-height: 20px;
                border-radius: 5px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        """)

        outer_layout.addWidget(scroll)
        page.setLayout(outer_layout)
        self.stack.addWidget(page)

    def create_visibility_page(self):
        page = QWidget()
        self.visibility_layout = QVBoxLayout()
        self.visibility_layout.setContentsMargins(20, 20, 20, 20)
        self.visibility_layout.setSpacing(15)

        self.vis_title = QLabel("Dots Experiment")
        self.vis_title.setFont(QFont("Arial", 22, QFont.Weight.Bold))
        self.vis_title.setStyleSheet("color: white; margin: 10px;")
        self.vis_title.setAlignment(Qt.AlignCenter)
        self.visibility_layout.addWidget(self.vis_title)

        self.vis_subtitle = QLabel("Please select the visibility level")
        self.vis_subtitle.setFont(QFont("Arial", 14))
        self.vis_subtitle.setStyleSheet("color: white; margin-bottom: 10px;")
        self.vis_subtitle.setAlignment(Qt.AlignCenter)
        self.visibility_layout.addWidget(self.vis_subtitle)

        # Image display
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setFixedSize(400, 300)
        self.visibility_layout.addWidget(self.image_label, alignment=Qt.AlignCenter)

        # GForce label
        self.gforce_label = QLabel("GForce: 0.30")
        self.gforce_label.setFont(QFont("Arial", 14))
        self.gforce_label.setStyleSheet("color: white; margin-top: 10px;")
        self.gforce_label.setAlignment(Qt.AlignCenter)
        self.visibility_layout.addWidget(self.gforce_label)

        # Slider
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setMinimum(0)
        self.slider.setMaximum(6)
        self.slider.setTickInterval(1)
        self.slider.setTickPosition(QSlider.TicksBelow)
        self.slider.valueChanged.connect(self.update_visibility)
        self.slider.setStyleSheet("""
            QSlider::groove:horizontal {
                border: 1px solid #999;
                height: 15px;
                background: #444;
                margin: 2px 0;
                border-radius: 7px;
            }
            QSlider::handle:horizontal {
                background: lightgreen;
                border: 1px solid #5c5c5c;
                width: 25px;
                margin: -5px 0;
                border-radius: 12px;
            }
            QSlider::sub-page:horizontal {
                background: lightgreen;
                border-radius: 7px;
            }
        """)
        self.slider.setFixedHeight(25)
        self.slider.setMaximumWidth(self.width() - 750)

        slider_layout = QHBoxLayout()
        slider_layout.setContentsMargins(20, 0, 20, 0)
        slider_layout.addWidget(self.slider)
        self.visibility_layout.addLayout(slider_layout)

        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(10)

        self.back_button = QPushButton("Back")
        self.back_button.setStyleSheet(self.back_button_style())
        self.back_button.setFixedSize(160, 50)
        self.back_button.clicked.connect(lambda: self.stack.setCurrentIndex(0))

        self.ok_button = QPushButton("OK")
        self.ok_button.setStyleSheet(self.ok_button_style())
        self.ok_button.setFixedSize(160, 50)
        self.ok_button.clicked.connect(self.on_ok)

        buttons_layout.addWidget(self.back_button, alignment=Qt.AlignCenter)
        buttons_layout.addWidget(self.ok_button, alignment=Qt.AlignCenter)

        self.visibility_layout.addStretch(1)
        self.visibility_layout.addLayout(buttons_layout)

        page.setLayout(self.visibility_layout)
        self.stack.addWidget(page)

    def create_selection_page(self):
        pass  

    def on_stimulus_click(self, stim_name, code, button):
        self.stimulus_code = code
        self.stimulus_name = stim_name
        print(f"Selected stimulus: {stim_name} (Code: {code})")

        path = f"images/{stim_name}.png"
        pixmap = QPixmap(path)
        if pixmap.isNull():
            print(f"Image for {stim_name} not found!")
        self.stimulus_image = pixmap.scaled(400, 300, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.image_label.setPixmap(self.stimulus_image)
        self.slider.setValue(6)
        self.gforce_label.setText(f"GForce: 0.30")
        self.stack.setCurrentIndex(1)

    def update_visibility(self, value):
        if self.stimulus_image is None:
            return
        alpha = int((value * 0.05 / 0.30) * 255)
        image = QImage(self.stimulus_image.size(), QImage.Format_ARGB32)
        image.fill(Qt.transparent)
        painter = QPainter(image)
        painter.setOpacity(alpha / 255)
        painter.drawPixmap(0, 0, self.stimulus_image)
        painter.end()
        self.image_label.setPixmap(QPixmap.fromImage(image))
        self.gforce_label.setText(f"GForce: {value * 0.05:.2f}")

    def on_ok(self):
        gforce = self.slider.value() * 0.05
        self.selected_gforce = gforce
        self.image_label.setText(f"Stimulus: {self.stimulus_name}\nGForce: {gforce:.2f}")
        self.stack.setCurrentIndex(2)

        s_id = stimuli.index(self.stimulus_name)+1
        self.eeg_window = EEGViewer(stimulus_id = s_id, stimulus_name=self.stimulus_name, g_constant=gforce)
        self.eeg_window.show()

    def button_style(self):
        return """
            QPushButton {
                background-color: black;
                color: white;
                border: 2px solid white;
                border-radius: 10px;
                padding: 10px;
            }
            QPushButton:hover {
                background-color: #222;
            }
        """

    def back_button_style(self):
        return """
            QPushButton {
                background-color: grey;
                color: white;
                border-radius: 12px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #555;
            }
        """

    def ok_button_style(self):
        return """
            QPushButton {
                background-color: lightgreen;
                color: white;
                border-radius: 12px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #66ff66;
            }
        """

# if __name__ == "__main__":
#     app = QApplication(sys.argv)
#     window = DotsExperiment()
#     window.show()
#     sys.exit(app.exec())

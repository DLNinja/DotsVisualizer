import sys
from PyQt5.QtWidgets import (
    QApplication, QWidget, QPushButton, QGridLayout, QStackedLayout, QLabel,
    QVBoxLayout, QHBoxLayout, QSlider, QStackedWidget, QSizePolicy, QScrollArea
)
from PyQt5.QtGui import QIcon, QPixmap, QFont, QImage, QPainter
from PyQt5.QtCore import QSize, Qt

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

    # ----------------- STIMULI PAGE -----------------
    def create_stimuli_page(self):
        page = QWidget()
        outer_layout = QVBoxLayout()

        title = QLabel("Dots Experiment")
        title.setFont(QFont("Arial", 22, QFont.Bold))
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

    # ----------------- VISIBILITY PAGE -----------------
    def create_visibility_page(self):
        page = QWidget()
        self.visibility_layout = QVBoxLayout()
        self.visibility_layout.setContentsMargins(20, 20, 20, 20)
        self.visibility_layout.setSpacing(15)

        self.vis_title = QLabel("Dots Experiment")
        self.vis_title.setFont(QFont("Arial", 22, QFont.Bold))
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

        # Slider (wider, almost full width)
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

        # Wrap in horizontal layout to make it stretch
        slider_layout = QHBoxLayout()
        slider_layout.setContentsMargins(20, 0, 20, 0)
        slider_layout.addWidget(self.slider)
        self.visibility_layout.addLayout(slider_layout)

        # Buttons layout (wider and closer)
        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(10)  # closer together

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

        # Push buttons toward bottom
        self.visibility_layout.addStretch(1)
        self.visibility_layout.addLayout(buttons_layout)

        page.setLayout(self.visibility_layout)
        self.stack.addWidget(page)

    def create_selection_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)

        # ----- TITLE -----
        title = QLabel("Dots Experiment")
        title.setFont(QFont("Arial", 22, QFont.Bold))
        title.setStyleSheet("color: white; margin: 10px;")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        # ----- CONTENT LAYOUT -----
        content_layout = QHBoxLayout()
        content_layout.setSpacing(20)

        # ----- LEFT SECTION -----
        left_layout = QVBoxLayout()

        self.info_label = QLabel("Stimulus: None\nGForce: None")
        self.info_label.setFont(QFont("Arial", 14))
        self.info_label.setStyleSheet("color: white; margin: 10px;")
        self.info_label.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        left_layout.addWidget(self.info_label)
        left_layout.addStretch(1)

        buttons_layout = QHBoxLayout()
        self.back2_button = QPushButton("Back")
        self.back2_button.setStyleSheet(self.back_button_style())
        self.back2_button.setFixedSize(160, 50)
        self.back2_button.clicked.connect(lambda: self.stack.setCurrentIndex(1))

        self.select_button = QPushButton("Select")
        self.select_button.setStyleSheet(self.ok_button_style())
        self.select_button.setFixedSize(160, 50)
        self.select_button.clicked.connect(self.on_select)

        buttons_layout.addWidget(self.back2_button)
        buttons_layout.addWidget(self.select_button)
        left_layout.addLayout(buttons_layout)

        # ----- RIGHT SECTION -----
        right_layout = QVBoxLayout()

        brain_container = QWidget()
        self.brain_pixmap = QPixmap("images/brain.png").scaled(800, 800, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        brain_container.setFixedSize(self.brain_pixmap.size())

        self.brain_label = QLabel(brain_container)
        self.brain_label.setPixmap(self.brain_pixmap)
        self.brain_label.setGeometry(0, 0, self.brain_pixmap.width(), self.brain_pixmap.height())
        self.brain_label.setAlignment(Qt.AlignCenter)

        # Transparent overlay for electrodes
        overlay = QWidget(brain_container)
        overlay.setGeometry(0, 0, self.brain_pixmap.width(), self.brain_pixmap.height())
        overlay.setStyleSheet("background: transparent;")

        # ----- 128 ELECTRODES -----
        self.electrode_buttons = {}
        electrode_positions = {
            # ----- Group A (Bottom Arc) -----
            "A1": (384, 325), "A2": (72, 700), "A3": (94, 700), "A4": (116, 700),
            "A5": (138, 700), "A6": (160, 700), "A7": (182, 700), "A8": (204, 700),
            "A9": (226, 700), "A10": (248, 700), "A11": (270, 700), "A12": (292, 700),
            "A13": (314, 700), "A14": (336, 700), "A15": (358, 700), "A16": (380, 700),
            "A17": (402, 700), "A18": (424, 700), "A19": (446, 700), "A20": (468, 700),
            "A21": (490, 700), "A22": (512, 700), "A23": (534, 700), "A24": (556, 700),
            "A25": (578, 700), "A26": (600, 700), "A27": (622, 700), "A28": (644, 700),
            "A29": (666, 700), "A30": (688, 700), "A31": (710, 700), "A32": (732, 700),

            # ----- Group B (Left Arc) -----
            "B1": (50, 100), "B2": (50, 118), "B3": (50, 136), "B4": (50, 154),
            "B5": (50, 172), "B6": (50, 190), "B7": (50, 208), "B8": (50, 226),
            "B9": (50, 244), "B10": (50, 262), "B11": (50, 280), "B12": (50, 298),
            "B13": (50, 316), "B14": (50, 334), "B15": (50, 352), "B16": (50, 370),
            "B17": (50, 388), "B18": (50, 406), "B19": (50, 424), "B20": (50, 442),
            "B21": (50, 460), "B22": (50, 478), "B23": (50, 496), "B24": (50, 514),
            "B25": (50, 532), "B26": (50, 550), "B27": (50, 568), "B28": (50, 586),
            "B29": (50, 604), "B30": (50, 622), "B31": (50, 640), "B32": (50, 658),

            # ----- Group C (Top Arc) -----
            "C1": (405, 297), "C2": (430, 278), "C3": (475, 238), "C4": (497, 213),
            "C5": (536, 211), "C6": (565, 198), "C7": (590, 173), "C8": (535, 120),
            "C9": (226, 80), "C10": (248, 80), "C11": (270, 80), "C12": (292, 80),
            "C13": (314, 80), "C14": (336, 80), "C15": (358, 80), "C16": (380, 80),
            "C17": (402, 80), "C18": (424, 80), "C19": (446, 80), "C20": (468, 80),
            "C21": (490, 80), "C22": (512, 80), "C23": (534, 80), "C24": (556, 80),
            "C25": (578, 80), "C26": (600, 80), "C27": (622, 80), "C28": (644, 80),
            "C29": (666, 80), "C30": (688, 80), "C31": (710, 80), "C32": (732, 80),

            # ----- Group D (Right Arc) -----
            "D1": (363, 298), "D2": (750, 118), "D3": (750, 136), "D4": (750, 154),
            "D5": (750, 172), "D6": (750, 190), "D7": (750, 208), "D8": (750, 226),
            "D9": (750, 244), "D10": (750, 262), "D11": (750, 280), "D12": (750, 298),
            "D13": (750, 316), "D14": (750, 334), "D15": (750, 352), "D16": (750, 370),
            "D17": (750, 388), "D18": (750, 406), "D19": (750, 424), "D20": (750, 442),
            "D21": (750, 460), "D22": (750, 478), "D23": (750, 496), "D24": (750, 514),
            "D25": (750, 532), "D26": (750, 550), "D27": (750, 568), "D28": (750, 586),
            "D29": (750, 604), "D30": (750, 622), "D31": (750, 640), "D32": (750, 658),
        }

        # Create electrode buttons
        for name, (x, y) in electrode_positions.items():
            btn = QPushButton(name, overlay)
            btn.setFixedSize(28, 28)
            btn.move(x, y)
            btn.setStyleSheet("""
                QPushButton {
                    background-color: #333;
                    color: white;
                    border-radius: 14px;
                    border: 1px solid white;
                }
                QPushButton:hover {
                    background-color: lightgreen;
                }
            """)
            self.electrode_buttons[name] = btn

        right_layout.addWidget(brain_container, alignment=Qt.AlignCenter)

        # ----- COMBINE SECTIONS -----
        content_layout.addLayout(left_layout, 1)
        content_layout.addLayout(right_layout, 2)
        layout.addLayout(content_layout)

        # Add page to stack
        self.stack.addWidget(page)



    # ----------------- EVENT HANDLERS -----------------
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

    def on_select(self):
        print(f"Final selection -> Stimulus: {self.stimulus_name} (Code {self.stimulus_code}), "
            f"GForce: {self.selected_gforce:.2f}")
        # TODO: proceed to the next phase of your experiment


    def on_ok(self):
        print("OK button clicked")  # Debug print
        print(f"stimulus_name: {self.stimulus_name}")
        print(f"stimulus_code: {self.stimulus_code}")
        gforce = self.slider.value() * 0.05
        self.selected_gforce = gforce

        self.info_label.setText(
            f"Stimulus: {self.stimulus_name}\nGForce: {gforce:.2f}"
        )

        self.stack.setCurrentIndex(2)
        print("Switched to selection page")

    # ----------------- STYLES -----------------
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

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = DotsExperiment()
    window.show()
    sys.exit(app.exec_())

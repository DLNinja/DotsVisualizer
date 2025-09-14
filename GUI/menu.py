import sys
from PySide6.QtWidgets import (
    QApplication, QWidget, QPushButton, QGridLayout, QStackedLayout, QLabel,
    QVBoxLayout, QHBoxLayout, QSlider, QStackedWidget, QSizePolicy, QScrollArea
)
from PySide6.QtGui import QIcon, QPixmap, QFont, QImage, QPainter
from PySide6.QtCore import QSize, Qt
from simple_view import DotsExperiment
from erp_select_view import ERPSelectWindow

class MainMenu(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Main Menu")
        self.resize(400, 200)
        layout = QVBoxLayout()
        self.setLayout(layout)

        title = QLabel("Select Module")
        title.setAlignment(Qt.AlignCenter)
        title.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        layout.addWidget(title)

        btn_dots = QPushButton("Simple EEG View")
        btn_dots.clicked.connect(self.launch_dots)
        layout.addWidget(btn_dots)

        btn_other = QPushButton("ERPs")
        btn_other.clicked.connect(self.launch_erp)
        layout.addWidget(btn_other)

    def launch_dots(self):
        self.dots_window = DotsExperiment()
        self.dots_window.show()

    def launch_erp(self):
        self.erp_window = ERPSelectWindow()
        self.erp_window.show()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    main_menu = MainMenu()
    main_menu.show()
    sys.exit(app.exec())
import sys
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QPushButton, QLabel
)
from PySide6.QtGui import QFont
from PySide6.QtCore import Qt
from erp_single_view import ERPViewer
from erp_component_view import ERPComponentViewer
from erp_zones_view import ZoneERPViewer
from erp_response_view import ERPResponseWindow

class ERPSelectWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ERP Viewer - Select Option")
        self.resize(600, 400)
        self.setStyleSheet("background-color: black; color: white;")

        self.layout = QVBoxLayout()
        self.setLayout(self.layout)

        title = QLabel("Select ERP Option")
        title.setFont(QFont("Arial", 22, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignCenter)
        self.layout.addWidget(title)
        self.layout.addSpacing(20)

        self.button1 = QPushButton("View Single Electrode ERP")
        self.button1.clicked.connect(self.on_button1)
        self.layout.addWidget(self.button1)

        self.button2 = QPushButton("View ERP Components")
        self.button2.clicked.connect(self.on_button2)
        self.layout.addWidget(self.button2)

        self.button3 = QPushButton("View Average ERP by Zone")
        self.button3.clicked.connect(self.on_button3)
        self.layout.addWidget(self.button3)

        self.button4 = QPushButton("Response ERP")
        self.button4.clicked.connect(self.on_button4)
        self.layout.addWidget(self.button4)

        self.layout.addStretch(1)

        for btn in [self.button1, self.button2, self.button3, self.button4]:
            btn.setStyleSheet("""
                QPushButton {
                    background-color: grey;
                    color: white;
                    border-radius: 10px;
                    font-size: 16px;
                    padding: 10px;
                }
                QPushButton:hover {
                    background-color: #555;
                }
            """)

    def on_button1(self):
        self.single_erp = ERPViewer()
        self.single_erp.show()

    def on_button2(self):
        self.component_erp = ERPComponentViewer()
        self.component_erp.show()

    def on_button3(self):
        self.brain_zones_erp = ZoneERPViewer()
        self.brain_zones_erp.show()

    def on_button4(self):
        self.response_erp = ERPResponseWindow()
        self.response_erp.show()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ERPSelectWindow()
    window.show()
    sys.exit(app.exec())

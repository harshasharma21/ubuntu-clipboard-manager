import sys
from collections import deque
from PyQt6.QtWidgets import (QApplication, QMainWindow, QListWidget, 
                             QListWidgetItem, QVBoxLayout, QWidget, 
                             QLabel, QPushButton, QHBoxLayout, QSystemTrayIcon, QMenu)
from PyQt6.QtGui import QClipboard, QIcon, QPixmap, QAction
from PyQt6.QtCore import Qt, QSize, pyqtSignal, QObject
from pynput import keyboard
import threading

# --- Hotkey Listener Thread ---
class HotkeyWorker(QObject):
    show_signal = pyqtSignal()

    def run(self):
        # We use Alt+V because 'Win+V' is often locked by the OS in Linux
        # You can change this to match your preference
        with keyboard.GlobalHotKeys({'<alt>+v': self.on_activate}) as h:
            h.join()

    def on_activate(self):
        self.show_signal.emit()

# --- Main Application ---
class ClipboardManager(QMainWindow):
    def __init__(self):
        super().__init__()
        self.history = deque(maxlen=10)  # Stores last 10 items
        self.setup_ui()
        
        # Clipboard Setup
        self.clipboard = QApplication.clipboard()
        self.clipboard.dataChanged.connect(self.on_clipboard_change)
        
        # Block monitoring when we are pasting ourselves
        self.is_self_pasting = False

    def setup_ui(self):
        # Window Settings
        self.setWindowTitle("Clipboard History")
        self.setGeometry(100, 100, 400, 500)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setStyleSheet("background-color: #2b2b2b; border: 1px solid #444;")

        # Central Widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)

        # Header (Title + Close Button)
        header_layout = QHBoxLayout()
        title = QLabel("Clipboard History")
        title.setStyleSheet("color: white; font-weight: bold; font-size: 14px; border: none;")
        
        close_btn = QPushButton("✕")
        close_btn.setFixedSize(30, 30)
        close_btn.setStyleSheet("""
            QPushButton { color: white; background-color: transparent; border: none; font-size: 16px; }
            QPushButton:hover { background-color: #c42b1c; }
        """)
        close_btn.clicked.connect(self.hide_window)

        header_layout.addWidget(title)
        header_layout.addStretch()
        header_layout.addWidget(close_btn)
        layout.addLayout(header_layout)

        # List of items
        self.list_widget = QListWidget()
        self.list_widget.setStyleSheet("""
            QListWidget { background-color: #202020; border: none; color: white; }
            QListWidget::item { padding: 10px; border-bottom: 1px solid #333; }
            QListWidget::item:selected { background-color: #3e3e42; }
        """)
        self.list_widget.itemClicked.connect(self.on_item_clicked)
        layout.addWidget(self.list_widget)

    def on_clipboard_change(self):
        if self.is_self_pasting:
            return

        mime_data = self.clipboard.mimeData()
        
        # Check for Text
        if mime_data.hasText():
            text = mime_data.text().strip()
            if text and (not self.history or self.history[0]['data'] != text):
                self.history.appendleft({'type': 'text', 'data': text})
                self.refresh_list()
        
        # Check for Image
        elif mime_data.hasImage():
            image = self.clipboard.pixmap()
            if not self.history or self.history[0]['type'] != 'image': # Simple dedup
                self.history.appendleft({'type': 'image', 'data': image})
                self.refresh_list()

    def refresh_list(self):
        self.list_widget.clear()
        for item in self.history:
            list_item = QListWidgetItem()
            
            # Create a custom widget for the item
            widget = QWidget()
            w_layout = QVBoxLayout(widget)
            w_layout.setContentsMargins(5, 5, 5, 5)
            
            if item['type'] == 'text':
                lbl = QLabel(item['data'][:100] + "..." if len(item['data']) > 100 else item['data'])
                lbl.setStyleSheet("color: white; border: none;")
                lbl.setWordWrap(True)
                w_layout.addWidget(lbl)
                list_item.setSizeHint(QSize(350, 60))
            
            elif item['type'] == 'image':
                lbl = QLabel()
                # Scale image for thumbnail
                scaled_pixmap = item['data'].scaled(350, 150, Qt.AspectRatioMode.KeepAspectRatio)
                lbl.setPixmap(scaled_pixmap)
                lbl.setStyleSheet("border: none;")
                w_layout.addWidget(lbl)
                list_item.setSizeHint(QSize(350, 160))

            self.list_widget.addItem(list_item)
            self.list_widget.setItemWidget(list_item, widget)

    def on_item_clicked(self, item):
        # Find which item was clicked
        row = self.list_widget.row(item)
        data_item = self.history[row]

        self.is_self_pasting = True  # Prevent logging this action
        if data_item['type'] == 'text':
            self.clipboard.setText(data_item['data'])
        elif data_item['type'] == 'image':
            self.clipboard.setPixmap(data_item['data'])
        
        self.is_self_pasting = False
        self.hide_window()
        print("Item copied to clipboard!")

    def hide_window(self):
        self.hide()

    def show_window(self):
        # Move window to mouse position or center
        cursor_pos = self.cursor().pos()
        self.move(cursor_pos.x(), cursor_pos.y())
        self.show()
        self.raise_()
        self.activateWindow()

def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False) # Keep running when window closes

    manager = ClipboardManager()

    # System Tray Setup
    tray_icon = QSystemTrayIcon(QIcon.fromTheme("edit-paste"), app)
    menu = QMenu()
    action_show = QAction("Show History", app)
    action_show.triggered.connect(manager.show_window)
    action_quit = QAction("Quit", app)
    action_quit.triggered.connect(app.quit)
    menu.addAction(action_show)
    menu.addAction(action_quit)
    tray_icon.setContextMenu(menu)
    tray_icon.show()
    
    # Connect Tray Click
    tray_icon.activated.connect(lambda reason: manager.show_window() if reason == QSystemTrayIcon.ActivationReason.Trigger else None)

    # Hotkey Thread Setup
    worker = HotkeyWorker()
    worker_thread = threading.Thread(target=worker.run, daemon=True)
    worker.show_signal.connect(manager.show_window)
    worker_thread.start()

    sys.exit(app.exec())

if __name__ == "__main__":
    main()

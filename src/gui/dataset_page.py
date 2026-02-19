"""
dataset_page.py – Dataset manager: add/delete persons, manage images,
                  encode embeddings, thumbnail grid view.
"""

import os

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from src.database.db_manager import DatabaseManager
from src.recognition.encoder import encode_dataset
from src.utils.constants import DATASET_DIR, SUPPORTED_IMAGE_EXTENSIONS
from src.utils.file_utils import (
    copy_image_to_dataset,
    delete_image_file,
    delete_person_folder,
    list_image_files,
    list_persons,
)
from src.utils.image_utils import load_image_rgb, validate_face_count
from src.utils.logger import get_logger

log = get_logger(__name__)


class EncoderWorker(QThread):
    """Background worker to encode the dataset."""

    progress = Signal(int, int, str)  # current, total, message
    finished_encoding = Signal(int)  # number of new embeddings

    def __init__(self, db: DatabaseManager, force: bool = False, parent=None):
        super().__init__(parent)
        self.db = db
        self.force = force

    def run(self):
        count = encode_dataset(
            self.db,
            progress_callback=lambda cur, tot, msg: self.progress.emit(cur, tot, msg),
            force=self.force,
        )
        self.finished_encoding.emit(count)


class PersonCard(QFrame):
    """Thumbnail card for one person in the dataset grid."""

    delete_requested = Signal(str)
    re_encode_requested = Signal(str)
    view_requested = Signal(str)

    def __init__(self, name: str, image_count: int, thumb_path: str = "", parent=None):
        super().__init__(parent)
        self.person_name = name
        self.setObjectName("PersonCard")
        self.setFixedSize(180, 220)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(6)

        # Thumbnail
        thumb_label = QLabel()
        thumb_label.setFixedSize(120, 120)
        thumb_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        thumb_label.setStyleSheet(
            "background: #2a2a3a; border-radius: 8px;"
        )
        if thumb_path and os.path.isfile(thumb_path):
            pix = QPixmap(thumb_path).scaled(
                120, 120, Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            thumb_label.setPixmap(pix)
        else:
            thumb_label.setText("👤")
            thumb_label.setStyleSheet(
                thumb_label.styleSheet() + " font-size: 40px; color: #888;"
            )
        layout.addWidget(thumb_label, alignment=Qt.AlignmentFlag.AlignCenter)

        # Name
        name_lbl = QLabel(name)
        name_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name_lbl.setStyleSheet("font-weight: bold; font-size: 13px;")
        layout.addWidget(name_lbl)

        # Count
        count_lbl = QLabel(f"{image_count} image{'s' if image_count != 1 else ''}")
        count_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        count_lbl.setStyleSheet("color: #aaa; font-size: 11px;")
        layout.addWidget(count_lbl)

    def mouseDoubleClickEvent(self, event):
        self.view_requested.emit(self.person_name)

    def contextMenuEvent(self, event):
        from PySide6.QtWidgets import QMenu

        menu = QMenu(self)
        menu.setStyleSheet(
            "QMenu { background: #2a2a3a; color: #eee; border: 1px solid #444; }"
            "QMenu::item:selected { background: #3a7bd5; }"
        )
        delete_action = menu.addAction("🗑️  Delete Person")
        re_encode_action = menu.addAction("🔄  Re-encode")
        action = menu.exec(event.globalPos())
        if action == delete_action:
            self.delete_requested.emit(self.person_name)
        elif action == re_encode_action:
            self.re_encode_requested.emit(self.person_name)


class DatasetPage(QWidget):
    """Dataset management page."""

    dataset_changed = Signal()

    def __init__(self, db: DatabaseManager, parent=None):
        super().__init__(parent)
        self.db = db
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 24, 30, 24)
        layout.setSpacing(12)

        header = QLabel("📂  Dataset Manager")
        header.setObjectName("PageHeader")
        layout.addWidget(header)

        # --- Action buttons ---
        btn_row = QHBoxLayout()

        add_btn = QPushButton("➕  Add Person (Images)")
        add_btn.setObjectName("PrimaryButton")
        add_btn.clicked.connect(self._add_person_images)
        btn_row.addWidget(add_btn)

        encode_btn = QPushButton("🧠  Encode All")
        encode_btn.setObjectName("PrimaryButton")
        encode_btn.clicked.connect(self._encode_all)
        btn_row.addWidget(encode_btn)

        force_encode_btn = QPushButton("🔄  Force Re-encode All")
        force_encode_btn.clicked.connect(lambda: self._encode_all(force=True))
        btn_row.addWidget(force_encode_btn)

        btn_row.addStretch()

        self.refresh_btn = QPushButton("🔄  Refresh")
        self.refresh_btn.clicked.connect(self.refresh)
        btn_row.addWidget(self.refresh_btn)

        layout.addLayout(btn_row)

        # --- Progress bar ---
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_label = QLabel("")
        self.progress_label.setVisible(False)
        layout.addWidget(self.progress_bar)
        layout.addWidget(self.progress_label)

        # --- Scroll area for person cards ---
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self.grid_widget = QWidget()
        self.grid_layout = QGridLayout(self.grid_widget)
        self.grid_layout.setSpacing(16)
        self.grid_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        scroll.setWidget(self.grid_widget)

        layout.addWidget(scroll)

    def refresh(self):
        """Rebuild the person card grid from the dataset directory."""
        # Clear grid
        while self.grid_layout.count():
            w = self.grid_layout.takeAt(0).widget()
            if w:
                w.deleteLater()

        persons = list_persons()
        if not persons:
            empty = QLabel("No persons in dataset. Click 'Add Person' to begin.")
            empty.setStyleSheet("color: #888; font-size: 14px; padding: 40px;")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.grid_layout.addWidget(empty, 0, 0)
            return

        cols = 4
        for idx, name in enumerate(persons):
            person_dir = os.path.join(DATASET_DIR, name)
            images = list_image_files(person_dir)
            thumb = images[0] if images else ""

            card = PersonCard(name, len(images), thumb)
            card.delete_requested.connect(self._delete_person)
            card.re_encode_requested.connect(self._re_encode_person)
            card.view_requested.connect(self._view_person_images)

            row, col = divmod(idx, cols)
            self.grid_layout.addWidget(card, row, col)

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def _add_person_images(self):
        """Open file dialog, validate face, copy to dataset, encode."""
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Select Face Images",
            "",
            "Images (*.jpg *.jpeg *.png *.bmp *.webp)",
        )
        if not files:
            return

        # Ask for person name
        name, ok = QInputDialog.getText(
            self, "Person Name", "Enter person name (or leave blank to use filename):"
        )
        if not ok:
            return
        name = name.strip()

        added = 0
        skipped = 0
        for fpath in files:
            person = name if name else os.path.splitext(os.path.basename(fpath))[0]

            # Validate: load and check face count
            img = load_image_rgb(fpath)
            if img is None:
                QMessageBox.warning(
                    self, "Invalid Image", f"Cannot read:\n{fpath}"
                )
                skipped += 1
                continue

            face_count, _ = validate_face_count(img)
            if face_count == 0:
                QMessageBox.warning(
                    self, "No Face Detected",
                    f"No face found in:\n{os.path.basename(fpath)}\nSkipping."
                )
                skipped += 1
                continue
            if face_count > 1:
                reply = QMessageBox.question(
                    self,
                    "Multiple Faces",
                    f"{face_count} faces detected in {os.path.basename(fpath)}.\n"
                    "Only the first face will be used. Continue?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                )
                if reply == QMessageBox.StandardButton.No:
                    skipped += 1
                    continue

            dst = copy_image_to_dataset(fpath, person)
            if dst:
                # Encode immediately
                from src.recognition.encoder import compute_embedding

                embedding = compute_embedding(img)
                if embedding is not None:
                    pid = self.db.add_person(person)
                    self.db.add_embedding(pid, dst, embedding)
                added += 1

        if added:
            QMessageBox.information(
                self,
                "Done",
                f"Added {added} image(s). Skipped {skipped}.",
            )
        self.refresh()
        self.dataset_changed.emit()

    def _delete_person(self, name: str):
        reply = QMessageBox.warning(
            self,
            "Delete Person",
            f"Delete '{name}' and all their images?\nThis cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.db.delete_embeddings_for_person(name)
            self.db.delete_person(name)
            delete_person_folder(name)
            self.refresh()
            self.dataset_changed.emit()

    def _re_encode_person(self, name: str):
        self.db.delete_embeddings_for_person(name)
        person_dir = os.path.join(DATASET_DIR, name)
        images = list_image_files(person_dir)
        count = 0
        for img_path in images:
            img = load_image_rgb(img_path)
            if img is None:
                continue
            from src.recognition.encoder import compute_embedding

            emb = compute_embedding(img)
            if emb is not None:
                pid = self.db.add_person(name)
                self.db.add_embedding(pid, img_path, emb)
                count += 1
        QMessageBox.information(
            self, "Re-encode", f"Re-encoded {count} images for '{name}'."
        )
        self.dataset_changed.emit()

    def _encode_all(self, force: bool = False):
        self.progress_bar.setVisible(True)
        self.progress_label.setVisible(True)
        self.progress_bar.setValue(0)

        self._worker = EncoderWorker(self.db, force=force)
        self._worker.progress.connect(self._on_encode_progress)
        self._worker.finished_encoding.connect(self._on_encode_done)
        self._worker.start()

    def _on_encode_progress(self, current: int, total: int, message: str):
        self.progress_bar.setMaximum(total)
        self.progress_bar.setValue(current)
        self.progress_label.setText(message)

    def _on_encode_done(self, count: int):
        self.progress_bar.setVisible(False)
        self.progress_label.setVisible(False)
        QMessageBox.information(
            self, "Encoding Complete", f"Added {count} new embedding(s)."
        )
        self.refresh()
        self.dataset_changed.emit()

    def _view_person_images(self, name: str):
        """Show a popup with all images for a person and allow deletion."""
        person_dir = os.path.join(DATASET_DIR, name)
        images = list_image_files(person_dir)
        if not images:
            QMessageBox.information(self, name, "No images found.")
            return

        dlg = QMessageBox(self)
        dlg.setWindowTitle(f"Images for {name}")
        text = f"<b>{name}</b> – {len(images)} image(s)<br><br>"
        for img in images:
            text += f"• {os.path.basename(img)}<br>"
        text += "<br>Right-click a person card and choose 'Delete' to remove."
        dlg.setText(text)
        dlg.exec()

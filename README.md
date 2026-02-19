# FaceTrack Pro – Real-Time Face Recognition System

A production-grade desktop application for real-time webcam-based face recognition with a modern PySide6 GUI, dataset management, SQLite persistence, and attendance logging.

![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

---

## ✨ Features

- **Real-time multi-face recognition** via webcam with bounding boxes & confidence scores
- **Dataset management** – add persons from images or directly from webcam
- **Face validation** – rejects images with no face, warns about multiple faces
- **Persistent embeddings** in SQLite (no re-computation on restart)
- **Attendance logging** with duplicate cooldown, search, date filter, CSV export
- **Unknown face capture** – auto-save snapshots of unrecognised faces
- **Settings panel** – adjustable threshold, camera index, display toggles, dark mode
- **Splash screen** with progress indicator during startup
- **Factory reset** option to clear all data
- **20+ FPS** performance with background threading and frame skipping

---

## 🗂️ Project Structure

```
FaceTrackPro/
├── main.py                     # Entry point (splash → main window)
├── requirements.txt
├── README.md
├── test_webcam.py              # Webcam sanity check
├── test_dataset_loader.py      # Dataset encoding test
├── config/
│   └── settings.json           # Persistent settings
├── data/
│   ├── dataset/                # Person folders with face images
│   ├── unknown_faces/          # Auto-saved unknown snapshots
│   ├── logs/
│   │   └── attendance.csv
│   └── database/
│       └── faces.db            # SQLite database
└── src/
    ├── gui/
    │   ├── main_window.py      # Main window + sidebar + stylesheet
    │   ├── dashboard_page.py   # Stats dashboard
    │   ├── webcam_page.py      # Live recognition page
    │   ├── dataset_page.py     # Dataset manager
    │   ├── logs_page.py        # Attendance log viewer
    │   └── settings_page.py    # Settings page + SettingsManager
    ├── recognition/
    │   ├── recognizer.py       # QThread recognition pipeline
    │   ├── encoder.py          # Embedding computation
    │   └── detector.py         # Face detection wrapper
    ├── database/
    │   └── db_manager.py       # SQLite CRUD (persons, embeddings, attendance)
    └── utils/
        ├── constants.py        # Paths, defaults
        ├── logger.py           # Rotating file + console logger
        ├── file_utils.py       # File/directory helpers
        └── image_utils.py      # Image loading, conversion, drawing
```

---

## 🚀 Installation

### Prerequisites

- **Python 3.9+**
- **CMake** and a **C++ compiler** (required by `dlib` / `face_recognition`)
  - **macOS**: `xcode-select --install`
  - **Ubuntu/Debian**: `sudo apt install build-essential cmake`
  - **Windows**: Install [Visual Studio Build Tools](https://visualstudio.microsoft.com/visual-cpp-build-tools/)

### Steps

```bash
# 1. Clone or navigate to the project
cd FaceTrackPro

# 2. Create a virtual environment (recommended)
python -m venv venv
source venv/bin/activate        # macOS/Linux
# venv\Scripts\activate         # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the application
python main.py
```

---

## 📸 Quick Start

1. **Add a person**: Go to *Dataset Manager* → Click *Add Person (Images)* → Select face photos → Enter a name.
2. **Start recognition**: Go to *Live Recognition* → Click *Start Recognition*.
3. **Register from webcam**: While recognition is running, click *Register From Webcam*, enter a name, and the face is immediately recognised.
4. **View logs**: Go to *Attendance Logs* to search, filter, and export records.
5. **Adjust settings**: Go to *Settings* to change the recognition threshold, camera, or toggle features.

---

## 🧪 Testing

```bash
# Test webcam access
python test_webcam.py

# Test dataset loading & encoding
python test_dataset_loader.py
```

---

## ⚙️ Configuration

Settings are stored in `config/settings.json` and persist across restarts. Key settings:

| Setting | Default | Description |
|---|---|---|
| `recognition_threshold` | `0.50` | Face distance threshold (lower = stricter) |
| `camera_index` | `0` | Webcam device index |
| `save_unknown_faces` | `true` | Auto-save unknown face snapshots |
| `enable_attendance_logging` | `true` | Log recognised faces |
| `process_every_n_frames` | `2` | Skip frames for performance |
| `duplicate_log_cooldown_seconds` | `120` | Prevent duplicate logging within N seconds |

---

## 🛡️ Error Handling

The application gracefully handles:
- Webcam unavailable or permission denied
- Corrupted or unreadable images
- No face detected in uploaded images
- Missing database file (auto-recreated)
- Missing settings file (auto-created with defaults)

All errors are displayed as GUI popup dialogs – no crashes.

---

## 📝 License

MIT License – feel free to use, modify, and distribute.

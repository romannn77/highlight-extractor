import sys
import os
import subprocess
import cv2
import numpy as np
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QPushButton,
    QFileDialog, QLabel, QTextEdit, QProgressBar
)
from faster_whisper import WhisperModel
from scenedetect import VideoManager, SceneManager
from scenedetect.detectors import ContentDetector
from pydub import AudioSegment
from fer import FER

# Simple helper: safe path for bundled apps
def resource_path(relative):
    try:
        base = sys._MEIPASS
    except Exception:
        base = os.path.abspath(".")
    return os.path.join(base, relative)

class HighlightApp(QWidget):
    def __init__(self):
        super().__init__()
        self.video_path = None
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("AI Highlight Extractor")
        self.setGeometry(400, 200, 700, 450)

        layout = QVBoxLayout()

        self.label = QLabel("Фильм не выбран")
        layout.addWidget(self.label)

        self.btn_select = QPushButton("Выбрать видео")
        self.btn_select.clicked.connect(self.select_video)
        layout.addWidget(self.btn_select)

        self.btn_start = QPushButton("Старт анализа")
        self.btn_start.clicked.connect(self.start_processing)
        layout.addWidget(self.btn_start)

        self.progress = QProgressBar()
        self.progress.setMinimum(0)
        self.progress.setMaximum(100)
        layout.addWidget(self.progress)

        self.log = QTextEdit()
        self.log.setReadOnly(True)
        layout.addWidget(self.log)

        self.setLayout(layout)

    def log_print(self, text, progress=None):
        self.log.append(text)
        if progress is not None:
            try:
                p = int(progress)
                self.progress.setValue(p)
            except:
                pass
        QApplication.processEvents()

    def select_video(self):
        path, _ = QFileDialog.getOpenFileName(self, "Выбери фильм", "", "Видео (*.mp4 *.mkv *.avi)")
        if path:
            self.video_path = path
            self.label.setText(f"Выбрано видео: {path}")

    def start_processing(self):
        if not self.video_path:
            self.log_print("❗ Сначала выбери видео.")
            return

        self.btn_start.setEnabled(False)
        self.log_print("🚀 Старт анализа видео...", progress=1)
        try:
            self.process_video(self.video_path)
        except Exception as e:
            import traceback
            self.log_print("Ошибка: " + str(e))
            self.log_print(traceback.format_exc())
        finally:
            self.btn_start.setEnabled(True)
            self.log_print("Готово.", progress=100)

    def process_video(self, VIDEO_PATH):
        AUDIO_PATH = "audio.wav"
        SUBS_PATH = "subs.srt"
        OUTPUT_DIR = "highlights"
        os.makedirs(OUTPUT_DIR, exist_ok=True)

        # ---------------------------------------------------
        self.log_print("🎧 Извлекаю аудио...", progress=5)
        subprocess.run(f"ffmpeg -y -i \"{VIDEO_PATH}\" -vn -ac 1 -ar 16000 {AUDIO_PATH}", shell=True)

        # ---------------------------------------------------
        self.log_print("💬 Транскрибирую (Whisper)...", progress=10)
        model = WhisperModel("small", device="cpu", compute_type="int8")
        segments, _ = model.transcribe(AUDIO_PATH, beam_size=5)

        with open(SUBS_PATH, "w", encoding="utf-8") as f:
            idx = 1
            for seg in segments:
                def fmt(t):
                    h = int(t // 3600)
                    m = int((t % 3600) // 60)
                    s = int(t % 60)
                    ms = int((t * 1000) % 1000)
                    return f"{h:02}:{m:02}:{s:02},{ms:03}"

                f.write(f"{idx}\n{fmt(seg.start)} --> {fmt(seg.end)}\n{seg.text.strip()}\n\n")
                idx += 1

        self.log_print("📝 Субтитры созданы!", progress=20)

        # ---------------------------------------------------
        self.log_print("🎞 Анализ сцен...", progress=25)
        video_manager = VideoManager([VIDEO_PATH])
        scene_manager = SceneManager()
        scene_manager.add_detector(ContentDetector(threshold=27))
        video_manager.set_downscale_factor()
        video_manager.start()
        scene_manager.detect_scenes(video_manager)
        scenes = scene_manager.get_scene_list()

        # ---------------------------------------------------
        self.log_print("🔊 Анализ аудио...", progress=35)
        audio = AudioSegment.from_wav(AUDIO_PATH)
        samples = np.array(audio.get_array_of_samples()).astype(np.float32)
        samples /= np.max(np.abs(samples))

        window = int(0.5 * audio.frame_rate)
        energy = np.array([
            np.sum(samples[i:i + window] ** 2)
            for i in range(0, len(samples) - window, window)
        ])

        thr = np.mean(energy) * 4
        interesting_audio = set(__import__('numpy').where(energy > thr)[0])

        # ---------------------------------------------------
        self.log_print("🙂 Анализ эмоций (может быть медленно)...", progress=45)
        emotion_detector = FER()
        vid = cv2.VideoCapture(VIDEO_PATH)
        fps = vid.get(cv2.CAP_PROP_FPS)
        emotion_times = []

        frame_i = 0
        while True:
            ret, frame = vid.read()
            if not ret:
                break

            if frame_i % int(fps * 1) == 0:
                try:
                    result = emotion_detector.detect_emotions(frame)
                    if result:
                        emotions = result[0].get("emotions", {})
                        if emotions.get("angry",0) > 0.4 or emotions.get("fear",0) > 0.4 or emotions.get("surprise",0) > 0.4:
                            emotion_times.append(frame_i / fps)
                except Exception as e:
                    # skip detection errors
                    pass

            frame_i += 1

        vid.release()

        # ---------------------------------------------------
        self.log_print("🏃 Анализ движения...", progress=70)
        vid = cv2.VideoCapture(VIDEO_PATH)
        ret, prev = vid.read()
        prev = cv2.cvtColor(prev, cv2.COLOR_BGR2GRAY)
        motion_times = []

        frame_i = 0
        while True:
            ret, frame = vid.read()
            if not ret:
                break

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            diff = cv2.absdiff(prev, gray)
            motion = np.mean(diff)

            if motion > 25:
                motion_times.append(frame_i / fps)

            prev = gray
            frame_i += 1

        vid.release()

        # ---------------------------------------------------
        self.log_print("🧠 Объединяю сигналы...", progress=85)

        def interesting(t):
            w = int(t * 2)
            audio_hit = (w in interesting_audio)
            emotion_hit = any(abs(t - e) < 1.5 for e in emotion_times)
            motion_hit = any(abs(t - m) < 1.5 for m in motion_times)
            return audio_hit or emotion_hit or motion_hit

        candidates = sorted({seg.start for seg in segments if interesting(seg.start)})

        # ---------------------------------------------------
        self.log_print("✂️ Вырезаю клипы...", progress=90)

        for i, t in enumerate(candidates):
            start = max(0, t - 2)
            end = t + 4
            output = os.path.join(OUTPUT_DIR, f"clip_{i+1}.mp4")

            cmd = (
                f"ffmpeg -y -i \"{VIDEO_PATH}\" -vf subtitles=subs.srt "
                f"-ss {start} -to {end} -c:a copy -c:v libx264 \"{output}\""
            )
            subprocess.run(cmd, shell=True)
            self.log_print(f"Клип {i+1} сохранён: {output}")

        self.log_print("✅ Готово! Клипы в папке highlights/", progress=100)


if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = HighlightApp()
    window.show()
    sys.exit(app.exec_())

from __future__ import annotations

import csv
import sys
import time
from datetime import datetime
from pathlib import Path

import cv2
import mediapipe as mp


PROJECT_DIR = Path(__file__).resolve().parent
MODEL_PATH = PROJECT_DIR / "pose_landmarker_lite.task"
DATA_DIR = PROJECT_DIR / "data"

CAMERA_INDEX = 0
WINDOW_NAME = "Uji Landmark Postur"

PREPARATION_SECONDS = 3
RECORD_SECONDS = 5
TRIALS_PER_POSTURE = 3
SAMPLE_INTERVAL_MS = 100

POSTURES = (
    "Tegak",
    "Membungkuk ke Depan",
    "Condong ke Kiri",
    "Condong ke Kanan",
)

CANDIDATE_LANDMARKS = {
    0: "Nose",
    7: "Left Ear",
    8: "Right Ear",
    11: "Left Shoulder",
    12: "Right Shoulder",
    23: "Left Hip",
    24: "Right Hip",
}


def create_pose_landmarker() -> mp.tasks.vision.PoseLandmarker:
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Model MediaPipe tidak ditemukan: {MODEL_PATH}"
        )

    options = mp.tasks.vision.PoseLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(
            model_asset_path=str(MODEL_PATH)
        ),
        running_mode=mp.tasks.vision.RunningMode.VIDEO,
        num_poses=1,
        min_pose_detection_confidence=0.5,
        min_pose_presence_confidence=0.5,
        min_tracking_confidence=0.5,
    )

    return mp.tasks.vision.PoseLandmarker.create_from_options(options)


def open_camera() -> cv2.VideoCapture:
    camera = cv2.VideoCapture(CAMERA_INDEX)

    if not camera.isOpened():
        raise RuntimeError(
            "Kamera bawaan laptop tidak dapat dibuka."
        )

    return camera


def process_frame(
    frame,
    landmarker: mp.tasks.vision.PoseLandmarker,
    timestamp_ms: int,
):
    rgb_frame = cv2.cvtColor(
        frame,
        cv2.COLOR_BGR2RGB,
    )

    mediapipe_image = mp.Image(
        image_format=mp.ImageFormat.SRGB,
        data=rgb_frame,
    )

    return landmarker.detect_for_video(
        mediapipe_image,
        timestamp_ms,
    )


def normalized_to_pixel(
    x: float,
    y: float,
    frame_width: int,
    frame_height: int,
) -> tuple[int, int]:
    return int(x * frame_width), int(y * frame_height)


def draw_candidate_landmarks(
    frame,
    landmarks,
) -> None:
    frame_height, frame_width = frame.shape[:2]

    for landmark_id in CANDIDATE_LANDMARKS:
        landmark = landmarks[landmark_id]

        x, y = normalized_to_pixel(
            landmark.x,
            landmark.y,
            frame_width,
            frame_height,
        )

        if not (
            0 <= x < frame_width
            and 0 <= y < frame_height
        ):
            continue

        cv2.circle(
            frame,
            (x, y),
            7,
            (0, 255, 0),
            -1,
        )

        cv2.putText(
            frame,
            str(landmark_id),
            (x + 8, y - 8),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (0, 255, 0),
            2,
            cv2.LINE_AA,
        )


def draw_information(
    frame,
    posture: str,
    trial: int,
    status: str,
    remaining_seconds: float,
    recording: bool,
) -> None:
    overlay = frame.copy()

    cv2.rectangle(
        overlay,
        (10, 10),
        (750, 120),
        (0, 0, 0),
        -1,
    )

    cv2.addWeighted(
        overlay,
        0.55,
        frame,
        0.45,
        0,
        frame,
    )

    phase = "MEREKAM" if recording else "PERSIAPAN"

    cv2.putText(
        frame,
        f"{phase}: {posture}",
        (25, 42),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.75,
        (255, 255, 255),
        2,
        cv2.LINE_AA,
    )

    cv2.putText(
        frame,
        f"Trial {trial}/{TRIALS_PER_POSTURE}",
        (25, 72),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (255, 255, 255),
        1,
        cv2.LINE_AA,
    )

    cv2.putText(
        frame,
        f"{status} | Sisa: {remaining_seconds:.1f} detik",
        (25, 101),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (255, 255, 255),
        1,
        cv2.LINE_AA,
    )


def create_output_file(participant_id: str) -> Path:
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    return DATA_DIR / (
        f"landmark_{participant_id}_{timestamp}.csv"
    )


def save_landmarks(
    writer: csv.DictWriter,
    participant_id: str,
    posture: str,
    trial: int,
    elapsed_ms: int,
    landmarks,
) -> None:
    for landmark_id, landmark_name in CANDIDATE_LANDMARKS.items():
        landmark = landmarks[landmark_id]

        in_frame = (
            0.0 <= landmark.x <= 1.0
            and 0.0 <= landmark.y <= 1.0
        )

        writer.writerow(
            {
                "participant_id": participant_id,
                "posture": posture,
                "trial": trial,
                "elapsed_ms": elapsed_ms,
                "landmark_id": landmark_id,
                "landmark_name": landmark_name,
                "x": round(landmark.x, 6),
                "y": round(landmark.y, 6),
                "z": round(landmark.z, 6),
                "visibility": round(
                    getattr(
                        landmark,
                        "visibility",
                        0.0,
                    ),
                    6,
                ),
                "presence": round(
                    getattr(
                        landmark,
                        "presence",
                        0.0,
                    ),
                    6,
                ),
                "in_frame": in_frame,
            }
        )


def run_preparation(
    camera: cv2.VideoCapture,
    landmarker: mp.tasks.vision.PoseLandmarker,
    posture: str,
    trial: int,
    program_start: float,
) -> bool:
    preparation_start = time.perf_counter()

    while True:
        success, frame = camera.read()

        if not success:
            raise RuntimeError(
                "Gagal membaca frame dari kamera."
            )

        current_time = time.perf_counter()

        timestamp_ms = int(
            (current_time - program_start) * 1000
        )

        result = process_frame(
            frame,
            landmarker,
            timestamp_ms,
        )

        pose_detected = bool(
            result.pose_landmarks
        )

        if pose_detected:
            draw_candidate_landmarks(
                frame,
                result.pose_landmarks[0],
            )

        elapsed = (
            current_time - preparation_start
        )

        remaining = max(
            0.0,
            PREPARATION_SECONDS - elapsed,
        )

        status = (
            "Pose terdeteksi"
            if pose_detected
            else "Pose belum terdeteksi"
        )

        draw_information(
            frame=frame,
            posture=posture,
            trial=trial,
            status=status,
            remaining_seconds=remaining,
            recording=False,
        )

        cv2.imshow(
            WINDOW_NAME,
            frame,
        )

        if cv2.waitKey(1) & 0xFF == ord("q"):
            return False

        if elapsed >= PREPARATION_SECONDS:
            return True


def run_recording(
    camera: cv2.VideoCapture,
    landmarker: mp.tasks.vision.PoseLandmarker,
    writer: csv.DictWriter,
    participant_id: str,
    posture: str,
    trial: int,
    program_start: float,
) -> bool:
    recording_start = time.perf_counter()

    last_sample_ms = -SAMPLE_INTERVAL_MS

    while True:
        success, frame = camera.read()

        if not success:
            raise RuntimeError(
                "Gagal membaca frame dari kamera."
            )

        current_time = time.perf_counter()

        timestamp_ms = int(
            (current_time - program_start) * 1000
        )

        result = process_frame(
            frame,
            landmarker,
            timestamp_ms,
        )

        pose_detected = bool(
            result.pose_landmarks
        )

        elapsed = (
            current_time - recording_start
        )

        elapsed_ms = int(
            elapsed * 1000
        )

        if pose_detected:
            landmarks = result.pose_landmarks[0]

            draw_candidate_landmarks(
                frame,
                landmarks,
            )

            if (
                elapsed_ms - last_sample_ms
                >= SAMPLE_INTERVAL_MS
            ):
                save_landmarks(
                    writer=writer,
                    participant_id=participant_id,
                    posture=posture,
                    trial=trial,
                    elapsed_ms=elapsed_ms,
                    landmarks=landmarks,
                )

                last_sample_ms = elapsed_ms

        remaining = max(
            0.0,
            RECORD_SECONDS - elapsed,
        )

        status = (
            "Pose terdeteksi"
            if pose_detected
            else "Pose belum terdeteksi"
        )

        draw_information(
            frame=frame,
            posture=posture,
            trial=trial,
            status=status,
            remaining_seconds=remaining,
            recording=True,
        )

        cv2.imshow(
            WINDOW_NAME,
            frame,
        )

        if cv2.waitKey(1) & 0xFF == ord("q"):
            return False

        if elapsed >= RECORD_SECONDS:
            return True


def run_trial(
    camera: cv2.VideoCapture,
    landmarker: mp.tasks.vision.PoseLandmarker,
    writer: csv.DictWriter,
    participant_id: str,
    posture: str,
    trial: int,
    program_start: float,
) -> bool:
    prepared = run_preparation(
        camera=camera,
        landmarker=landmarker,
        posture=posture,
        trial=trial,
        program_start=program_start,
    )

    if not prepared:
        return False

    return run_recording(
        camera=camera,
        landmarker=landmarker,
        writer=writer,
        participant_id=participant_id,
        posture=posture,
        trial=trial,
        program_start=program_start,
    )


def main() -> None:
    participant_id = input(
        "Masukkan ID penguji: "
    ).strip()

    if not participant_id:
        print(
            "ID penguji tidak boleh kosong."
        )
        return

    output_path = create_output_file(
        participant_id
    )

    fieldnames = [
        "participant_id",
        "posture",
        "trial",
        "elapsed_ms",
        "landmark_id",
        "landmark_name",
        "x",
        "y",
        "z",
        "visibility",
        "presence",
        "in_frame",
    ]

    camera = None

    try:
        landmarker = create_pose_landmarker()
        camera = open_camera()

        print("Pengujian landmark dimulai.")
        print(
            "Lakukan setiap postur secara natural."
        )
        print(
            "Kembali ke posisi netral sebelum trial berikutnya."
        )
        print(
            "Tekan Q kapan saja untuk berhenti."
        )

        program_start = time.perf_counter()

        with output_path.open(
            "w",
            newline="",
            encoding="utf-8",
        ) as csv_file:

            writer = csv.DictWriter(
                csv_file,
                fieldnames=fieldnames,
            )

            writer.writeheader()

            with landmarker:
                continue_test = True

                for posture in POSTURES:
                    for trial in range(
                        1,
                        TRIALS_PER_POSTURE + 1,
                    ):
                        continue_test = run_trial(
                            camera=camera,
                            landmarker=landmarker,
                            writer=writer,
                            participant_id=participant_id,
                            posture=posture,
                            trial=trial,
                            program_start=program_start,
                        )

                        csv_file.flush()

                        if not continue_test:
                            break

                    if not continue_test:
                        break

        if continue_test:
            print(
                "Pengujian selesai."
            )
        else:
            print(
                "Pengujian dihentikan."
            )

        print(
            f"Data tersimpan di:\n{output_path}"
        )

    except (
        FileNotFoundError,
        RuntimeError,
    ) as error:
        print(
            f"ERROR: {error}"
        )
        sys.exit(1)

    except KeyboardInterrupt:
        print(
            "\nPengujian dihentikan."
        )

    except Exception as error:
        print(
            f"ERROR: {error}"
        )
        sys.exit(1)

    finally:
        if camera is not None:
            camera.release()

        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
    
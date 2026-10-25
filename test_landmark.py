from __future__ import annotations

import sys
import time
from pathlib import Path

import cv2
import mediapipe as mp


PROJECT_DIR = Path(__file__).resolve().parent
MODEL_PATH = PROJECT_DIR / "pose_landmarker_lite.task"

CAMERA_INDEX = 0
WINDOW_NAME = "Pengujian Landmark MediaPipe"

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
            f"Model tidak ditemukan: {MODEL_PATH}"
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


def normalized_to_pixel(
    x: float,
    y: float,
    frame_width: int,
    frame_height: int,
) -> tuple[int, int]:
    return int(x * frame_width), int(y * frame_height)


def draw_all_landmarks(frame, landmarks) -> None:
    frame_height, frame_width = frame.shape[:2]

    for landmark in landmarks:
        x, y = normalized_to_pixel(
            landmark.x,
            landmark.y,
            frame_width,
            frame_height,
        )

        if 0 <= x < frame_width and 0 <= y < frame_height:
            cv2.circle(
                frame,
                (x, y),
                3,
                (220, 220, 220),
                -1,
            )


def draw_candidate_landmarks(frame, landmarks) -> None:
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


def draw_coordinate_panel(frame, landmarks) -> None:
    panel_x = 15
    panel_y = 55
    line_height = 23
    panel_width = 480
    panel_height = 35 + (
        len(CANDIDATE_LANDMARKS) * line_height
    )

    overlay = frame.copy()

    cv2.rectangle(
        overlay,
        (panel_x, panel_y),
        (
            panel_x + panel_width,
            panel_y + panel_height,
        ),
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

    header = "ID  Landmark          X       Y       Z"

    cv2.putText(
        frame,
        header,
        (panel_x + 10, panel_y + 22),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.45,
        (255, 255, 255),
        1,
        cv2.LINE_AA,
    )

    for index, (landmark_id, name) in enumerate(
        CANDIDATE_LANDMARKS.items()
    ):
        landmark = landmarks[landmark_id]

        text = (
            f"{landmark_id:<3} "
            f"{name:<16} "
            f"{landmark.x:>6.3f} "
            f"{landmark.y:>6.3f} "
            f"{landmark.z:>7.3f}"
        )

        y_position = (
            panel_y
            + 45
            + index * line_height
        )

        cv2.putText(
            frame,
            text,
            (panel_x + 10, y_position),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.43,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )


def draw_status(
    frame,
    pose_detected: bool,
) -> None:
    if pose_detected:
        text = "POSE TERDETEKSI"
        color = (0, 255, 0)
    else:
        text = "POSE BELUM TERDETEKSI"
        color = (0, 0, 255)

    cv2.putText(
        frame,
        text,
        (20, 35),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        color,
        2,
        cv2.LINE_AA,
    )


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


def main() -> None:
    camera = None

    try:
        landmarker = create_pose_landmarker()
        camera = open_camera()

        print("Kamera berhasil dibuka.")
        print("Tekan Q untuk keluar.")

        start_time = time.perf_counter()

        with landmarker:
            while True:
                success, frame = camera.read()

                if not success:
                    print(
                        "Gagal membaca frame dari kamera."
                    )
                    break

                timestamp_ms = int(
                    (
                        time.perf_counter()
                        - start_time
                    )
                    * 1000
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
                    landmarks = (
                        result.pose_landmarks[0]
                    )

                    draw_all_landmarks(
                        frame,
                        landmarks,
                    )

                    draw_candidate_landmarks(
                        frame,
                        landmarks,
                    )

                    draw_coordinate_panel(
                        frame,
                        landmarks,
                    )

                draw_status(
                    frame,
                    pose_detected,
                )

                cv2.imshow(
                    WINDOW_NAME,
                    frame,
                )

                if (
                    cv2.waitKey(1) & 0xFF
                    == ord("q")
                ):
                    break

    except (
        FileNotFoundError,
        RuntimeError,
    ) as error:
        print(f"ERROR: {error}")
        sys.exit(1)

    except KeyboardInterrupt:
        print("\nProgram dihentikan.")

    except Exception as error:
        print(f"ERROR: {error}")
        sys.exit(1)

    finally:
        if camera is not None:
            camera.release()

        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
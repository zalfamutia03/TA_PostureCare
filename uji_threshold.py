import csv
import math
import time
from collections import Counter
from datetime import datetime
from pathlib import Path
from statistics import median

import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision


PROJECT_DIR = Path(__file__).resolve().parent
MODEL_PATH = PROJECT_DIR / "pose_landmarker_lite.task"
DATA_DIR = PROJECT_DIR / "data_threshold"

CAMERA_INDEX = 0
WINDOW_NAME = "Uji Threshold Postur"

CALIBRATION_SECONDS = 3
PREPARATION_SECONDS = 3
RECORD_SECONDS = 5
TRIALS_PER_POSTURE = 3
SAMPLE_INTERVAL_MS = 100

POSTURES = (
    "Tegak",
    "Membungkuk",
    "Condong Kiri",
    "Condong Kanan",
)

NOSE = 0
LEFT_EAR = 7
RIGHT_EAR = 8

LATERAL_THRESHOLD = 0.10

BEND_HEAD_Y_THRESHOLD = 0.04
BEND_EAR_DISTANCE_THRESHOLD = 0.04
BEND_NOSE_EAR_Y_THRESHOLD = 0.005
BEND_MIN_INDICATORS = 2


def create_pose_landmarker():
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Model tidak ditemukan: {MODEL_PATH}"
        )

    base_options = mp_python.BaseOptions(
        model_asset_path=str(MODEL_PATH)
    )

    options = vision.PoseLandmarkerOptions(
        base_options=base_options,
        running_mode=vision.RunningMode.VIDEO,
        num_poses=1,
    )

    return vision.PoseLandmarker.create_from_options(options)


def open_camera():
    camera = cv2.VideoCapture(CAMERA_INDEX)

    if not camera.isOpened():
        raise RuntimeError(
            "Kamera bawaan laptop tidak dapat dibuka."
        )

    return camera


def is_in_frame(landmark):
    return (
        0.0 <= landmark.x <= 1.0
        and 0.0 <= landmark.y <= 1.0
    )


def euclidean_distance_2d(point_a, point_b):
    delta_x = point_a.x - point_b.x
    delta_y = point_a.y - point_b.y

    return math.sqrt(
        (delta_x ** 2) + (delta_y ** 2)
    )


def calculate_parameters(landmarks):
    nose = landmarks[NOSE]
    left_ear = landmarks[LEFT_EAR]
    right_ear = landmarks[RIGHT_EAR]

    if not (
        is_in_frame(nose)
        and is_in_frame(left_ear)
        and is_in_frame(right_ear)
    ):
        return None

    head_center_x = (
        left_ear.x + right_ear.x
    ) / 2

    head_center_y = (
        left_ear.y + right_ear.y
    ) / 2

    ear_distance = euclidean_distance_2d(
        left_ear,
        right_ear,
    )

    nose_ear_y = (
        nose.y - head_center_y
    )

    return {
        "head_center_x": head_center_x,
        "head_center_y": head_center_y,
        "ear_distance": ear_distance,
        "nose_ear_y": nose_ear_y,
    }


def calculate_median(values):
    if not values:
        return None

    return median(values)


def create_baseline(samples):
    parameter_names = (
        "head_center_x",
        "head_center_y",
        "ear_distance",
        "nose_ear_y",
    )

    baseline = {}

    for parameter_name in parameter_names:
        values = [
            sample[parameter_name]
            for sample in samples
            if sample[parameter_name] is not None
        ]

        baseline[parameter_name] = calculate_median(values)

    return baseline


def calculate_delta(current_value, baseline_value):
    if (
        current_value is None
        or baseline_value is None
    ):
        return None

    return current_value - baseline_value


def calculate_deltas(parameters, baseline):
    return {
        "delta_head_center_x": calculate_delta(
            parameters["head_center_x"],
            baseline["head_center_x"],
        ),
        "delta_head_center_y": calculate_delta(
            parameters["head_center_y"],
            baseline["head_center_y"],
        ),
        "delta_ear_distance": calculate_delta(
            parameters["ear_distance"],
            baseline["ear_distance"],
        ),
        "delta_nose_ear_y": calculate_delta(
            parameters["nose_ear_y"],
            baseline["nose_ear_y"],
        ),
    }


def classify_posture(deltas):
    delta_head_x = deltas["delta_head_center_x"]

    if delta_head_x > LATERAL_THRESHOLD:
        return "Condong Kiri", 0

    if delta_head_x < -LATERAL_THRESHOLD:
        return "Condong Kanan", 0

    bend_indicators = 0

    if (
        abs(deltas["delta_head_center_y"])
        > BEND_HEAD_Y_THRESHOLD
    ):
        bend_indicators += 1

    if (
        deltas["delta_ear_distance"]
        > BEND_EAR_DISTANCE_THRESHOLD
    ):
        bend_indicators += 1

    if (
        deltas["delta_nose_ear_y"]
        > BEND_NOSE_EAR_Y_THRESHOLD
    ):
        bend_indicators += 1

    if bend_indicators >= BEND_MIN_INDICATORS:
        return "Membungkuk", bend_indicators

    return "Tegak", bend_indicators


def process_frame(landmarker, frame, timestamp_ms):
    rgb_frame = cv2.cvtColor(
        frame,
        cv2.COLOR_BGR2RGB,
    )

    image = mp.Image(
        image_format=mp.ImageFormat.SRGB,
        data=rgb_frame,
    )

    result = landmarker.detect_for_video(
        image,
        timestamp_ms,
    )

    if not result.pose_landmarks:
        return None, None

    landmarks = result.pose_landmarks[0]

    parameters = calculate_parameters(
        landmarks
    )

    return landmarks, parameters


def draw_landmarks(frame, landmarks):
    if landmarks is None:
        return

    height, width = frame.shape[:2]

    for landmark_id in (
        NOSE,
        LEFT_EAR,
        RIGHT_EAR,
    ):
        landmark = landmarks[landmark_id]

        if not is_in_frame(landmark):
            continue

        pixel_x = int(landmark.x * width)
        pixel_y = int(landmark.y * height)

        cv2.circle(
            frame,
            (pixel_x, pixel_y),
            5,
            (0, 255, 0),
            -1,
        )

        cv2.putText(
            frame,
            str(landmark_id),
            (pixel_x + 7, pixel_y - 7),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (0, 255, 0),
            1,
            cv2.LINE_AA,
        )


def draw_prediction_panel(
    frame,
    expected_posture,
    predicted_posture,
    deltas,
    bend_indicators,
):
    cv2.putText(
        frame,
        f"Target: {expected_posture}",
        (20, 35),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (255, 255, 255),
        2,
        cv2.LINE_AA,
    )

    cv2.putText(
        frame,
        f"Prediksi: {predicted_posture}",
        (20, 70),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (0, 255, 255),
        2,
        cv2.LINE_AA,
    )

    rows = (
        (
            "Delta Head X",
            deltas["delta_head_center_x"],
        ),
        (
            "Delta Head Y",
            deltas["delta_head_center_y"],
        ),
        (
            "Delta Ear Dist",
            deltas["delta_ear_distance"],
        ),
        (
            "Delta Nose-Ear Y",
            deltas["delta_nose_ear_y"],
        ),
    )

    start_y = 110

    for index, (name, value) in enumerate(rows):
        cv2.putText(
            frame,
            f"{name}: {value:+.4f}",
            (20, start_y + (index * 28)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.52,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )

    cv2.putText(
        frame,
        f"Indikator bungkuk: {bend_indicators}/3",
        (20, start_y + 125),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.52,
        (255, 255, 255),
        1,
        cv2.LINE_AA,
    )


def collect_baseline(
    camera,
    landmarker,
    start_time,
):
    samples = []
    calibration_start = time.monotonic()

    while (
        time.monotonic() - calibration_start
        < CALIBRATION_SECONDS
    ):
        success, frame = camera.read()

        if not success:
            continue

        timestamp_ms = int(
            (time.monotonic() - start_time) * 1000
        )

        landmarks, parameters = process_frame(
            landmarker,
            frame,
            timestamp_ms,
        )

        if parameters is not None:
            samples.append(parameters)

        draw_landmarks(
            frame,
            landmarks,
        )

        remaining = max(
            0,
            CALIBRATION_SECONDS
            - (
                time.monotonic()
                - calibration_start
            ),
        )

        cv2.putText(
            frame,
            "KALIBRASI - Duduk TEGAK dan natural",
            (20, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 255),
            2,
            cv2.LINE_AA,
        )

        cv2.putText(
            frame,
            f"Sisa: {remaining:.1f} detik",
            (20, 70),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 255),
            2,
            cv2.LINE_AA,
        )

        cv2.imshow(
            WINDOW_NAME,
            frame,
        )

        if cv2.waitKey(1) & 0xFF == ord("q"):
            return None

    if not samples:
        return None

    return create_baseline(samples)


def preparation_phase(
    camera,
    landmarker,
    start_time,
    posture,
    trial,
):
    phase_start = time.monotonic()

    while (
        time.monotonic() - phase_start
        < PREPARATION_SECONDS
    ):
        success, frame = camera.read()

        if not success:
            continue

        timestamp_ms = int(
            (time.monotonic() - start_time) * 1000
        )

        landmarks, _ = process_frame(
            landmarker,
            frame,
            timestamp_ms,
        )

        draw_landmarks(
            frame,
            landmarks,
        )

        remaining = max(
            0,
            PREPARATION_SECONDS
            - (
                time.monotonic()
                - phase_start
            ),
        )

        cv2.putText(
            frame,
            f"Siapkan: {posture}",
            (20, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 255),
            2,
            cv2.LINE_AA,
        )

        cv2.putText(
            frame,
            f"Trial {trial} | Mulai {remaining:.1f} detik",
            (20, 70),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 255),
            2,
            cv2.LINE_AA,
        )

        cv2.imshow(
            WINDOW_NAME,
            frame,
        )

        if cv2.waitKey(1) & 0xFF == ord("q"):
            return False

    return True


def create_detail_row(
    participant_id,
    expected_posture,
    trial,
    elapsed_ms,
    deltas,
    predicted_posture,
    bend_indicators,
):
    return {
        "participant_id": participant_id,
        "expected_posture": expected_posture,
        "trial": trial,
        "elapsed_ms": elapsed_ms,
        "delta_head_center_x": (
            deltas["delta_head_center_x"]
        ),
        "delta_head_center_y": (
            deltas["delta_head_center_y"]
        ),
        "delta_ear_distance": (
            deltas["delta_ear_distance"]
        ),
        "delta_nose_ear_y": (
            deltas["delta_nose_ear_y"]
        ),
        "bend_indicators": bend_indicators,
        "predicted_posture": predicted_posture,
        "is_correct": int(
            predicted_posture
            == expected_posture
        ),
    }


def summarize_trial(
    participant_id,
    expected_posture,
    trial,
    trial_rows,
):
    predictions = [
        row["predicted_posture"]
        for row in trial_rows
    ]

    if not predictions:
        return {
            "participant_id": participant_id,
            "expected_posture": expected_posture,
            "trial": trial,
            "dominant_prediction": (
                "Tidak Terdeteksi"
            ),
            "correct_samples": 0,
            "total_samples": 0,
            "sample_accuracy": 0.0,
            "trial_correct": 0,
        }

    prediction_counts = Counter(
        predictions
    )

    dominant_prediction = (
        prediction_counts.most_common(1)[0][0]
    )

    correct_samples = sum(
        row["is_correct"]
        for row in trial_rows
    )

    total_samples = len(
        trial_rows
    )

    sample_accuracy = (
        correct_samples
        / total_samples
        * 100
    )

    return {
        "participant_id": participant_id,
        "expected_posture": expected_posture,
        "trial": trial,
        "dominant_prediction": (
            dominant_prediction
        ),
        "correct_samples": correct_samples,
        "total_samples": total_samples,
        "sample_accuracy": round(
            sample_accuracy,
            2,
        ),
        "trial_correct": int(
            dominant_prediction
            == expected_posture
        ),
    }


def recording_phase(
    camera,
    landmarker,
    start_time,
    participant_id,
    posture,
    trial,
    baseline,
):
    rows = []

    recording_start = time.monotonic()
    last_sample_time = -SAMPLE_INTERVAL_MS

    while (
        time.monotonic() - recording_start
        < RECORD_SECONDS
    ):
        success, frame = camera.read()

        if not success:
            continue

        timestamp_ms = int(
            (time.monotonic() - start_time) * 1000
        )

        landmarks, parameters = process_frame(
            landmarker,
            frame,
            timestamp_ms,
        )

        elapsed_ms = int(
            (
                time.monotonic()
                - recording_start
            )
            * 1000
        )

        predicted_posture = (
            "Belum Terdeteksi"
        )

        if parameters is not None:
            deltas = calculate_deltas(
                parameters,
                baseline,
            )

            predicted_posture, bend_indicators = (
                classify_posture(
                    deltas
                )
            )

            draw_prediction_panel(
                frame,
                posture,
                predicted_posture,
                deltas,
                bend_indicators,
            )

            if (
                elapsed_ms - last_sample_time
                >= SAMPLE_INTERVAL_MS
            ):
                rows.append(
                    create_detail_row(
                        participant_id,
                        posture,
                        trial,
                        elapsed_ms,
                        deltas,
                        predicted_posture,
                        bend_indicators,
                    )
                )

                last_sample_time = elapsed_ms

        else:
            cv2.putText(
                frame,
                "Postur belum terdeteksi",
                (20, 35),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 0, 255),
                2,
                cv2.LINE_AA,
            )

        draw_landmarks(
            frame,
            landmarks,
        )

        remaining = max(
            0,
            RECORD_SECONDS
            - (
                time.monotonic()
                - recording_start
            ),
        )

        cv2.putText(
            frame,
            f"REKAM | Sisa {remaining:.1f} detik",
            (20, frame.shape[0] - 25),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 0, 255),
            2,
            cv2.LINE_AA,
        )

        cv2.imshow(
            WINDOW_NAME,
            frame,
        )

        if cv2.waitKey(1) & 0xFF == ord("q"):
            return rows, False

    return rows, True


def save_csv(path, rows):
    if not rows:
        return

    with path.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as csv_file:
        writer = csv.DictWriter(
            csv_file,
            fieldnames=rows[0].keys(),
        )

        writer.writeheader()
        writer.writerows(rows)


def main():
    participant_id = input(
        "Masukkan ID/nama peserta: "
    ).strip()

    if not participant_id:
        print(
            "ID peserta tidak boleh kosong."
        )
        return

    DATA_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    camera = None
    landmarker = None

    all_detail_rows = []
    all_summary_rows = []

    try:
        camera = open_camera()
        landmarker = create_pose_landmarker()

        start_time = time.monotonic()

        print(
            "\nKalibrasi: duduk tegak secara natural."
        )

        baseline = collect_baseline(
            camera,
            landmarker,
            start_time,
        )

        if baseline is None:
            print(
                "Kalibrasi gagal atau dihentikan."
            )
            return

        print(
            "\nBaseline berhasil."
        )

        for posture in POSTURES:
            for trial in range(
                1,
                TRIALS_PER_POSTURE + 1,
            ):
                continue_test = preparation_phase(
                    camera,
                    landmarker,
                    start_time,
                    posture,
                    trial,
                )

                if not continue_test:
                    return

                trial_rows, continue_test = (
                    recording_phase(
                        camera,
                        landmarker,
                        start_time,
                        participant_id,
                        posture,
                        trial,
                        baseline,
                    )
                )

                all_detail_rows.extend(
                    trial_rows
                )

                trial_summary = summarize_trial(
                    participant_id,
                    posture,
                    trial,
                    trial_rows,
                )

                all_summary_rows.append(
                    trial_summary
                )

                print(
                    f"{posture} | Trial {trial} "
                    f"-> {trial_summary['dominant_prediction']} "
                    f"| Akurasi sampel "
                    f"{trial_summary['sample_accuracy']:.2f}%"
                )

                if not continue_test:
                    return

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S"
        )

        detail_path = (
            DATA_DIR
            / (
                f"threshold_detail_"
                f"{participant_id}_{timestamp}.csv"
            )
        )

        summary_path = (
            DATA_DIR
            / (
                f"threshold_summary_"
                f"{participant_id}_{timestamp}.csv"
            )
        )

        save_csv(
            detail_path,
            all_detail_rows,
        )

        save_csv(
            summary_path,
            all_summary_rows,
        )

        correct_trials = sum(
            row["trial_correct"]
            for row in all_summary_rows
        )

        total_trials = len(
            all_summary_rows
        )

        trial_accuracy = (
            correct_trials
            / total_trials
            * 100
            if total_trials
            else 0
        )

        print(
            "\nPengujian selesai."
        )

        print(
            f"Trial benar: "
            f"{correct_trials}/{total_trials}"
        )

        print(
            f"Akurasi trial: "
            f"{trial_accuracy:.2f}%"
        )

        print(
            f"\nDetail tersimpan:\n{detail_path}"
        )

        print(
            f"\nRingkasan tersimpan:\n{summary_path}"
        )

    except (
        FileNotFoundError,
        RuntimeError,
    ) as error:
        print(
            f"Error: {error}"
        )

    finally:
        if landmarker is not None:
            landmarker.close()

        if camera is not None:
            camera.release()

        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
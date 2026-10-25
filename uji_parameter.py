import csv
import math
import time
from datetime import datetime
from pathlib import Path
from statistics import median

import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision


PROJECT_DIR = Path(__file__).resolve().parent
MODEL_PATH = PROJECT_DIR / "pose_landmarker_lite.task"
DATA_DIR = PROJECT_DIR / "data_parameter"

CAMERA_INDEX = 0
WINDOW_NAME = "Uji Parameter Postur"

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
LEFT_SHOULDER = 11
RIGHT_SHOULDER = 12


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
        raise RuntimeError("Kamera bawaan laptop tidak dapat dibuka.")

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


def calculate_head_shoulder_angle(
    head_center_x,
    head_center_y,
    shoulder_center_x,
    shoulder_center_y,
):
    horizontal_difference = (
        head_center_x - shoulder_center_x
    )

    vertical_difference = (
        head_center_y - shoulder_center_y
    )

    return math.degrees(
        math.atan2(
            horizontal_difference,
            -vertical_difference,
        )
    )


def calculate_parameters(landmarks):
    nose = landmarks[NOSE]
    left_ear = landmarks[LEFT_EAR]
    right_ear = landmarks[RIGHT_EAR]
    left_shoulder = landmarks[LEFT_SHOULDER]
    right_shoulder = landmarks[RIGHT_SHOULDER]

    nose_visible = is_in_frame(nose)
    ears_visible = (
        is_in_frame(left_ear)
        and is_in_frame(right_ear)
    )

    shoulders_visible = (
        is_in_frame(left_shoulder)
        and is_in_frame(right_shoulder)
    )

    if not nose_visible or not ears_visible:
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

    parameters = {
        "head_center_x": head_center_x,
        "head_center_y": head_center_y,
        "nose_z": nose.z,
        "ear_distance": ear_distance,
        "nose_ear_y": nose_ear_y,
        "shoulder_center_x": None,
        "head_shoulder_angle": None,
        "nose_in_frame": nose_visible,
        "ears_in_frame": ears_visible,
        "shoulders_in_frame": shoulders_visible,
    }

    if shoulders_visible:
        shoulder_center_x = (
            left_shoulder.x + right_shoulder.x
        ) / 2

        shoulder_center_y = (
            left_shoulder.y + right_shoulder.y
        ) / 2

        parameters["shoulder_center_x"] = (
            shoulder_center_x
        )

        parameters["head_shoulder_angle"] = (
            calculate_head_shoulder_angle(
                head_center_x,
                head_center_y,
                shoulder_center_x,
                shoulder_center_y,
            )
        )

    return parameters


def calculate_median(values):
    valid_values = [
        value
        for value in values
        if value is not None
    ]

    if not valid_values:
        return None

    return median(valid_values)


def create_baseline(samples):
    parameter_names = (
        "head_center_x",
        "head_center_y",
        "nose_z",
        "ear_distance",
        "nose_ear_y",
        "shoulder_center_x",
        "head_shoulder_angle",
    )

    baseline = {}

    for parameter_name in parameter_names:
        values = [
            sample[parameter_name]
            for sample in samples
        ]

        baseline[parameter_name] = (
            calculate_median(values)
        )

    return baseline


def calculate_delta(current_value, baseline_value):
    if (
        current_value is None
        or baseline_value is None
    ):
        return None

    return current_value - baseline_value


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


def draw_selected_landmarks(frame, landmarks):
    if landmarks is None:
        return

    height, width = frame.shape[:2]

    selected_landmarks = (
        NOSE,
        LEFT_EAR,
        RIGHT_EAR,
        LEFT_SHOULDER,
        RIGHT_SHOULDER,
    )

    for landmark_id in selected_landmarks:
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


def format_value(value):
    if value is None:
        return "-"

    return f"{value:.4f}"


def draw_parameter_panel(
    frame,
    parameters,
    baseline,
):
    if parameters is None:
        cv2.putText(
            frame,
            "Postur belum terdeteksi",
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 0, 255),
            2,
            cv2.LINE_AA,
        )
        return

    parameter_rows = (
        (
            "Head Center X",
            parameters["head_center_x"],
            baseline.get("head_center_x"),
        ),
        (
            "Head Center Y",
            parameters["head_center_y"],
            baseline.get("head_center_y"),
        ),
        (
            "Nose Z",
            parameters["nose_z"],
            baseline.get("nose_z"),
        ),
        (
            "Ear Distance",
            parameters["ear_distance"],
            baseline.get("ear_distance"),
        ),
        (
            "Nose-Ear Y",
            parameters["nose_ear_y"],
            baseline.get("nose_ear_y"),
        ),
        (
            "Head-Shoulder Angle",
            parameters["head_shoulder_angle"],
            baseline.get("head_shoulder_angle"),
        ),
    )

    start_y = 35

    for index, (
        name,
        current_value,
        baseline_value,
    ) in enumerate(parameter_rows):
        delta = calculate_delta(
            current_value,
            baseline_value,
        )

        text = (
            f"{name}: {format_value(current_value)} "
            f"| Delta: {format_value(delta)}"
        )

        cv2.putText(
            frame,
            text,
            (20, start_y + (index * 27)),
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

        draw_selected_landmarks(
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
            "Kalibrasi: duduk TEGAK dan natural",
            (20, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 255),
            2,
            cv2.LINE_AA,
        )

        cv2.putText(
            frame,
            f"Sisa: {remaining:.1f} detik",
            (20, 65),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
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
    baseline,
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

        landmarks, parameters = process_frame(
            landmarker,
            frame,
            timestamp_ms,
        )

        draw_selected_landmarks(
            frame,
            landmarks,
        )

        draw_parameter_panel(
            frame,
            parameters,
            baseline,
        )

        remaining = max(
            0,
            PREPARATION_SECONDS
            - (time.monotonic() - phase_start),
        )

        cv2.putText(
            frame,
            f"Siapkan: {posture} | Trial {trial}",
            (20, frame.shape[0] - 55),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (0, 255, 255),
            2,
            cv2.LINE_AA,
        )

        cv2.putText(
            frame,
            f"Mulai dalam {remaining:.1f} detik",
            (20, frame.shape[0] - 25),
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


def create_sample_row(
    participant_id,
    posture,
    trial,
    elapsed_ms,
    parameters,
    baseline,
):
    row = {
        "participant_id": participant_id,
        "posture": posture,
        "trial": trial,
        "elapsed_ms": elapsed_ms,
    }

    parameter_names = (
        "head_center_x",
        "head_center_y",
        "nose_z",
        "ear_distance",
        "nose_ear_y",
        "shoulder_center_x",
        "head_shoulder_angle",
    )

    for parameter_name in parameter_names:
        current_value = parameters.get(
            parameter_name
        )

        baseline_value = baseline.get(
            parameter_name
        )

        row[parameter_name] = current_value

        row[f"delta_{parameter_name}"] = (
            calculate_delta(
                current_value,
                baseline_value,
            )
        )

    row["nose_in_frame"] = (
        parameters["nose_in_frame"]
    )

    row["ears_in_frame"] = (
        parameters["ears_in_frame"]
    )

    row["shoulders_in_frame"] = (
        parameters["shoulders_in_frame"]
    )

    return row


def recording_phase(
    camera,
    landmarker,
    start_time,
    participant_id,
    posture,
    trial,
    baseline,
):
    samples = []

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

        if (
            parameters is not None
            and elapsed_ms - last_sample_time
            >= SAMPLE_INTERVAL_MS
        ):
            samples.append(
                create_sample_row(
                    participant_id,
                    posture,
                    trial,
                    elapsed_ms,
                    parameters,
                    baseline,
                )
            )

            last_sample_time = elapsed_ms

        draw_selected_landmarks(
            frame,
            landmarks,
        )

        draw_parameter_panel(
            frame,
            parameters,
            baseline,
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
            f"REKAM: {posture} | Trial {trial}",
            (20, frame.shape[0] - 55),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (0, 0, 255),
            2,
            cv2.LINE_AA,
        )

        cv2.putText(
            frame,
            f"Sisa: {remaining:.1f} detik",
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
            return samples, False

    return samples, True


def save_csv(participant_id, rows):
    DATA_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    output_path = (
        DATA_DIR
        / f"parameter_{participant_id}_{timestamp}.csv"
    )

    if not rows:
        return None

    with output_path.open(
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

    return output_path


def main():
    participant_id = input(
        "Masukkan ID/nama peserta: "
    ).strip()

    if not participant_id:
        print("ID peserta tidak boleh kosong.")
        return

    camera = None
    landmarker = None
    all_rows = []

    try:
        camera = open_camera()
        landmarker = create_pose_landmarker()

        start_time = time.monotonic()

        print(
            "\nDuduk tegak secara natural untuk kalibrasi."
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

        print("\nBaseline berhasil.")
        print(
            f"Head Center X : "
            f"{format_value(baseline['head_center_x'])}"
        )
        print(
            f"Nose Z        : "
            f"{format_value(baseline['nose_z'])}"
        )
        print(
            f"Ear Distance  : "
            f"{format_value(baseline['ear_distance'])}"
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
                    baseline,
                )

                if not continue_test:
                    output_path = save_csv(
                        participant_id,
                        all_rows,
                    )

                    if output_path:
                        print(
                            f"Data sementara disimpan: "
                            f"{output_path}"
                        )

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

                all_rows.extend(trial_rows)

                if not continue_test:
                    output_path = save_csv(
                        participant_id,
                        all_rows,
                    )

                    if output_path:
                        print(
                            f"Data sementara disimpan: "
                            f"{output_path}"
                        )

                    return

        output_path = save_csv(
            participant_id,
            all_rows,
        )

        if output_path:
            print(
                f"\nPengujian selesai."
                f"\nData tersimpan di:"
                f"\n{output_path}"
            )

    except (
        FileNotFoundError,
        RuntimeError,
    ) as error:
        print(f"Error: {error}")

    finally:
        if landmarker is not None:
            landmarker.close()

        if camera is not None:
            camera.release()

        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()

import numpy as np

# ==================================================
# KONFIGURASI FITUR ADAPTASI ALIGN
# ==================================================

RIGHT_EAR = 8
RIGHT_SHOULDER = 12
RIGHT_HIP = 24

FEATURE_NAMES = [
    "offset",
    "neck_inclination",
    "torso_inclination"
]

EPSILON = 1e-12


# ==================================================
# MENGHITUNG SUDUT TERHADAP VERTIKAL
# ==================================================

def vertical_angle(start, end):

    vector = end[:2] - start[:2]

    dx, dy = vector

    norm = np.hypot(dx, dy)

    if norm <= EPSILON:
        raise ValueError("Panjang vektor terlalu kecil")

    cosine = np.clip(
        -dy / norm,
        -1.0,
        1.0
    )

    angle = np.degrees(
        np.arccos(cosine)
    )

    return float(angle)


# ==================================================
# EKSTRAKSI 3 FITUR
# ==================================================

def extract_three_features(world_landmarks):

    landmarks = np.asarray(
        world_landmarks,
        dtype=np.float64
    )

    if landmarks.shape != (33, 3):
        raise ValueError(
            "World landmarks harus memiliki shape (33, 3)"
        )

    ear = landmarks[RIGHT_EAR]
    shoulder = landmarks[RIGHT_SHOULDER]
    hip = landmarks[RIGHT_HIP]

    selected = np.array([
        ear,
        shoulder,
        hip
    ])

    if not np.isfinite(selected).all():
        raise ValueError(
            "Landmark mengandung NaN atau infinity"
        )

    offset = float(
        abs(ear[0] - hip[0])
    )

    neck_inclination = vertical_angle(
        shoulder,
        ear
    )

    torso_inclination = vertical_angle(
        hip,
        shoulder
    )

    return {
        "offset": offset,
        "neck_inclination": neck_inclination,
        "torso_inclination": torso_inclination
    }


# ==================================================
# UNIT TEST
# ==================================================

if __name__ == "__main__":

    print("=== UNIT TEST EKSTRAKSI FITUR ===")

    landmarks = np.zeros((33, 3))

    # TEST 1: Posisi vertikal sempurna

    landmarks[RIGHT_EAR] = [0, -0.6, 0]
    landmarks[RIGHT_SHOULDER] = [0, -0.4, 0]
    landmarks[RIGHT_HIP] = [0, 0, 0]

    result = extract_three_features(landmarks)

    print("\nTEST 1:", result)

    np.testing.assert_allclose(
        list(result.values()),
        [0, 0, 0],
        atol=1e-8
    )

    # TEST 2: Kemiringan 45 derajat

    landmarks[RIGHT_EAR] = [0.4, -0.4, 0]
    landmarks[RIGHT_SHOULDER] = [0.2, -0.2, 0]
    landmarks[RIGHT_HIP] = [0, 0, 0]

    result = extract_three_features(landmarks)

    print("\nTEST 2:", result)

    np.testing.assert_allclose(
        list(result.values()),
        [0.4, 45, 45],
        atol=1e-8
    )

    # TEST 3: Kemiringan berlawanan arah

    landmarks[RIGHT_EAR] = [-0.4, -0.4, 0]
    landmarks[RIGHT_SHOULDER] = [-0.2, -0.2, 0]
    landmarks[RIGHT_HIP] = [0, 0, 0]

    result = extract_three_features(landmarks)

    print("\nTEST 3:", result)

    np.testing.assert_allclose(
        list(result.values()),
        [0.4, 45, 45],
        atol=1e-8
    )

    # TEST 4: Vektor tidak valid

    invalid_landmarks = np.zeros((33, 3))

    try:
        extract_three_features(invalid_landmarks)

    except ValueError as error:
        print("\nTEST 4: Error berhasil ditangani")
        print(error)

    else:
        raise AssertionError(
            "Vektor tidak valid seharusnya ditolak"
        )

    print("\n=== HASIL UNIT TEST ===")
    print("STATUS: LULUS")
    print("Seluruh unit test berhasil.")

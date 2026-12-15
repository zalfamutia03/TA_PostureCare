
// ==================================================
// 1. KONFIGURASI FITUR ADAPTASI ALIGN
// ==================================================

export const RIGHT_EAR = 8;
export const RIGHT_SHOULDER = 12;
export const RIGHT_HIP = 24;

export const FEATURE_NAMES = Object.freeze([
    "offset",
    "neck_inclination",
    "torso_inclination"
]);

const EPSILON = 1e-12;


// ==================================================
// 2. VALIDASI LANDMARK
// ==================================================

function validateLandmark(point, name) {

    if (!point) {
        throw new Error(
            `Landmark ${name} tidak ditemukan`
        );
    }

    if (![point.x, point.y, point.z]
        .every(Number.isFinite)) {

        throw new Error(
            `Landmark ${name} tidak valid`
        );
    }

}


// ==================================================
// 3. SUDUT TERHADAP VERTIKAL KE ATAS
// ==================================================

export function verticalAngle(start, end) {

    const dx = end.x - start.x;
    const dy = end.y - start.y;

    const norm = Math.hypot(dx, dy);

    if (!Number.isFinite(norm) || norm <= EPSILON) {

        throw new Error(
            "Panjang vektor terlalu kecil atau tidak valid"
        );

    }

    const cosine = Math.max(
        -1,
        Math.min(1, -dy / norm)
    );

    const angle = Math.acos(cosine)
        * (180 / Math.PI);

    return angle;

}


// ==================================================
// 4. EKSTRAKSI TIGA FITUR
// ==================================================

export function extractThreeFeatures(
    worldLandmarks
) {

    if (!Array.isArray(worldLandmarks)
        || worldLandmarks.length !== 33) {

        throw new Error(
            "World landmarks harus berjumlah 33"
        );

    }

    const ear = worldLandmarks[RIGHT_EAR];
    const shoulder = worldLandmarks[RIGHT_SHOULDER];
    const hip = worldLandmarks[RIGHT_HIP];

    validateLandmark(ear, "right ear");

    validateLandmark(shoulder, "right shoulder");

    validateLandmark(hip, "right hip");

    const offset = Math.abs(
        ear.x - hip.x
    );

    const neckInclination = verticalAngle(
        shoulder,
        ear
    );

    const torsoInclination = verticalAngle(
        hip,
        shoulder
    );

    const features = {

        offset: offset,

        neck_inclination: neckInclination,

        torso_inclination: torsoInclination

    };

    if (!Object.values(features)
        .every(Number.isFinite)) {

        throw new Error(
            "Hasil ekstraksi fitur tidak valid"
        );

    }

    return features;

}


import assert from "node:assert/strict";

import {
    extractThreeFeatures,
    RIGHT_EAR,
    RIGHT_SHOULDER,
    RIGHT_HIP,
    FEATURE_NAMES
} from "./feature_extraction.mjs";


// ==================================================
// KONFIGURASI
// ==================================================

const TOLERANCE = 1e-8;

let passed = 0;


function createLandmarks() {

    return Array.from(
        { length: 33 },
        () => ({ x: 0, y: 0, z: 0 })
    );

}


function assertFeatures(actual, expected) {

    assert.deepEqual(
        Object.keys(actual),
        FEATURE_NAMES
    );

    FEATURE_NAMES.forEach((name, index) => {

        const difference = Math.abs(
            actual[name] - expected[index]
        );

        assert.ok(
            difference <= TOLERANCE,
            `Fitur ${name} tidak sesuai`
        );

    });

}


console.log(
    "=== UNIT TEST EKSTRAKSI FITUR JAVASCRIPT ==="
);


// ==================================================
// TEST 1: POSTUR VERTIKAL
// ==================================================

let landmarks = createLandmarks();

landmarks[RIGHT_EAR] = {
    x: 0, y: -0.6, z: 0
};

landmarks[RIGHT_SHOULDER] = {
    x: 0, y: -0.4, z: 0
};

let result = extractThreeFeatures(landmarks);

assertFeatures(result, [0, 0, 0]);

console.log("\nTEST 1: LULUS");
console.log(result);

passed++;


// ==================================================
// TEST 2: KEMIRINGAN 45 DERAJAT
// ==================================================

landmarks = createLandmarks();

landmarks[RIGHT_EAR] = {
    x: 0.4, y: -0.4, z: 0
};

landmarks[RIGHT_SHOULDER] = {
    x: 0.2, y: -0.2, z: 0
};

result = extractThreeFeatures(landmarks);

assertFeatures(result, [0.4, 45, 45]);

console.log("\nTEST 2: LULUS");
console.log(result);

passed++;


// ==================================================
// TEST 3: KEMIRINGAN BERLAWANAN ARAH
// ==================================================

landmarks = createLandmarks();

landmarks[RIGHT_EAR] = {
    x: -0.4, y: -0.4, z: 0
};

landmarks[RIGHT_SHOULDER] = {
    x: -0.2, y: -0.2, z: 0
};

result = extractThreeFeatures(landmarks);

assertFeatures(result, [0.4, 45, 45]);

console.log("\nTEST 3: LULUS");
console.log(result);

passed++;


// ==================================================
// TEST 4: VEKTOR TIDAK VALID
// ==================================================

assert.throws(
    () => extractThreeFeatures(
        createLandmarks()
    ),
    /Panjang vektor/
);

console.log("\nTEST 4: LULUS");
console.log("Vektor tidak valid ditolak");

passed++;


// ==================================================
// TEST 5: JUMLAH LANDMARK SALAH
// ==================================================

assert.throws(
    () => extractThreeFeatures([]),
    /33/
);

console.log("\nTEST 5: LULUS");
console.log("Jumlah landmark salah ditolak");

passed++;


// ==================================================
// TEST 6: LANDMARK NAN
// ==================================================

landmarks = createLandmarks();

landmarks[RIGHT_EAR].x = NaN;

assert.throws(
    () => extractThreeFeatures(landmarks),
    /tidak valid/
);

console.log("\nTEST 6: LULUS");
console.log("Landmark NaN ditolak");

passed++;


// ==================================================
// TEST 7: LANDMARK INFINITY
// ==================================================

landmarks = createLandmarks();

landmarks[RIGHT_SHOULDER].y = Infinity;

assert.throws(
    () => extractThreeFeatures(landmarks),
    /tidak valid/
);

console.log("\nTEST 7: LULUS");
console.log("Landmark infinity ditolak");

passed++;


// ==================================================
// TEST 8: LANDMARK TIDAK TERSEDIA
// ==================================================

landmarks = createLandmarks();

landmarks[RIGHT_HIP] = null;

assert.throws(
    () => extractThreeFeatures(landmarks),
    /tidak ditemukan/
);

console.log("\nTEST 8: LULUS");
console.log("Landmark kosong ditolak");

passed++;


// ==================================================
// KESIMPULAN
// ==================================================

console.log("\n=== HASIL UNIT TEST ===");

console.log(`Pengujian lulus: ${passed}/8`);

assert.equal(passed, 8);

console.log("STATUS: LULUS");

console.log(
    "Seluruh unit test JavaScript berhasil."
);

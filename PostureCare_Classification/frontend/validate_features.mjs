
import fs from "node:fs";
import assert from "node:assert/strict";

import { performance } from "node:perf_hooks";

import {
    extractThreeFeatures,
    FEATURE_NAMES
} from "./feature_extraction.mjs";


// ==================================================
// 1. KONFIGURASI
// ==================================================

const BASE_URL = "http://127.0.0.1:8000";

const TOLERANCE = 1e-8;

const MODEL_VERSION = "svc-3features-v1";

const CLASS_MAPPING = {

    0: "tegak",
    1: "membungkuk",
    2: "condong_kiri",
    3: "condong_kanan"

};

const inputPath = new URL(
    "../tests/feature_test_samples.json",
    import.meta.url
);

const outputPath = new URL(
    "../tests/feature_validation_js_report.json",
    import.meta.url
);

const resultsPath = new URL(
    "../tests/hasil_validasi_fitur_javascript.json",
    import.meta.url
);


// ==================================================
// 2. LOAD DATA
// ==================================================

const samples = JSON.parse(
    fs.readFileSync(inputPath, "utf8")
);

assert.equal(samples.length, 1274);

assert.equal(
    new Set(
        samples.map(s => s.master_id)
    ).size,
    1274
);

console.log("=== VALIDASI DATA ===");
console.log("Jumlah sampel:", samples.length);


// ==================================================
// 3. EKSTRAKSI FITUR JAVASCRIPT
// ==================================================

const statistics = {};

for (const name of FEATURE_NAMES) {

    statistics[name] = {

        max_difference_colab: 0,

        max_difference_python: 0,

        sum_difference_colab: 0,

        sum_difference_python: 0,

        passed_colab: 0,

        passed_python: 0

    };

}

const featureResults = [];

for (const sample of samples) {

    const features = extractThreeFeatures(
        sample.world_landmarks
    );

    for (const name of FEATURE_NAMES) {

        const errorColab = Math.abs(

            features[name]
            - sample.reference_features[name]

        );

        const errorPython = Math.abs(

            features[name]
            - sample.python_features[name]

        );

        const stat = statistics[name];

        stat.max_difference_colab = Math.max(
            stat.max_difference_colab,
            errorColab
        );

        stat.max_difference_python = Math.max(
            stat.max_difference_python,
            errorPython
        );

        stat.sum_difference_colab += errorColab;
        stat.sum_difference_python += errorPython;

        if (errorColab <= TOLERANCE) {

            stat.passed_colab++;

        }

        if (errorPython <= TOLERANCE) {

            stat.passed_python++;

        }

    }

    featureResults.push({

        master_id: sample.master_id,

        label_4kelas: sample.label_4kelas,

        features: features,

        expected_prediction: sample.expected_prediction

    });

}


// ==================================================
// 4. PERBANDINGAN FITUR
// ==================================================

console.log("\n=== JAVASCRIPT VS PYTHON DAN COLAB ===");

let featurePassed = true;

for (const name of FEATURE_NAMES) {

    const stat = statistics[name];

    stat.mean_difference_colab = (
        stat.sum_difference_colab / samples.length
    );

    stat.mean_difference_python = (
        stat.sum_difference_python / samples.length
    );

    console.log("\nFitur:", name);

    console.log(
        "Max difference Colab:",
        stat.max_difference_colab.toExponential(12)
    );

    console.log(
        "Max difference Python:",
        stat.max_difference_python.toExponential(12)
    );

    console.log(
        `Sesuai Colab: ${stat.passed_colab}/1274`
    );

    console.log(
        `Sesuai Python: ${stat.passed_python}/1274`
    );

    if (

        stat.passed_colab !== samples.length

        || stat.passed_python !== samples.length

    ) {

        featurePassed = false;

    }

}

assert.ok(
    featurePassed,
    "Konsistensi fitur belum lulus"
);


// ==================================================
// 5. HEALTH CHECK API
// ==================================================

const healthResponse = await fetch(

    `${BASE_URL}/health`,

    {
        signal: AbortSignal.timeout(10000)
    }

);

assert.equal(healthResponse.status, 200);

const health = await healthResponse.json();

assert.equal(health.status, "ready");

assert.equal(
    health.model_version,
    MODEL_VERSION
);

console.log("\n=== HEALTH CHECK API ===");
console.log("STATUS: LULUS");


// ==================================================
// 6. PREDIKSI MELALUI FASTAPI
// ==================================================

console.log("\n=== TESTING JAVASCRIPT KE API ===");

let matchingPredictions = 0;
let correctPredictions = 0;

for (let i = 0; i < featureResults.length; i++) {

    const sample = featureResults[i];

    const start = performance.now();

    const response = await fetch(

        `${BASE_URL}/predict`,

        {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify(
                sample.features
            ),

            signal: AbortSignal.timeout(10000)

        }

    );

    assert.equal(
        response.status,
        200,
        `Request gagal pada sampel ${i}`
    );

    const prediction = await response.json();

    const latency = performance.now() - start;

    assert.equal(prediction.status, "success");

    assert.equal(
        prediction.model_version,
        MODEL_VERSION
    );

    assert.ok(
        Number.isInteger(prediction.prediction)
    );

    assert.ok(
        [0, 1, 2, 3].includes(
            prediction.prediction
        )
    );

    assert.equal(
        prediction.posture,
        CLASS_MAPPING[prediction.prediction]
    );

    sample.api_prediction = prediction.prediction;

    sample.latency_ms = latency;

    sample.match = (

        sample.api_prediction
        === sample.expected_prediction

    );

    if (sample.match) {

        matchingPredictions++;

    }

    if (

        sample.api_prediction
        === sample.label_4kelas

    ) {

        correctPredictions++;

    }

    if ((i + 1) % 100 === 0) {

        console.log(
            `Progress: ${i + 1}/1274`
        );

    }

}

console.log("Progress: 1274/1274");


// ==================================================
// 7. HASIL AKHIR
// ==================================================

const consistency = (

    matchingPredictions / samples.length

) * 100;

const accuracy = (

    correctPredictions / samples.length

) * 100;

const passed = (

    featurePassed

    && matchingPredictions === 1274

    && correctPredictions === 948

);

const report = {

    total_samples: samples.length,

    total_feature_values: samples.length * 3,

    tolerance: TOLERANCE,

    feature_comparison: statistics,

    matching_predictions: matchingPredictions,

    different_predictions: (
        samples.length - matchingPredictions
    ),

    consistency_percent: consistency,

    correct_predictions: correctPredictions,

    accuracy_percent: accuracy,

    status: passed ? "LULUS" : "GAGAL"

};

fs.writeFileSync(

    outputPath,

    JSON.stringify(report, null, 2)

);

fs.writeFileSync(

    resultsPath,

    JSON.stringify(featureResults, null, 2)

);

console.log("\n=== KESIMPULAN VALIDASI ===");

console.log("Total sampel:", samples.length);

console.log(
    "Prediksi identik:",
    matchingPredictions
);

console.log(
    "Prediksi berbeda:",
    samples.length - matchingPredictions
);

console.log(
    `Konsistensi: ${consistency.toFixed(4)}%`
);

console.log(
    "Prediksi benar:",
    correctPredictions
);

console.log(
    `Accuracy: ${accuracy.toFixed(4)}%`
);

console.log("STATUS:", report.status);

assert.ok(
    passed,
    "Validasi akhir belum lulus"
);

console.log("Hasil pengujian berhasil disimpan.");

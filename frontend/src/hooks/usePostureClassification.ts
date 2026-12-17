import {
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";

import {
  extractThreeFeatures,
  RIGHT_EAR,
  RIGHT_SHOULDER,
  RIGHT_HIP,
} from "../lib/featureExtraction";

import type {
  WorldLandmark,
} from "../lib/featureExtraction";

import {
  predictPosture,
  ApiError,
} from "../services/api";

import type {
  ClassificationResponse,
} from "../services/api";

// ==============================
// CONFIGURATION
// ==============================

const PREDICTION_INTERVAL_MS = 500;
const MIN_VISIBILITY = 0.5;
const REQUEST_TIMEOUT_MS = 3000;

export type ClassificationStatus =
  | "idle"
  | "waiting"
  | "predicting"
  | "detected"
  | "not_detected"
  | "error";

const EXPECTED_POSTURES = [
  "tegak",
  "membungkuk",
  "condong_kiri",
  "condong_kanan",
] as const;

// ==============================
// LANDMARK VALIDATION
// ==============================

function hasValidLandmarks(
  landmarks: readonly WorldLandmark[] | null,
): landmarks is readonly WorldLandmark[] {
  if (!landmarks || landmarks.length !== 33) {
    return false;
  }

  return [
    RIGHT_EAR,
    RIGHT_SHOULDER,
    RIGHT_HIP,
  ].every((index) => {
    const point = landmarks[index];

    if (!point) return false;

    return (
      Number.isFinite(point.x) &&
      Number.isFinite(point.y) &&
      Number.isFinite(point.z) &&
      Number.isFinite(point.visibility) &&
      (point.visibility ?? 0) >= MIN_VISIBILITY
    );
  });
}

// ==============================
// RESPONSE VALIDATION
// ==============================

function isValidPrediction(
  result: ClassificationResponse,
): boolean {
  return (
    result != null &&
    result.status === "success" &&
    Number.isInteger(result.prediction) &&
    result.prediction >= 0 &&
    result.prediction <= 3 &&
    EXPECTED_POSTURES[result.prediction] ===
      result.posture &&
    typeof result.model_version === "string" &&
    result.model_version.trim().length > 0
  );
}

// ==============================
// CLASSIFICATION HOOK
// ==============================

export function usePostureClassification(
  enabled: boolean,
) {
  const [prediction, setPrediction] =
    useState<ClassificationResponse | null>(null);

  const [status, setStatus] =
    useState<ClassificationStatus>("idle");

  const [error, setError] = useState("");

  const enabledRef = useRef(false);
  const lastRequestRef = useRef(-Infinity);

  const controllerRef =
    useRef<AbortController | null>(null);

  const generationRef = useRef(0);

  // ==============================
  // CANCEL REQUEST
  // ==============================

  const cancelPrediction = useCallback(() => {
    generationRef.current += 1;

    controllerRef.current?.abort();
  }, []);

  // ==============================
  // RESET CLASSIFICATION
  // ==============================

  const resetClassification = useCallback(() => {
    cancelPrediction();

    lastRequestRef.current = -Infinity;

    setPrediction(null);
    setError("");
    setStatus(
      enabledRef.current ? "waiting" : "idle",
    );
  }, [cancelPrediction]);

  // ==============================
  // MONITORING LIFECYCLE
  // ==============================

  useEffect(() => {
    enabledRef.current = enabled;

    resetClassification();

    return () => {
      enabledRef.current = false;
      cancelPrediction();
    };
  }, [
    enabled,
    cancelPrediction,
    resetClassification,
  ]);

  // ==============================
  // PROCESS WORLD LANDMARKS
  // ==============================

  const processLandmarks = useCallback(
    async (
      landmarks: readonly WorldLandmark[] | null,
    ) => {
      if (!enabledRef.current) return;

      // Pengguna tidak terdeteksi atau
      // landmark yang dibutuhkan tidak valid.
      if (!hasValidLandmarks(landmarks)) {
        cancelPrediction();

        setPrediction(null);
        setError("");
        setStatus("not_detected");

        return;
      }

      // Hindari request yang bertumpuk.
      if (controllerRef.current) return;

      const now = performance.now();

      // Batasi frekuensi request prediksi.
      if (
        now - lastRequestRef.current <
        PREDICTION_INTERVAL_MS
      ) {
        return;
      }

      let features;

      try {
        features = extractThreeFeatures(landmarks);
      } catch {
        cancelPrediction();

        setPrediction(null);
        setError("");
        setStatus("not_detected");

        return;
      }

      lastRequestRef.current = now;

      const controller = new AbortController();

      controllerRef.current = controller;

      const generation = generationRef.current;

      let timedOut = false;

      const timeoutId = window.setTimeout(() => {
        timedOut = true;
        controller.abort();
      }, REQUEST_TIMEOUT_MS);

      setStatus("predicting");
      setError("");

      try {
        const result = await predictPosture(
          features,
          controller.signal,
        );

        // Abaikan respons dari kondisi
        // monitoring yang sudah berubah.
        if (
          !enabledRef.current ||
          controller.signal.aborted ||
          generation !== generationRef.current
        ) {
          return;
        }

        if (!isValidPrediction(result)) {
          throw new Error(
            "Respons klasifikasi tidak valid.",
          );
        }

        setPrediction(result);
        setStatus("detected");
      } catch (err) {
        if (
          !enabledRef.current ||
          generation !== generationRef.current
        ) {
          return;
        }

        if (
          controller.signal.aborted &&
          !timedOut
        ) {
          return;
        }

        setPrediction(null);
        setStatus("error");

        if (timedOut) {
          setError(
            "Server klasifikasi tidak merespons tepat waktu.",
          );
        } else if (err instanceof ApiError) {
          setError(err.message);
        } else if (err instanceof Error) {
          setError(err.message);
        } else {
          setError(
            "Terjadi gangguan saat klasifikasi postur.",
          );
        }
      } finally {
        window.clearTimeout(timeoutId);

        if (
          controllerRef.current === controller
        ) {
          controllerRef.current = null;
        }
      }
    },
    [cancelPrediction],
  );

  return {
    prediction,
    status,
    error,
    processLandmarks,
    resetClassification,
  };
}
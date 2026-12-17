
import { useEffect, useRef, useState } from 'react'
import type { RefObject } from 'react'
import {
  FilesetResolver,
  PoseLandmarker,
} from '@mediapipe/tasks-vision'

import type {
  WorldLandmark,
} from '../../lib/featureExtraction'

type LandmarkOverlayProps = {
  videoRef: RefObject<HTMLVideoElement | null>
  aktif: boolean
  tampilkan: boolean
  onWorldLandmarks?: (
    landmarks: readonly WorldLandmark[] | null
  ) => void
}

// Landmark kepala, wajah, bahu, dan lengan.
const UPPER_BODY = [
  0, 1, 2, 3, 4, 5, 6, 7, 8,
  9, 10, 11, 12, 13, 14, 15, 16,
]

const KONEKSI_UPPER_BODY = [
  [0, 1],
  [1, 2],
  [2, 3],
  [3, 7],
  [0, 4],
  [4, 5],
  [5, 6],
  [6, 8],
  [9, 10],
  [11, 12],
  [11, 13],
  [13, 15],
  [12, 14],
  [14, 16],
]

const MIN_VISIBILITY = 0.5

// Maksimal 10 deteksi per detik.
const DETECTION_INTERVAL_MS = 100

// Log diagnostik maksimal setiap 2 detik.
const DEBUG_INTERVAL_MS = 2000
const DEBUG_MODE = import.meta.env.DEV

function LandmarkOverlay({
  videoRef,
  aktif,
  tampilkan,
  onWorldLandmarks,
}: LandmarkOverlayProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const callbackRef = useRef(onWorldLandmarks)

  const [pesanError, setPesanError] = useState('')
  const [memuat, setMemuat] = useState(false)

  useEffect(() => {
    callbackRef.current = onWorldLandmarks
  }, [onWorldLandmarks])

  useEffect(() => {
    if (!aktif) return

    let dibatalkan = false
    let animationId = 0
    let waktuVideoTerakhir = -1
    let waktuDeteksiTerakhir = -Infinity
    let waktuDebugTerakhir = -Infinity
    let detector: PoseLandmarker | null = null

    function bersihkanCanvas() {
      const canvas = canvasRef.current
      const ctx = canvas?.getContext('2d')

      if (canvas && ctx) {
        ctx.clearRect(
          0,
          0,
          canvas.width,
          canvas.height
        )
      }
    }

    function deteksi() {
      if (dibatalkan || !detector) return

      const video = videoRef.current
      const canvas = canvasRef.current
      const sekarang = performance.now()

      try {
        if (
          !video ||
          video.readyState < 2 ||
          video.videoWidth === 0 ||
          video.videoHeight === 0
        ) {
          callbackRef.current?.(null)
          bersihkanCanvas()
        } else if (
          video.currentTime !== waktuVideoTerakhir &&
          sekarang - waktuDeteksiTerakhir >=
            DETECTION_INTERVAL_MS
        ) {
          waktuVideoTerakhir = video.currentTime
          waktuDeteksiTerakhir = sekarang

          // Deteksi tetap berjalan meskipun
          // visualisasi landmark dimatikan.
          const hasil = detector.detectForVideo(
            video,
            sekarang
          )

          const worldLandmarks =
            hasil.worldLandmarks[0] ?? null

          callbackRef.current?.(worldLandmarks)

          // Diagnostik sementara untuk pengujian.
          if (
            DEBUG_MODE &&
            sekarang - waktuDebugTerakhir >=
              DEBUG_INTERVAL_MS
          ) {
            waktuDebugTerakhir = sekarang

            console.debug('[PostureCare] Landmark', {
              jumlahLandmark:
                worldLandmarks?.length ?? 0,

              visibilityTelingaKanan:
                worldLandmarks?.[8]?.visibility ?? null,

              visibilityBahuKanan:
                worldLandmarks?.[12]?.visibility ?? null,

              visibilityPinggulKanan:
                worldLandmarks?.[24]?.visibility ?? null,

              durasiDeteksiMs: Number(
                (performance.now() - sekarang).toFixed(2)
              ),
            })
          }

          // Normalized landmarks untuk visualisasi.
          const landmarks = hasil.landmarks[0]

          if (canvas) {
            if (
              canvas.width !== video.videoWidth ||
              canvas.height !== video.videoHeight
            ) {
              canvas.width = video.videoWidth
              canvas.height = video.videoHeight
            }

            const ctx = canvas.getContext('2d')

            if (ctx) {
              ctx.clearRect(
                0,
                0,
                canvas.width,
                canvas.height
              )

              if (landmarks) {
                const titikValid = (index: number) => {
                  const titik = landmarks[index]

                  return (
                    titik &&
                    Number.isFinite(titik.x) &&
                    Number.isFinite(titik.y) &&
                    (titik.visibility ?? 1) >=
                      MIN_VISIBILITY &&
                    titik.x >= 0 &&
                    titik.x <= 1 &&
                    titik.y >= 0 &&
                    titik.y <= 1
                  )
                }

                const skala = canvas.width / 1280

                ctx.strokeStyle = '#20D9A1'
                ctx.lineWidth = Math.max(2, 3 * skala)
                ctx.lineCap = 'round'
                ctx.lineJoin = 'round'

                KONEKSI_UPPER_BODY.forEach(
                  ([awal, akhir]) => {
                    if (
                      !titikValid(awal) ||
                      !titikValid(akhir)
                    ) {
                      return
                    }

                    const a = landmarks[awal]
                    const b = landmarks[akhir]

                    ctx.beginPath()

                    ctx.moveTo(
                      a.x * canvas.width,
                      a.y * canvas.height
                    )

                    ctx.lineTo(
                      b.x * canvas.width,
                      b.y * canvas.height
                    )

                    ctx.stroke()
                  }
                )

                UPPER_BODY.forEach((index) => {
                  if (!titikValid(index)) return

                  const titik = landmarks[index]

                  ctx.beginPath()

                  ctx.arc(
                    titik.x * canvas.width,
                    titik.y * canvas.height,
                    Math.max(3, 4 * skala),
                    0,
                    Math.PI * 2
                  )

                  ctx.fillStyle = '#20D9A1'
                  ctx.fill()

                  ctx.strokeStyle = '#FFFFFF'
                  ctx.lineWidth = Math.max(1, skala)
                  ctx.stroke()
                })
              }
            }
          }
        }
      } catch (error) {
        console.error(
          'Deteksi landmark gagal:',
          error
        )

        callbackRef.current?.(null)

        bersihkanCanvas()

        setPesanError(
          'Deteksi landmark mengalami gangguan.'
        )

        return
      }

      animationId =
        window.requestAnimationFrame(deteksi)
    }

    async function mulaiDeteksi() {
      setMemuat(true)
      setPesanError('')

      try {
        const vision =
          await FilesetResolver.forVisionTasks(
            'https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision/wasm'
          )

        if (dibatalkan) return

        const model =
          await PoseLandmarker.createFromOptions(
            vision,
            {
              baseOptions: {
                modelAssetPath:
                  `${import.meta.env.BASE_URL}pose_landmarker_lite.task`,
                delegate: 'CPU',
              },
              runningMode: 'VIDEO',
              numPoses: 1,
              minPoseDetectionConfidence: 0.5,
              minPosePresenceConfidence: 0.5,
              minTrackingConfidence: 0.5,
            }
          )

        if (dibatalkan) {
          model.close()
          return
        }

        detector = model

        setMemuat(false)

        animationId =
          window.requestAnimationFrame(deteksi)
      } catch (error) {
        console.error(
          'Gagal memuat MediaPipe:',
          error
        )

        if (!dibatalkan) {
          callbackRef.current?.(null)

          setMemuat(false)

          setPesanError(
            'Model landmark gagal dimuat.'
          )
        }
      }
    }

    void mulaiDeteksi()

    return () => {
      dibatalkan = true

      window.cancelAnimationFrame(animationId)

      detector?.close()
      detector = null

      bersihkanCanvas()
    }
  }, [aktif, videoRef])

  return (
    <>
      <canvas
        ref={canvasRef}
        aria-hidden="true"
        className={`pointer-events-none absolute inset-0 h-full w-full -scale-x-100 object-cover ${
          aktif && tampilkan
            ? 'visible'
            : 'invisible'
        }`}
      />

      {aktif && tampilkan && memuat && (
        <div className="pointer-events-none absolute bottom-3 left-3 rounded-lg bg-[#173F35]/90 px-3 py-2 text-[11px] font-medium text-white">
          Memuat landmark...
        </div>
      )}

      {aktif && pesanError && (
        <div
          role="alert"
          className="pointer-events-none absolute bottom-3 left-3 right-3 rounded-lg bg-[#FFF1F1] px-3 py-2 text-[11px] font-medium text-[#A34F4F]"
        >
          {pesanError}
        </div>
      )}
    </>
  )
}

export default LandmarkOverlay

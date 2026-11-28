import { useEffect, useRef, useState } from 'react'
import type { RefObject } from 'react'
import {
  FilesetResolver,
  PoseLandmarker,
} from '@mediapipe/tasks-vision'

type LandmarkOverlayProps = {
  videoRef: RefObject<HTMLVideoElement | null>
  aktif: boolean
  tampilkan: boolean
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

function LandmarkOverlay({
  videoRef,
  aktif,
  tampilkan,
}: LandmarkOverlayProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null)

  const [pesanError, setPesanError] = useState('')
  const [memuat, setMemuat] = useState(false)

  useEffect(() => {
    if (!aktif) return

    let dibatalkan = false
    let animationId = 0
    let waktuVideoTerakhir = -1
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

      try {
        if (
          video &&
          canvas &&
          video.readyState >= 2 &&
          video.videoWidth > 0 &&
          video.videoHeight > 0 &&
          video.currentTime !== waktuVideoTerakhir
        ) {
          waktuVideoTerakhir = video.currentTime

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

            const hasil = detector.detectForVideo(
              video,
              performance.now()
            )

            const landmarks = hasil.landmarks[0]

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

              // Menggambar garis penghubung.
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

              // Menggambar titik landmark.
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
      } catch (error) {
        console.error('Deteksi landmark gagal:', error)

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

      {aktif && tampilkan && pesanError && (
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
import {
  useCallback,
  useEffect,
  useRef,
  useState,
} from 'react'

import type {
  CSSProperties,
  RefObject,
} from 'react'

import { createPortal } from 'react-dom'

import {
  Activity,
  Maximize2,
  PictureInPicture2,
  X,
} from 'lucide-react'

type MiniMonitoringProps = {
  videoRef: RefObject<HTMLVideoElement | null>
  aktif: boolean
  landmarkAktif: boolean
  durasiMonitoring: number
  dijeda: boolean
  sedangIstirahat: boolean
}

type DocumentPiP = {
  window?: Window | null
  requestWindow: (options: {
    width: number
    height: number
  }) => Promise<Window>
}

type WindowDenganPiP = Window & {
  documentPictureInPicture?: DocumentPiP
}

type MediaSessionKamera = MediaSession & {
  setCameraActive?: (
    aktif: boolean
  ) => void | Promise<void>
}

function ambilPiP() {
  return (window as WindowDenganPiP)
    .documentPictureInPicture
}

function formatWaktu(detik: number) {
  const nilai = Math.max(0, Math.floor(detik))

  const jam = Math.floor(nilai / 3600)
  const menit = Math.floor((nilai % 3600) / 60)
  const sisaDetik = nilai % 60

  return [jam, menit, sisaDetik]
    .map((angka) =>
      String(angka).padStart(2, '0')
    )
    .join(':')
}

const styleTombol: CSSProperties = {
  display: 'inline-flex',
  alignItems: 'center',
  justifyContent: 'center',
  width: 28,
  height: 28,
  padding: 0,
  border: 'none',
  borderRadius: 6,
  background: 'transparent',
  color: '#64748B',
  cursor: 'pointer',
}

const styleMedia: CSSProperties = {
  position: 'absolute',
  inset: 0,
  width: '100%',
  height: '100%',
  objectFit: 'cover',
  transform: 'scaleX(-1)',
}

function MiniMonitoring({
  videoRef,
  aktif,
  landmarkAktif,
  durasiMonitoring,
  dijeda,
  sedangIstirahat,
}: MiniMonitoringProps) {

  const pipRef = useRef<Window | null>(null)

  const miniVideoRef =
    useRef<HTMLVideoElement>(null)

  const miniCanvasRef =
    useRef<HTMLCanvasElement>(null)

  const sedangMembukaRef = useRef(false)
  const ditutupPenggunaRef = useRef(false)
  const aktifRef = useRef(aktif)
  const generasiRef = useRef(0)

  const [wadah, setWadah] =
    useState<HTMLDivElement | null>(null)

  const [pesanError, setPesanError] =
    useState('')

  const [terbuka, setTerbuka] =
    useState(false)

  const didukung = Boolean(ambilPiP())

  // ==========================================
  // MENUTUP MINI MONITORING
  // ==========================================

  const tutupMini = useCallback(
    (olehPengguna = false) => {

      if (olehPengguna) {
        ditutupPenggunaRef.current = true
      }

      generasiRef.current += 1

      const pip = pipRef.current

      pipRef.current = null

      if (pip && !pip.closed) {
        pip.close()
      }

      setWadah(null)
      setTerbuka(false)
    },
    []
  )

  // ==========================================
  // MEMBUKA MINI MONITORING
  // ==========================================

  const bukaMini = useCallback(
    async (otomatis = false) => {

      if (
        !aktifRef.current ||
        sedangMembukaRef.current
      ) {
        return
      }

      if (
        pipRef.current &&
        !pipRef.current.closed
      ) {
        return
      }

      if (
        otomatis &&
        ditutupPenggunaRef.current
      ) {
        console.info(
          '[PostureCare] PiP disembunyikan pengguna.'
        )
        return
      }

      const api = ambilPiP()

      if (!api) {
        if (!otomatis) {
          setPesanError(
            'Browser ini belum mendukung Mini Monitoring.'
          )
        }

        return
      }

      if (!otomatis) {
        ditutupPenggunaRef.current = false
      }

      sedangMembukaRef.current = true

      const generasi = ++generasiRef.current

      setPesanError('')

      try {

        // Dipanggil langsung dari Media Session
        // atau interaksi pengguna.

        const pip = await api.requestWindow({
          width: 320,
          height: 230,
        })

        if (
          !aktifRef.current ||
          generasi !== generasiRef.current
        ) {
          pip.close()
          return
        }

        pipRef.current = pip

        pip.document.title = 'PostureCare'

        Object.assign(
          pip.document.documentElement.style,
          {
            width: '100%',
            height: '100%',
            margin: '0',
            padding: '0',
            background: '#F7FAF8',
          }
        )

        Object.assign(
          pip.document.body.style,
          {
            width: '100%',
            height: '100%',
            margin: '0',
            padding: '0',
            overflow: 'hidden',
            background: '#F7FAF8',
            fontFamily:
              'Inter, Arial, sans-serif',
          }
        )

        const root =
          pip.document.createElement('div')

        root.id = 'posturecare-mini-root'

        Object.assign(root.style, {
          width: '100%',
          height: '100%',
        })

        pip.document.body.appendChild(root)

        pip.addEventListener(
          'pagehide',
          () => {

            if (pipRef.current !== pip) {
              return
            }

            pipRef.current = null

            setWadah(null)
            setTerbuka(false)

            console.info(
              '[PostureCare] Mini Monitoring ditutup.'
            )
          },
          { once: true }
        )

        setWadah(root)
        setTerbuka(true)

        console.info(
          '[PostureCare] Mini Monitoring berhasil dibuka.',
          otomatis ? 'Otomatis' : 'Manual'
        )

      } catch (error) {

        console.warn(
          '[PostureCare] Mini Monitoring gagal dibuka:',
          error
        )

        if (!otomatis) {
          setPesanError(
            'Mini Monitoring tidak dapat dibuka.'
          )
        }

      } finally {

        sedangMembukaRef.current = false

      }
    },
    []
  )

  // ==========================================
  // SINKRONISASI STATUS SESI
  // ==========================================

  useEffect(() => {

    aktifRef.current = aktif

    if (!aktif) {

      tutupMini()

      ditutupPenggunaRef.current = false

      setPesanError('')

    }

  }, [aktif, tutupMini])

  // ==========================================
  // AUTOMATIC PICTURE-IN-PICTURE
  // MEDIA SESSION API
  // ==========================================

  useEffect(() => {

    if (!aktif || !didukung) return

    if (!('mediaSession' in navigator)) {

      console.warn(
        '[PostureCare] Media Session API tidak tersedia.'
      )

      return
    }

    const video = videoRef.current

    const stream = video?.srcObject

    if (!(stream instanceof MediaStream)) {

      console.warn(
        '[PostureCare] Stream kamera belum tersedia.'
      )

      return
    }

    const trackKamera = stream
      .getVideoTracks()
      .find(
        (track) => track.readyState === 'live'
      )

    if (!trackKamera) {

      console.warn(
        '[PostureCare] Tidak ada track kamera aktif.'
      )

      return
    }

    console.info(
      '[PostureCare] Kamera aktif:',
      trackKamera.readyState
    )

    const mediaSession =
      navigator.mediaSession as MediaSessionKamera

    const action =
      'enterpictureinpicture' as MediaSessionAction

    let terdaftar = false

    // Metadata aplikasi.

    mediaSession.metadata = new MediaMetadata({
      title: 'PostureCare',
      artist: 'Live Monitoring',
      album: 'Posture Monitoring',
    })

    // Memberitahu browser bahwa media
    // monitoring sedang berjalan.

    mediaSession.playbackState = 'playing'

    // Sinkronisasi status kamera dengan
    // Media Session API.

    function sinkronkanKamera(
      kameraAktif: boolean
    ) {

      try {

        if (
          typeof mediaSession.setCameraActive
          === 'function'
        ) {

          Promise.resolve(
            mediaSession.setCameraActive(
              kameraAktif
            )
          )
            .then(() => {

              console.info(
                '[PostureCare] Media Session camera active:',
                kameraAktif
              )

            })
            .catch((error) => {

              console.warn(
                '[PostureCare] Sinkronisasi kamera gagal:',
                error
              )

            })

        } else {

          console.info(
            '[PostureCare] setCameraActive tidak tersedia.'
          )

        }

      } catch (error) {

        console.warn(
          '[PostureCare] Status kamera gagal diatur:',
          error
        )

      }
    }

    sinkronkanKamera(true)

    // Registrasi pemicu Automatic PiP.

    try {

      mediaSession.setActionHandler(
        action,
        () => {

          console.info(
            '[PostureCare] Automatic PiP dipanggil.'
          )

          if (!aktifRef.current) return

          if (ditutupPenggunaRef.current) {
            return
          }

          void bukaMini(true)

        }
      )

      terdaftar = true

      console.info(
        '[PostureCare] Automatic PiP berhasil terdaftar.'
      )

    } catch (error) {

      console.warn(
        '[PostureCare] Automatic PiP belum didukung:',
        error
      )

    }

    function kameraBerhenti() {

      sinkronkanKamera(false)

      mediaSession.playbackState = 'none'

      tutupMini(false)

    }

    trackKamera.addEventListener(
      'ended',
      kameraBerhenti
    )

    // Cleanup Media Session saat sesi selesai.

    return () => {

      trackKamera.removeEventListener(
        'ended',
        kameraBerhenti
      )

      if (terdaftar) {

        try {

          mediaSession.setActionHandler(
            action,
            null
          )

        } catch (error) {

          console.warn(
            '[PostureCare] Cleanup Media Session:',
            error
          )

        }

      }

      sinkronkanKamera(false)

      mediaSession.playbackState = 'none'

      mediaSession.metadata = null

    }

  }, [
    aktif,
    didukung,
    videoRef,
    bukaMini,
    tutupMini,
  ])

  // ==========================================
  // SINKRONISASI KAMERA MINI
  // ==========================================

  useEffect(() => {

    if (!wadah || !aktif) return

    const sumber = videoRef.current

    const videoMini = miniVideoRef.current

    if (!sumber || !videoMini) return

    // Menggunakan satu stream kamera.
    // Tidak meminta akses kamera baru.

    videoMini.srcObject = sumber.srcObject

    void videoMini.play().catch((error) => {

      console.warn(
        '[PostureCare] Video mini gagal diputar:',
        error
      )

    })

    return () => {

      videoMini.pause()

      videoMini.srcObject = null

    }

  }, [wadah, aktif, videoRef])

  // ==========================================
  // SINKRONISASI LANDMARK
  // ==========================================

  useEffect(() => {

    const pip = pipRef.current

    if (!wadah || !pip || !aktif) return

    let animationId = 0

    let berhenti = false

    function gambarLandmark() {

      if (berhenti || !pip || pip.closed) {
        return
      }

      const canvasMini =
        miniCanvasRef.current

      const canvasSumber =
        videoRef.current?.parentElement
          ?.querySelector('canvas')

      const ctx =
        canvasMini?.getContext('2d')

      if (canvasMini && ctx) {

        ctx.clearRect(
          0,
          0,
          canvasMini.width,
          canvasMini.height
        )

        if (
          landmarkAktif &&
          canvasSumber &&
          canvasSumber.width > 0 &&
          canvasSumber.height > 0
        ) {

          if (
            canvasMini.width !==
              canvasSumber.width ||
            canvasMini.height !==
              canvasSumber.height
          ) {

            canvasMini.width =
              canvasSumber.width

            canvasMini.height =
              canvasSumber.height

          }

          ctx.drawImage(
            canvasSumber,
            0,
            0,
            canvasMini.width,
            canvasMini.height
          )

        }

      }

      animationId =
        pip.requestAnimationFrame(
          gambarLandmark
        )

    }

    animationId =
      pip.requestAnimationFrame(
        gambarLandmark
      )

    return () => {

      berhenti = true

      if (!pip.closed) {

        pip.cancelAnimationFrame(
          animationId
        )

      }

    }

  }, [
    wadah,
    aktif,
    landmarkAktif,
    videoRef,
  ])

  // ==========================================
  // CLEANUP HALAMAN
  // ==========================================

  useEffect(() => {

    return () => {

      aktifRef.current = false

      generasiRef.current += 1

      const pip = pipRef.current

      pipRef.current = null

      if (pip && !pip.closed) {

        pip.close()

      }

    }

  }, [])

  // ==========================================
  // KEMBALI KE HALAMAN UTAMA
  // ==========================================

  function kembaliKeMonitoring() {

    window.focus()

    tutupMini(false)

  }

  const status = sedangIstirahat
    ? 'ISTIRAHAT'
    : dijeda
      ? 'JEDA'
      : 'LIVE'

  return (
    <>

      {/* TOMBOL MINI MONITORING MANUAL */}

      {aktif && (
        <div className="mt-3">

          <button
            type="button"
            disabled={!didukung}
            onClick={() => {

              if (terbuka) {

                tutupMini(true)

              } else {

                void bukaMini(false)

              }

            }}
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl border border-[#DDE9E2] bg-white px-4 py-3 text-[12px] font-semibold text-[#177D68] transition hover:bg-[#E5F3EF] disabled:cursor-not-allowed disabled:opacity-50"
          >

            <PictureInPicture2 size={16} />

            {terbuka
              ? 'Tutup Mini Monitoring'
              : 'Mini Monitoring'}

          </button>

          {!didukung && (
            <p className="mt-2 text-[11px] text-[#94A3B8]">
              Gunakan browser yang mendukung
              Document Picture-in-Picture.
            </p>
          )}

          {pesanError && (
            <p
              role="alert"
              className="mt-2 text-[11px] text-[#A34F4F]"
            >
              {pesanError}
            </p>
          )}

        </div>
      )}

      {/* FLOATING MINI MONITORING */}

      {wadah &&
        createPortal(
          <div
            style={{
              display: 'flex',
              flexDirection: 'column',
              width: '100%',
              height: '100%',
              overflow: 'hidden',
              background: '#FFFFFF',
              color: '#1F2933',
              boxSizing: 'border-box',
            }}
          >

            {/* HEADER */}

            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent:
                  'space-between',
                padding: '8px 10px',
                borderBottom:
                  '1px solid #E2EBE6',
                flexShrink: 0,
              }}
            >

              <div
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 6,
                  color: '#177D68',
                }}
              >

                <Activity size={16} />

                <span
                  style={{
                    fontSize: 12,
                    fontWeight: 600,
                  }}
                >
                  PostureCare
                </span>

              </div>

              <div
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 3,
                }}
              >

                <button
                  type="button"
                  title="Kembali ke monitoring"
                  aria-label="Kembali ke monitoring"
                  style={styleTombol}
                  onClick={
                    kembaliKeMonitoring
                  }
                >
                  <Maximize2 size={14} />
                </button>

                <button
                  type="button"
                  title="Tutup mini monitoring"
                  aria-label="Tutup mini monitoring"
                  style={styleTombol}
                  onClick={() =>
                    tutupMini(true)
                  }
                >
                  <X size={17} />
                </button>

              </div>

            </div>

            {/* AREA KAMERA */}

            <div
              style={{
                position: 'relative',
                flex: 1,
                minHeight: 0,
                overflow: 'hidden',
                background: '#EAF2EF',
              }}
            >

              <video
                ref={miniVideoRef}
                autoPlay
                playsInline
                muted
                style={styleMedia}
              />

              {/* LANDMARK */}

              <canvas
                ref={miniCanvasRef}
                aria-hidden="true"
                style={{
                  ...styleMedia,
                  pointerEvents: 'none',
                  visibility: landmarkAktif
                    ? 'visible'
                    : 'hidden',
                }}
              />

              {/* INDIKATOR LIVE */}

              <div
                style={{
                  position: 'absolute',
                  top: 9,
                  left: 9,
                  display: 'flex',
                  alignItems: 'center',
                  gap: 5,
                  padding: '5px 8px',
                  borderRadius: 6,
                  background:
                    'rgba(23, 63, 53, 0.9)',
                  color: '#FFFFFF',
                  fontSize: 10,
                  fontWeight: 600,
                }}
              >

                <span
                  style={{
                    width: 6,
                    height: 6,
                    borderRadius: '50%',
                    background:
                      dijeda ||
                      sedangIstirahat
                        ? '#D9A44C'
                        : '#6DE0A9',
                  }}
                />

                {status}

              </div>

              {/* DURASI MONITORING */}

              <div
                style={{
                  position: 'absolute',
                  bottom: 9,
                  right: 9,
                  padding: '5px 9px',
                  borderRadius: 6,
                  background:
                    'rgba(23, 63, 53, 0.9)',
                  color: '#FFFFFF',
                  fontSize: 12,
                  fontWeight: 600,
                  fontVariantNumeric:
                    'tabular-nums',
                }}
              >

                {formatWaktu(
                  durasiMonitoring
                )}

              </div>

              {/* OVERLAY JEDA DAN ISTIRAHAT */}

              {(dijeda ||
                sedangIstirahat) && (
                <div
                  style={{
                    position: 'absolute',
                    inset: 0,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent:
                      'center',
                    background:
                      'rgba(16, 45, 38, 0.45)',
                    color: '#FFFFFF',
                    fontSize: 13,
                    fontWeight: 600,
                    pointerEvents: 'none',
                  }}
                >
                  {sedangIstirahat
                    ? 'Sedang Istirahat'
                    : 'Monitoring Dijeda'}
                </div>
              )}

            </div>

          </div>,
          wadah
        )}

    </>
  )
}

export default MiniMonitoring
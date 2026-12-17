import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Activity,
  ArrowRight,
  Camera,
  CameraOff,
  ChevronDown,
  ChevronUp,
  CircleStop,
  Clock3,
  Coffee,
  Info,
  Pause,
  Play,
  Timer,
} from 'lucide-react'

import PopupIstirahat from '../components/modals/PopupIstirahat'
import LandmarkOverlay from '../components/monitoring/LandmarkOverlay'
import MiniMonitoring from '../components/monitoring/MiniMonitoring'
import { startMonitoring, endMonitoring, ApiError } from '../services/api'
import { usePostureClassification } from '../hooks/usePostureClassification'
import { mapClassificationPosture, POSTURE_INFO } from '../lib/postureMapping'

// Durasi istirahat sementara untuk pengujian UI.
const DURASI_ISTIRAHAT = 60

const PILIHAN_ISTIRAHAT = [
  ...Array.from({ length: 12 }, (_, index) => ({
    label: `${(index + 1) * 5} menit`,
    nilai: (index + 1) * 5 * 60,
  })),
  { label: 'Tanpa pengingat', nilai: 0 },
]

const daftarPostur = [
  { nama: 'Tegak', warna: '#177D68' },
  { nama: 'Membungkuk ke Depan', warna: '#D18B57' },
  { nama: 'Condong ke Kiri', warna: '#D18B57' },
  { nama: 'Condong ke Kanan', warna: '#D18B57' },
]

type FaseMonitoring =
  | 'siap'
  | 'monitoring'
  | 'jeda'
  | 'istirahat'

function formatWaktu(detik: number) {
  const nilai = Math.max(0, Math.floor(detik))
  const jam = Math.floor(nilai / 3600)
  const menit = Math.floor((nilai % 3600) / 60)
  const sisaDetik = nilai % 60

  return [jam, menit, sisaDetik]
    .map((angka) => String(angka).padStart(2, '0'))
    .join(':')
}

function formatMenitDetik(detik: number) {
  const nilai = Math.max(0, Math.floor(detik))
  const menit = Math.floor(nilai / 60)
  const sisaDetik = nilai % 60

  return `${String(menit).padStart(2, '0')}:${String(
    sisaDetik
  ).padStart(2, '0')}`
}

function HeaderBackground() {
  return (
    <div
      aria-hidden="true"
      className="pointer-events-none absolute inset-0 overflow-hidden"
    >
      <div
        className="absolute inset-0"
        style={{
          background:
            'linear-gradient(110deg, #FBFDFC 0%, #F5FAF7 55%, #E8F5EE 100%)',
        }}
      />

      <svg
        viewBox="0 0 800 300"
        preserveAspectRatio="xMidYMid slice"
        className="absolute -right-12 -top-24 h-[260%] w-[48%] opacity-[0.22]"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
      >
        {Array.from({ length: 7 }, (_, index) => {
          const offset = index * 28

          return (
            <path
              key={index}
              d={`
                M ${530 + offset} -100
                C ${270 + offset} 35,
                  ${300 + offset} 150,
                  ${470 + offset} 260
                C ${620 + offset} 360,
                  ${630 + offset} 440,
                  ${560 + offset} 540
              `}
              stroke="#80BFA3"
              strokeWidth="1.4"
            />
          )
        })}
      </svg>
    </div>
  )
}

function LiveMonitoring() {
  const navigate = useNavigate()

  const videoRef = useRef<HTMLVideoElement>(null)
  const streamRef = useRef<MediaStream | null>(null)
  const permintaanRef = useRef(0)
  const sesiAktifRef = useRef(false)
  const selesaiRef = useRef(false)
  const sessionIdRef = useRef<number | null>(null)
  const breakCountRef = useRef(0)
  const memulaiRef = useRef(false)

  const faseRef = useRef<FaseMonitoring>('siap')
  const durasiMonitoringRef = useRef(0)
  const durasiIstirahatRef = useRef(0)
  const sisaIstirahatRef = useRef(DURASI_ISTIRAHAT)
  const pengingatBerikutnyaRef = useRef(30 * 60)

  const [fase, setFase] = useState<FaseMonitoring>('siap')
  const [memulai, setMemulai] = useState(false)
  const [menyelesaikan, setMenyelesaikan] = useState(false)
  const [pesanError, setPesanError] = useState('')

  const [intervalIstirahat, setIntervalIstirahat] =
    useState(30 * 60)

  const [durasiMonitoring, setDurasiMonitoring] = useState(0)
  const [durasiIstirahat, setDurasiIstirahat] = useState(0)
  const [sisaIstirahat, setSisaIstirahat] =
    useState(DURASI_ISTIRAHAT)

  const [pengingatBerikutnya, setPengingatBerikutnya] =
    useState(30 * 60)

  const [detailTerbuka, setDetailTerbuka] = useState(true)

  // Toggle hanya mengatur tampilan landmark.
  // Tidak menghentikan kamera atau pose estimation.
  const [landmarkAktif, setLandmarkAktif] = useState(true)

  const aktif = fase !== 'siap'
  const sedangBerjalan = fase === 'monitoring'
  const dijeda = fase === 'jeda'
  const sedangIstirahat = fase === 'istirahat'

  const { prediction, status, error: classificationError,
    processLandmarks, resetClassification } =
    usePostureClassification(sedangBerjalan && !menyelesaikan)

  const posturSaatIni = sedangBerjalan && prediction &&
    (status === 'detected' || status === 'predicting')
    ? POSTURE_INFO[mapClassificationPosture(prediction.posture)]
    : null

  const judulPostur = !aktif ? 'Belum Dimulai'
    : sedangIstirahat ? 'Sedang Istirahat'
    : dijeda ? 'Monitoring Dijeda'
    : posturSaatIni ? posturSaatIni.label
    : status === 'not_detected' ? 'Postur Tidak Terdeteksi'
    : status === 'error' ? 'Klasifikasi Terganggu'
    : 'Mendeteksi Postur...'

  const labelStatus = !aktif ? 'Standby'
    : !sedangBerjalan ? 'Dijeda'
    : posturSaatIni ? (posturSaatIni.isGood ? 'Baik' : 'Perlu diperbaiki')
    : status === 'error' ? 'Gangguan'
    : status === 'not_detected' ? 'Tidak terdeteksi'
    : 'Memproses'

  const deskripsiPostur = !aktif
    ? 'Mulai sesi untuk mengaktifkan kamera dan timer monitoring.'
    : !sedangBerjalan ? 'Klasifikasi dihentikan sementara.'
    : posturSaatIni ? (posturSaatIni.isGood
        ? 'Pertahankan posisi duduk yang baik.'
        : 'Sesuaikan posisi duduk kembali ke posisi tegak.')
    : status === 'error' ? classificationError
    : status === 'not_detected'
      ? 'Pastikan telinga, bahu, dan pinggul kanan terlihat jelas.'
      : 'Menunggu hasil klasifikasi dari model SVC.'

  function ubahFase(faseBaru: FaseMonitoring) {
    if (faseBaru !== faseRef.current) resetClassification()
    faseRef.current = faseBaru
    setFase(faseBaru)
  }

  // Timer monitoring dan istirahat.
  // Saat istirahat, durasi monitoring tidak bertambah.
  useEffect(() => {
    let waktuTerakhir = Date.now()
    let akumulasiMs = 0

    const interval = window.setInterval(() => {
      const sekarang = Date.now()
      const selisih = sekarang - waktuTerakhir
      waktuTerakhir = sekarang

      const faseSaatIni = faseRef.current

      if (
        faseSaatIni !== 'monitoring' &&
        faseSaatIni !== 'istirahat'
      ) {
        akumulasiMs = 0
        return
      }

      akumulasiMs += selisih

      const detikTerlewati = Math.floor(akumulasiMs / 1000)

      if (detikTerlewati < 1) return

      akumulasiMs -= detikTerlewati * 1000

      if (faseSaatIni === 'monitoring') {
        const durasiBaru =
          durasiMonitoringRef.current + detikTerlewati

        durasiMonitoringRef.current = durasiBaru
        setDurasiMonitoring(durasiBaru)
      }

      if (faseSaatIni === 'istirahat') {
        const detikIstirahat = Math.min(
          detikTerlewati,
          sisaIstirahatRef.current
        )

        durasiIstirahatRef.current += detikIstirahat
        setDurasiIstirahat(durasiIstirahatRef.current)

        const sisaBaru = Math.max(
          0,
          sisaIstirahatRef.current - detikIstirahat
        )

        sisaIstirahatRef.current = sisaBaru
        setSisaIstirahat(sisaBaru)
      }
    }, 250)

    return () => window.clearInterval(interval)
  }, [])

  // Munculkan popup secara otomatis.
  useEffect(() => {
    if (
      !sedangBerjalan ||
      intervalIstirahat === 0 ||
      durasiMonitoring < pengingatBerikutnya
    ) {
      return
    }

    if (faseRef.current !== 'monitoring' || selesaiRef.current) return

    breakCountRef.current += 1
    sisaIstirahatRef.current = DURASI_ISTIRAHAT
    setSisaIstirahat(DURASI_ISTIRAHAT)

    ubahFase('istirahat')
  }, [
    sedangBerjalan,
    intervalIstirahat,
    durasiMonitoring,
    pengingatBerikutnya,
  ])

  // Tutup popup dan lanjutkan monitoring otomatis.
  useEffect(() => {
    if (!sedangIstirahat || sisaIstirahat > 0) return

    const targetBerikutnya =
      durasiMonitoringRef.current + intervalIstirahat

    pengingatBerikutnyaRef.current = targetBerikutnya
    setPengingatBerikutnya(targetBerikutnya)

    ubahFase('monitoring')
  }, [sedangIstirahat, sisaIstirahat, intervalIstirahat])

  // Matikan kamera ketika halaman ditinggalkan.
  useEffect(() => {
    return () => {
      permintaanRef.current += 1
      sesiAktifRef.current = false
      faseRef.current = 'siap'

      streamRef.current
        ?.getTracks()
        .forEach((track) => track.stop())

      streamRef.current = null
    }
  }, [])

  function hentikanKamera() {
    permintaanRef.current += 1
    sesiAktifRef.current = false

    streamRef.current
      ?.getTracks()
      .forEach((track) => track.stop())

    streamRef.current = null

    if (videoRef.current) {
      videoRef.current.pause()
      videoRef.current.srcObject = null
    }
  }

  async function mulaiMonitoring() {
    if (sesiAktifRef.current || memulaiRef.current) return
    memulaiRef.current = true

    const idPermintaan = ++permintaanRef.current

    setMemulai(true)
    setPesanError('')
    selesaiRef.current = false

    let streamBaru: MediaStream | null = null

    try {
      if (!navigator.mediaDevices?.getUserMedia) {
        throw new Error('Kamera tidak tersedia')
      }

      streamBaru = await navigator.mediaDevices.getUserMedia({
        video: {
          facingMode: 'user',
          width: { ideal: 1280 },
          height: { ideal: 720 },
        },
        audio: false,
      })

      if (idPermintaan !== permintaanRef.current) {
        streamBaru.getTracks().forEach((track) => track.stop())
        return
      }

      if (!videoRef.current) {
        throw new Error('Elemen video tidak tersedia')
      }

      streamRef.current = streamBaru
      videoRef.current.srcObject = streamBaru

      await videoRef.current.play()

      if (idPermintaan !== permintaanRef.current) {
        streamBaru.getTracks().forEach((track) => track.stop())
        return
      }

      const session = await startMonitoring()

      if (idPermintaan !== permintaanRef.current) {
        streamBaru.getTracks().forEach((track) => track.stop())
        await endMonitoring(session.id, {
          monitoring_seconds: 0,
          break_seconds: 0,
          break_count: 0,
        }).catch(() => {})
        return
      }

      sessionIdRef.current = session.id
      breakCountRef.current = 0
      sesiAktifRef.current = true

      durasiMonitoringRef.current = 0
      durasiIstirahatRef.current = 0
      sisaIstirahatRef.current = DURASI_ISTIRAHAT
      pengingatBerikutnyaRef.current = intervalIstirahat

      setDurasiMonitoring(0)
      setDurasiIstirahat(0)
      setSisaIstirahat(DURASI_ISTIRAHAT)
      setPengingatBerikutnya(intervalIstirahat)
      setDetailTerbuka(true)

      ubahFase('monitoring')
    } catch (error) {
      streamBaru?.getTracks().forEach((track) => track.stop())

      if (idPermintaan === permintaanRef.current) {
        streamRef.current = null

        if (videoRef.current) {
          videoRef.current.srcObject = null
        }

        setPesanError(
          error instanceof ApiError
            ? `Gagal membuat sesi: ${error.message}`
            : 'Gagal memulai monitoring. Periksa kamera dan koneksi server.'
        )
      }
    } finally {
      memulaiRef.current = false
      if (idPermintaan === permintaanRef.current) {
        setMemulai(false)
      }
    }
  }

  function toggleJeda() {
    if (!sesiAktifRef.current || selesaiRef.current) return

    if (faseRef.current === 'monitoring') {
      ubahFase('jeda')
    } else if (faseRef.current === 'jeda') {
      ubahFase('monitoring')
    }
  }

  async function selesaikanSesi() {
    if (!sesiAktifRef.current || selesaiRef.current) return
    if (sessionIdRef.current === null) return
    if (faseRef.current === 'istirahat') return

    selesaiRef.current = true
    setMenyelesaikan(true)
    setPesanError('')
    ubahFase('jeda')

    const sessionId = sessionIdRef.current
    const totalMonitoring = durasiMonitoringRef.current
    const totalIstirahat = durasiIstirahatRef.current

    try {
      await endMonitoring(sessionId, {
        monitoring_seconds: totalMonitoring,
        break_seconds: totalIstirahat,
        break_count: breakCountRef.current,
      })

      sessionIdRef.current = null
      hentikanKamera()
      ubahFase('siap')

      navigate('/results', {
        state: {
          sessionId,
          durasiMonitoring: totalMonitoring,
          durasiIstirahat: totalIstirahat,
          dataPosturTersedia: false,
        },
      })
    } catch (error) {
      selesaiRef.current = false
      setPesanError(
        error instanceof ApiError
          ? `Gagal menyimpan sesi: ${error.message}`
          : 'Gagal menyimpan sesi. Silakan coba kembali.'
      )
    } finally {
      setMenyelesaikan(false)
    }
  }

  const sisaPengingat =
    intervalIstirahat === 0
      ? 0
      : Math.max(
          0,
          pengingatBerikutnya - durasiMonitoring
        )

  const intervalLabel =
    intervalIstirahat === 0
      ? 'Tanpa pengingat'
      : `${intervalIstirahat / 60} menit`

  return (
    <main className="flex min-h-[calc(100vh-64px)] flex-col bg-[#F7FAF8] font-['Inter',sans-serif] text-[#1F2933]">
      <div className="flex-1">
        {/* HEADER */}
        <header className="relative isolate overflow-hidden border-b border-[#E5EEE8]">
          <HeaderBackground />

          <div className="relative z-10 mx-auto flex max-w-[1360px] flex-wrap items-center justify-between gap-4 px-6 py-6 lg:px-10">
            <div>
              <p className="text-[10px] font-semibold uppercase tracking-[0.14em] text-[#177D68]">
                POSTURECARE / PEMANTAUAN
              </p>

              <h1 className="mt-1 text-[27px] font-bold tracking-tight">
                Live Monitoring
              </h1>

              <p className="mt-1 text-[13px] text-[#52606D]">
                Pantau aktivitas duduk selama menggunakan laptop.
              </p>
            </div>

            <div
              role="status"
              className={`inline-flex items-center gap-2 rounded-full border px-4 py-2 text-xs font-semibold ${
                sedangBerjalan
                  ? 'border-[#CBE7D9] bg-[#E5F3EF] text-[#177D68]'
                  : dijeda || sedangIstirahat
                    ? 'border-[#F2DFC0] bg-[#FFF6E8] text-[#A16B27]'
                    : 'border-[#E2E8F0] bg-white text-[#64748B]'
              }`}
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  sedangBerjalan
                    ? 'bg-[#17B890]'
                    : dijeda || sedangIstirahat
                      ? 'bg-[#D9A44C]'
                      : 'bg-[#94A3B8]'
                }`}
              />

              {sedangBerjalan
                ? 'Sesi Berlangsung'
                : sedangIstirahat
                  ? 'Sedang Istirahat'
                  : dijeda
                    ? 'Sesi Dijeda'
                    : 'Siap Monitoring'}
            </div>
          </div>
        </header>

        {/* WORKSPACE */}
        <div className="mx-auto max-w-[1360px] px-6 pb-9 pt-6 lg:px-10">
          <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1.35fr)_minmax(340px,0.85fr)]">
            {/* KOLOM KAMERA */}
            <section className="min-w-0">
              <div className="overflow-hidden rounded-2xl border border-[#DFEAE4] bg-white shadow-[0_8px_28px_rgba(28,75,58,0.04)]">
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#EDF2EF] px-4 py-3.5">
                  <div className="flex items-center gap-2">
                    <Camera
                      size={17}
                      className="text-[#177D68]"
                    />

                    <h2 className="text-[13px] font-semibold">
                      Pratinjau Kamera
                    </h2>
                  </div>

                  <div className="flex items-center gap-3">
                    {/* Status hanya muncul sebelum kamera aktif. */}
                    {!aktif && (
                      <span className="text-[11px] text-[#64748B]">
                        Belum aktif
                      </span>
                    )}

                    {/* TOGGLE LANDMARK ON/OFF */}
                    <div
                      className={`flex items-center gap-2 ${
                        !aktif
                          ? 'border-l border-[#E2EBE6] pl-3'
                          : ''
                      }`}
                    >
                      <span
                        className={`text-[11px] font-medium transition-colors duration-200 ${
                          landmarkAktif
                            ? 'text-[#177D68]'
                            : 'text-[#64748B]'
                        }`}
                      >
                        Landmark {landmarkAktif ? 'ON' : 'OFF'}
                      </span>

                      <button
                        type="button"
                        role="switch"
                        aria-label="Tampilkan landmark"
                        aria-checked={landmarkAktif}
                        title={
                          landmarkAktif
                            ? 'Sembunyikan landmark'
                            : 'Tampilkan landmark'
                        }
                        onClick={() =>
                          setLandmarkAktif(
                            (sebelumnya) => !sebelumnya
                          )
                        }
                        className={`relative inline-flex h-5 w-9 shrink-0 cursor-pointer items-center rounded-full transition-colors duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#177D68]/30 focus-visible:ring-offset-2 ${
                          landmarkAktif
                            ? 'bg-[#177D68]'
                            : 'bg-[#94A3B8]'
                        }`}
                      >
                        <span
                          aria-hidden="true"
                          className={`inline-block h-4 w-4 rounded-full bg-white shadow-sm transition-transform duration-200 ${
                            landmarkAktif
                              ? 'translate-x-[18px]'
                              : 'translate-x-[2px]'
                          }`}
                        />
                      </button>
                    </div>
                  </div>
                </div>

                <div className="relative aspect-video overflow-hidden bg-[#EAF2EF]">
                  <video
                    ref={videoRef}
                    autoPlay
                    playsInline
                    muted
                    className={`absolute inset-0 h-full w-full -scale-x-100 object-cover ${
                      aktif ? 'opacity-100' : 'opacity-0'
                    }`}
                  />

                  {/* DETEKSI DAN VISUALISASI LANDMARK ASLI */}
                  <LandmarkOverlay
                    videoRef={videoRef}
                    aktif={aktif}
                    tampilkan={landmarkAktif}
                    onWorldLandmarks={(landmarks) => {
                      if (faseRef.current === 'monitoring' && !selesaiRef.current) {
                        void processLandmarks(landmarks)
                      }
                    }}
                  />

                  {!aktif && (
                    <div className="absolute inset-0 flex flex-col items-center justify-center px-6 text-center">
                      <div className="flex h-16 w-16 items-center justify-center rounded-2xl border border-[#D7E7DF] bg-white text-[#177D68] shadow-sm">
                        <CameraOff size={27} />
                      </div>

                      <h3 className="mt-4 text-[16px] font-semibold">
                        Kamera belum aktif
                      </h3>

                      <p className="mt-2 max-w-[320px] text-[13px] leading-relaxed text-[#64748B]">
                        Klik Mulai Monitoring untuk mengaktifkan
                        kamera laptop dan memulai sesi.
                      </p>
                    </div>
                  )}

                  {aktif && (
                    <>
                      <div className="absolute left-3 top-3 flex items-center gap-2 rounded-lg bg-[#173F35]/90 px-3 py-2 text-xs font-medium text-white">
                        <span className="h-2 w-2 rounded-full bg-[#6DE0A9]" />
                        Kamera Aktif
                      </div>

                      {dijeda && (
                        <div className="absolute inset-0 flex items-center justify-center bg-[#102D26]/55 backdrop-blur-[2px]">
                          <div className="flex flex-col items-center gap-2 text-white">
                            <Pause size={30} />

                            <p className="text-sm font-semibold">
                              Monitoring Dijeda
                            </p>

                            <p className="text-xs text-white/80">
                              Timer sesi sedang berhenti
                            </p>
                          </div>
                        </div>
                      )}

                      {sedangIstirahat && (
                        <div className="absolute inset-0 flex items-center justify-center bg-[#102D26]/55 backdrop-blur-[2px]">
                          <div className="flex flex-col items-center gap-2 text-white">
                            <Coffee size={30} />

                            <p className="text-sm font-semibold">
                              Sedang Istirahat
                            </p>
                          </div>
                        </div>
                      )}
                    </>
                  )}
                </div>
              </div>

              {/* PILIHAN PENGINGAT ISTIRAHAT */}
              {!aktif && (
                <div className="mt-4 rounded-2xl border border-[#E2EBE6] bg-white p-4">
                  <label
                    htmlFor="pilihan-istirahat"
                    className="mb-2 block text-[13px] font-semibold"
                  >
                    Pengingat Istirahat
                  </label>

                  <p className="mb-3 text-[12px] text-[#64748B]">
                    Pilih kapan pengingat istirahat muncul
                    selama sesi monitoring.
                  </p>

                  <select
                    id="pilihan-istirahat"
                    value={intervalIstirahat}
                    onChange={(event) =>
                      setIntervalIstirahat(
                        Number(event.target.value)
                      )
                    }
                    disabled={memulai}
                    className="w-full rounded-xl border border-[#DDE9E2] bg-[#F9FCFA] px-4 py-3 text-[13px] text-[#1F2933] outline-none transition focus:border-[#177D68] focus:ring-2 focus:ring-[#177D68]/10"
                  >
                    {PILIHAN_ISTIRAHAT.map((pilihan) => (
                      <option
                        key={pilihan.nilai}
                        value={pilihan.nilai}
                      >
                        {pilihan.label}
                      </option>
                    ))}
                  </select>

                  <p className="mt-2 text-[11px] text-[#94A3B8]">
                    {intervalIstirahat === 0
                      ? 'Pengingat istirahat dinonaktifkan.'
                      : `Popup akan muncul setiap ${
                          intervalIstirahat / 60
                        } menit monitoring aktif. Durasi istirahat sementara adalah 1 menit.`}
                  </p>
                </div>
              )}

              {/* TOMBOL KONTROL */}
              <div className="mt-4 flex flex-wrap gap-3">
                {!aktif ? (
                  <button
                    type="button"
                    onClick={mulaiMonitoring}
                    disabled={memulai}
                    className="inline-flex min-h-12 flex-1 items-center justify-center gap-2 rounded-xl bg-[#177D68] px-5 py-3 text-[13px] font-semibold text-white shadow-[0_6px_18px_rgba(23,125,104,0.15)] transition hover:bg-[#126653] disabled:cursor-not-allowed disabled:opacity-60"
                  >
                    {memulai
                      ? 'Mengaktifkan Kamera...'
                      : 'Mulai Monitoring'}

                    {!memulai && <ArrowRight size={17} />}
                  </button>
                ) : (
                  <>
                    <button
                      type="button"
                      onClick={toggleJeda}
                      disabled={sedangIstirahat || menyelesaikan}
                      className="inline-flex min-h-12 flex-1 items-center justify-center gap-2 rounded-xl bg-[#177D68] px-5 py-3 text-[13px] font-semibold text-white transition hover:bg-[#126653] disabled:cursor-not-allowed disabled:opacity-50"
                    >
                      {dijeda ? (
                        <>
                          <Play size={17} />
                          Lanjutkan
                        </>
                      ) : (
                        <>
                          <Pause size={17} />
                          Jeda Monitoring
                        </>
                      )}
                    </button>

                    <button
                      type="button"
                      onClick={selesaikanSesi}
                      disabled={sedangIstirahat || menyelesaikan}
                      className="inline-flex min-h-12 items-center justify-center gap-2 rounded-xl border border-[#F0D7D7] bg-[#FFF2F2] px-5 py-3 text-[13px] font-semibold text-[#A34F4F] transition hover:bg-[#FBE4E4] disabled:cursor-not-allowed disabled:opacity-50"
                    >
                      <CircleStop size={17} />
                      {menyelesaikan ? 'Menyimpan...' : 'Akhiri Sesi'}
                    </button>
                  </>
                )}
              </div>

              <MiniMonitoring
                videoRef={videoRef}
                aktif={aktif}
                landmarkAktif={landmarkAktif}
                durasiMonitoring={durasiMonitoring}
                dijeda={dijeda}
                sedangIstirahat={sedangIstirahat}
              />

              {pesanError && (
                <p
                  role="alert"
                  className="mt-3 rounded-xl border border-[#F3D5D5] bg-[#FFF1F1] p-3 text-[13px] text-[#A34F4F]"
                >
                  {pesanError}
                </p>
              )}

              <div className="mt-4 flex items-start gap-3 rounded-xl border border-[#E2EBE6] bg-white/80 px-4 py-3.5 text-xs leading-relaxed text-[#64748B]">
                <Info
                  size={17}
                  className="mt-0.5 shrink-0 text-[#177D68]"
                />

                <p>
                  Pastikan kepala, bahu, dan pinggul kanan
                  terlihat jelas oleh kamera. Gunakan pencahayaan
                  yang cukup agar proses deteksi postur
                  dapat berjalan dengan baik.
                </p>
              </div>
            </section>

            {/* PANEL INFORMASI */}
            <aside className="min-w-0 space-y-4">
              {/* STATUS POSTUR */}
              <section className="rounded-2xl border border-[#E2EBE6] bg-white p-5 shadow-[0_6px_22px_rgba(28,75,58,0.035)]">
                <div className="flex items-center justify-between gap-2">
                  <p className="flex items-center gap-2 text-[12px] font-semibold text-[#52606D]">
                    <Activity
                      size={16}
                      className="text-[#177D68]"
                    />
                    Status Postur
                  </p>

                  <span className={`rounded-full px-2.5 py-1 text-[11px] font-medium ${
                    posturSaatIni
                      ? posturSaatIni.isGood
                        ? 'bg-[#E5F3EF] text-[#177D68]'
                        : 'bg-[#FFF1F1] text-[#A34F4F]'
                      : 'bg-[#F1F5F9] text-[#64748B]'
                  }`}>
                    {labelStatus}
                  </span>
                </div>

                <div className="mt-4 rounded-xl bg-[#F7FAF8] p-4">
                  <h2 className="text-[18px] font-bold leading-snug" style={{
                    color: posturSaatIni
                      ? posturSaatIni.isGood ? '#177D68' : '#A34F4F'
                      : '#1F2933'
                  }}>
                    {judulPostur}
                  </h2>

                  <p className="mt-2 text-[12px] leading-relaxed text-[#64748B]">
                    {deskripsiPostur}
                  </p>
                </div>
              </section>

              {/* TIMER */}
              <div className="grid grid-cols-2 gap-3">
                <section className="rounded-2xl border border-[#E2EBE6] bg-white p-4">
                  <p className="flex items-center gap-1.5 text-[11px] font-medium text-[#64748B]">
                    <Clock3
                      size={15}
                      className="text-[#177D68]"
                    />
                    Durasi Sesi
                  </p>

                  <p className="mt-3 text-[23px] font-bold tracking-tight tabular-nums text-[#1F2933]">
                    {formatWaktu(durasiMonitoring)}
                  </p>

                  <p className="mt-1 text-[11px] text-[#94A3B8]">
                    {sedangIstirahat
                      ? 'Dijeda saat istirahat'
                      : dijeda
                        ? 'Timer dijeda'
                        : 'Waktu monitoring aktif'}
                  </p>
                </section>

                <section className="rounded-2xl border border-[#E2EBE6] bg-white p-4">
                  <p className="flex items-center gap-1.5 text-[11px] font-medium text-[#64748B]">
                    <Timer
                      size={15}
                      className="text-[#177D68]"
                    />
                    Istirahat Lagi
                  </p>

                  <p className="mt-3 text-[23px] font-bold tracking-tight tabular-nums text-[#1F2933]">
                    {intervalIstirahat === 0
                      ? '--:--'
                      : sedangIstirahat
                        ? '00:00'
                        : formatMenitDetik(sisaPengingat)}
                  </p>

                  <p className="mt-1 text-[11px] text-[#94A3B8]">
                    {sedangIstirahat
                      ? 'Istirahat berlangsung'
                      : intervalLabel}
                  </p>
                </section>
              </div>

              {/* INFO PENGINGAT */}
              <section className="rounded-2xl border border-[#E2EBE6] bg-white p-4">
                <div className="flex items-center gap-2">
                  <Coffee
                    size={17}
                    className="text-[#177D68]"
                  />

                  <h3 className="text-[13px] font-semibold">
                    Ringkasan Istirahat
                  </h3>
                </div>

                <div className="mt-3 flex items-center justify-between rounded-xl bg-[#F7FAF8] px-3 py-3">
                  <span className="text-[12px] text-[#52606D]">
                    Total durasi istirahat
                  </span>

                  <span className="text-[13px] font-bold tabular-nums text-[#177D68]">
                    {formatWaktu(durasiIstirahat)}
                  </span>
                </div>

                <p className="mt-3 text-[11px] leading-relaxed text-[#94A3B8]">
                  {intervalIstirahat === 0
                    ? 'Pengingat istirahat dinonaktifkan untuk sesi ini.'
                    : `Istirahat otomatis selama 1 menit setiap ${intervalIstirahat / 60} menit monitoring aktif.`}
                </p>
              </section>

              {/* DETAIL DURASI POSTUR */}
              {aktif && (
                <section className="overflow-hidden rounded-2xl border border-[#E2EBE6] bg-white shadow-[0_6px_22px_rgba(28,75,58,0.025)]">
                  <button
                    type="button"
                    onClick={() =>
                      setDetailTerbuka(
                        (sebelumnya) => !sebelumnya
                      )
                    }
                    aria-expanded={detailTerbuka}
                    className="flex w-full items-center justify-between gap-3 px-4 py-4 text-left transition hover:bg-[#F9FCFA]"
                  >
                    <div>
                      <h3 className="text-[13px] font-semibold">
                        Detail Durasi Postur
                      </h3>

                      <p className="mt-1 text-[11px] text-[#94A3B8]">
                        Ringkasan waktu setiap kategori postur
                      </p>
                    </div>

                    {detailTerbuka ? (
                      <ChevronUp
                        size={18}
                        className="shrink-0 text-[#64748B]"
                      />
                    ) : (
                      <ChevronDown
                        size={18}
                        className="shrink-0 text-[#64748B]"
                      />
                    )}
                  </button>

                  {detailTerbuka && (
                    <div className="border-t border-[#EDF2EF] px-4 pb-4 pt-2">
                      {daftarPostur.map((postur) => (
                        <div
                          key={postur.nama}
                          className="flex items-center justify-between gap-3 rounded-lg px-1 py-3 text-[12px]"
                        >
                          <span className="flex items-center gap-2.5">
                            <span
                              className="h-2.5 w-2.5 shrink-0 rounded-full"
                              style={{
                                backgroundColor: postur.warna,
                              }}
                            />
                            {postur.nama}
                          </span>

                          <span className="shrink-0 font-semibold tabular-nums text-[#94A3B8]">
                            --:--
                          </span>
                        </div>
                      ))}

                      <div className="mt-2 rounded-lg bg-[#F7FAF8] px-3 py-3">
                        <p className="text-[11px] leading-relaxed text-[#64748B]">
                          Pencatatan durasi setiap kategori postur
                          belum diaktifkan pada tahap ini.
                        </p>
                      </div>
                    </div>
                  )}
                </section>
              )}
            </aside>
          </div>
        </div>
      </div>

      {/* POPUP ISTIRAHAT - KOMPONEN TERPISAH */}
      <PopupIstirahat
        terbuka={sedangIstirahat}
        sisaWaktu={sisaIstirahat}
        intervalMenit={intervalIstirahat / 60}
      />

      {/* FOOTER */}
      <footer className="mt-auto border-t border-[#E2E8F0] bg-white px-6 py-4 lg:px-10">
        <div className="mx-auto flex max-w-[1360px] flex-wrap items-center justify-between gap-3 text-[11px] text-[#64748B]">
          <p>
            PostureCare — Sistem Pemantauan Postur Duduk
            Berbasis Web
          </p>
          <p>© 2026</p>
        </div>
      </footer>
    </main>
  )
}

export default LiveMonitoring
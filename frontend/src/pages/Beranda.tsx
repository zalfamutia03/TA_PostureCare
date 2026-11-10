
import {
  ArrowRight,
  Check,
  CheckCircle2,
  AlertCircle,
  Video,
  BellRing,
  Timer,
  Camera,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import heroPostureCare from '../assets/images/hero-posturecare.png'

const manfaat = [
  'Tanpa sensor eksternal atau perangkat wearable tambahan',
  'Deteksi postur secara real-time melalui kamera laptop',
  'Dilengkapi peringatan postur dan pengingat istirahat',
]

const kategoriPostur = [
  { nama: 'Tegak', status: 'Postur Baik', baik: true },
  { nama: 'Membungkuk', status: 'Postur Buruk', baik: false },
  { nama: 'Condong Kiri', status: 'Postur Buruk', baik: false },
  { nama: 'Condong Kanan', status: 'Postur Buruk', baik: false },
]

const fiturUtama = [
  {
    judul: 'Deteksi Real-Time',
    deskripsi:
      'Pantau postur duduk secara langsung menggunakan kamera laptop.',
    ikon: Video,
  },
  {
    judul: 'Peringatan Postur',
    deskripsi:
      'Dapatkan notifikasi ketika postur buruk terdeteksi terlalu lama.',
    ikon: BellRing,
  },
  {
    judul: 'Pengingat Istirahat',
    deskripsi:
      'Dapatkan pengingat untuk beristirahat setelah bekerja dalam durasi tertentu.',
    ikon: Timer,
  },
]

function HeroBackground() {
  return (
    <div
      aria-hidden="true"
      className="pointer-events-none absolute inset-0 overflow-hidden"
    >
      {/* Gradasi dasar putih ke mint */}
      <div
        className="absolute inset-0"
        style={{
          background:
            'linear-gradient(115deg, #FBFDFC 0%, #F7FAF8 43%, #EFF8F3 72%, #E3F3EB 100%)',
        }}
      />

      {/* Ambient glow di kanan */}
      <div
        className="absolute -right-[12%] -top-[25%] h-[100%] w-[70%] rounded-full blur-[90px]"
        style={{
          background:
            'radial-gradient(ellipse, rgba(162,217,189,0.45) 0%, rgba(211,240,224,0.18) 52%, transparent 76%)',
        }}
      />

      {/* Menjaga kontras area teks */}
      <div
        className="absolute inset-y-0 left-0 w-[58%]"
        style={{
          background:
            'linear-gradient(90deg, rgba(255,255,255,0.45), transparent)',
        }}
      />

      {/* Garis kontur melengkung di sisi kanan */}
      <svg
        viewBox="0 0 1000 900"
        preserveAspectRatio="xMidYMid meet"
        className="absolute -right-[11%] -top-[17%] h-[110%] w-[65%] opacity-[0.38]"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
      >
        {Array.from({ length: 9 }, (_, index) => {
          const offset = index * 35

          return (
            <path
              key={index}
              d={`
                M ${720 + offset} -110
                C ${440 + offset} 80,
                  ${400 + offset} 210,
                  ${530 + offset} 360
                C ${690 + offset} 535,
                  ${790 + offset} 580,
                  ${680 + offset} 780
                C ${620 + offset} 900,
                  ${650 + offset} 1020,
                  ${760 + offset} 1120
              `}
              stroke="#83C5A8"
              strokeWidth="1.25"
            />
          )
        })}
      </svg>

      {/* Transisi ke section berikutnya */}
      <div
        className="absolute bottom-0 left-0 right-0 h-40"
        style={{
          background:
            'linear-gradient(to bottom, transparent, #F7FAF8)',
        }}
      />
    </div>
  )
}

function Beranda() {
  return (
    <main className="flex min-h-[calc(100vh-64px)] flex-col overflow-hidden bg-[#F7FAF8] font-['Inter',sans-serif] text-[#1F2933]">

      {/* KONTEN UTAMA */}
      <div className="flex-1">

        {/* HERO SECTION */}
        <section className="relative isolate">
          <HeroBackground />

          <div className="relative z-10 mx-auto grid max-w-[1440px] items-center gap-10 px-6 pb-12 pt-12 lg:grid-cols-2 lg:gap-14 lg:px-12 lg:pb-16 lg:pt-14">

            {/* KIRI */}
            <div>
              <span className="inline-flex items-center gap-2 rounded-full border border-[#D1EBDD] bg-white/75 px-4 py-2 text-[11px] font-semibold tracking-[0.07em] text-[#177D68] backdrop-blur-sm">
                <span className="h-2 w-2 rounded-full bg-[#17B890]" />
                POSTURE MONITORING
              </span>

              <h1 className="mt-6 max-w-[570px] text-[32px] font-bold leading-[1.14] tracking-[-0.025em] md:text-[38px] lg:text-[40px]">
                Jaga Postur Duduk Sehat Saat Bekerja di Depan Layar
              </h1>

              <p className="mt-5 max-w-[520px] text-[15px] leading-[1.75] text-[#52606D]">
                Pantau posisi tulang belakang Anda secara real-time langsung
                melalui webcam laptop tanpa alat tambahan.
              </p>

              <Link
                to="/monitoring"
                className="mt-7 inline-flex items-center gap-3 rounded-full bg-[#177D68] px-7 py-3.5 text-sm font-semibold text-white shadow-[0_7px_18px_rgba(23,125,104,0.16)] transition-all duration-200 hover:-translate-y-0.5 hover:bg-[#126653]"
              >
                Mulai Monitoring
                <ArrowRight size={17} />
              </Link>

              {/* MANFAAT */}
              <div className="mt-8 max-w-[590px] space-y-3 rounded-2xl border border-white/80 bg-white/80 px-5 py-5 shadow-[0_8px_30px_rgba(32,88,66,0.045)] backdrop-blur-md">
                {manfaat.map((item) => (
                  <div
                    key={item}
                    className="flex items-start gap-3 text-[13px] leading-relaxed text-[#334155]"
                  >
                    <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-[#E5F3EF] text-[#177D68]">
                      <Check size={13} strokeWidth={2.5} />
                    </span>
                    <span>{item}</span>
                  </div>
                ))}
              </div>
            </div>

            {/* KANAN */}
            <div className="min-w-0">
              <div className="relative overflow-hidden rounded-[22px] border border-white/80 bg-[#E5F3EF] shadow-[0_16px_45px_rgba(36,98,75,0.12)]">
                <img
                  src={heroPostureCare}
                  alt="Seseorang bekerja menggunakan laptop dengan posisi duduk ergonomis"
                  className="aspect-[4/3] w-full object-cover"
                />

                <div className="absolute left-4 top-4 flex items-center gap-2 rounded-full bg-white/95 px-4 py-2 text-xs font-medium text-[#1F2933] shadow-sm">
                  <span className="h-2.5 w-2.5 rounded-full bg-[#17B890]" />
                  Postur Tegak — Baik
                </div>

                <div className="absolute bottom-4 right-4 flex items-center gap-2 rounded-lg bg-[#1F2933]/90 px-3 py-2 text-xs text-white shadow-sm">
                  <Camera size={15} />
                  Ilustrasi Pose Estimation
                </div>
              </div>

              <p className="mb-3 mt-6 text-[11px] font-bold uppercase tracking-[0.09em] text-[#52606D]">
                4 Kelas Deteksi Postur
              </p>

              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                {kategoriPostur.map((postur) => (
                  <div
                    key={postur.nama}
                    className={`flex min-h-[108px] flex-col items-center justify-center rounded-xl border px-2 py-3.5 text-center ${
                      postur.baik
                        ? 'border-[#D9EFE6] bg-[#E5F3EF]/90'
                        : 'border-[#FBE2E2] bg-[#FBEDEC]/90'
                    }`}
                  >
                    <span
                      className={`flex h-7 w-7 items-center justify-center rounded-full ${
                        postur.baik
                          ? 'bg-[#D2EADF] text-[#177D68]'
                          : 'bg-[#F7DCDC] text-[#A34F4F]'
                      }`}
                    >
                      {postur.baik ? (
                        <CheckCircle2 size={17} />
                      ) : (
                        <AlertCircle size={17} />
                      )}
                    </span>

                    <p className="mt-2 text-xs font-semibold">
                      {postur.nama}
                    </p>

                    <p
                      className={`mt-1 text-[11px] ${
                        postur.baik
                          ? 'text-[#177D68]'
                          : 'text-[#A34F4F]'
                      }`}
                    >
                      {postur.status}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </section>

        {/* FITUR UTAMA */}
        <section className="relative bg-gradient-to-b from-[#F7FAF8] to-[#F9FCFA] px-6 py-14 lg:px-12 lg:py-16">
          <div className="mx-auto max-w-[1440px]">
            <div className="text-center">
              <h2 className="text-[26px] font-bold tracking-tight">
                Fitur Utama PostureCare
              </h2>

              <p className="mt-3 text-sm leading-relaxed text-[#52606D]">
                Membantu pengguna menjaga postur duduk tetap baik selama
                bekerja di depan laptop.
              </p>
            </div>

            <div className="mt-10 grid gap-5 md:grid-cols-3">
              {fiturUtama.map((fitur) => {
                const Ikon = fitur.ikon

                return (
                  <div
                    key={fitur.judul}
                    className="rounded-2xl border border-[#E2EBE6] bg-white p-7 shadow-[0_8px_28px_rgba(28,75,58,0.035)] transition-all duration-200 hover:-translate-y-1 hover:shadow-[0_12px_32px_rgba(28,75,58,0.07)]"
                  >
                    <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-[#E5F3EF] text-[#177D68]">
                      <Ikon size={23} strokeWidth={2.2} />
                    </div>

                    <h3 className="mt-5 text-[17px] font-semibold">
                      {fitur.judul}
                    </h3>

                    <p className="mt-3 max-w-[310px] text-[13px] leading-[1.7] text-[#52606D]">
                      {fitur.deskripsi}
                    </p>
                  </div>
                )
              })}
            </div>
          </div>
        </section>
      </div>

      {/* FOOTER */}
      <footer className="mt-auto border-t border-[#E2E8F0] bg-white px-6 py-5 lg:px-12">
        <div className="mx-auto flex max-w-[1440px] flex-col justify-between gap-3 text-xs text-[#52606D] sm:flex-row sm:items-center">
          <p>
            PostureCare — Sistem Pemantauan Postur Duduk Berbasis Web
          </p>
          <p>© 2026</p>
        </div>
      </footer>
    </main>
  )
}

export default Beranda

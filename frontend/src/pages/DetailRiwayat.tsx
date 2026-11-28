
import { useEffect } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import {
  ArrowLeft,
  CalendarDays,
  ChartNoAxesColumn,
  Clock3,
  Lightbulb,
  Timer,
} from 'lucide-react'
import { dataRiwayat } from '../data/RiwayatMonitoring'

const namaPostur = [
  'Tegak',
  'Membungkuk ke Depan',
  'Condong ke Kiri',
  'Condong ke Kanan',
]

function formatTanggal(tanggal: string) {
  return new Intl.DateTimeFormat('id-ID', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    timeZone: 'UTC',
  }).format(new Date(`${tanggal}T00:00:00Z`))
}

function formatDurasi(menit: number) {
  const jam = Math.floor(menit / 60)
  const sisa = menit % 60

  if (jam === 0) return `${sisa} menit`
  if (sisa === 0) return `${jam} jam`

  return `${jam} jam ${sisa} menit`
}

function formatDurasiDetail(totalDetik: number) {
  const menit = Math.floor(totalDetik / 60)
  const detik = totalDetik % 60
  return `${menit} menit ${detik} detik`
}

function DetailRiwayat() {
  const { id } = useParams()
  const navigate = useNavigate()

  const sesi = dataRiwayat.find((item) => item.id === Number(id))

  // Tombol Escape untuk kembali ke Riwayat
  useEffect(() => {
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape') {
        navigate('/history')
      }
    }

    window.addEventListener('keydown', handleKeyDown)

    return () => {
      window.removeEventListener('keydown', handleKeyDown)
    }
  }, [navigate])

  if (!sesi) {
    return (
      <main className="flex min-h-[70vh] flex-col items-center justify-center bg-[#F7F9FC] px-6 text-center">
        <h1 className="text-2xl font-bold">Riwayat Tidak Ditemukan</h1>
        <p className="mt-2 text-sm text-[#64748B]">
          Sesi monitoring yang dipilih tidak tersedia.
        </p>
        <Link
          to="/history"
          className="mt-5 inline-flex items-center gap-2 text-sm font-semibold text-[#177D68]"
        >
          <ArrowLeft size={16} />
          Kembali ke Riwayat
        </Link>
      </main>
    )
  }

  // Pembagian durasi simulasi untuk pratinjau UI.
  // Akan diganti dengan durasi asli dari hasil klasifikasi.
  const persentaseBuruk = 100 - sesi.posturBaik
  const posturBurukLain = namaPostur
    .slice(1)
    .filter((nama) => nama !== sesi.posturBurukTerlama)

  const persentaseDominan = persentaseBuruk * 0.55
  const persentaseLain = (persentaseBuruk - persentaseDominan) / 2

  const distribusi = [
    { nama: 'Tegak', persentase: sesi.posturBaik, baik: true },
    ...namaPostur.slice(1).map((nama) => ({
      nama,
      persentase:
        nama === sesi.posturBurukTerlama
          ? persentaseDominan
          : posturBurukLain.includes(nama)
            ? persentaseLain
            : 0,
      baik: false,
    })),
  ]

  const durasiTotalDetik = sesi.durasiMenit * 60
  const durasiDominan = Math.round(
    (durasiTotalDetik * persentaseDominan) / 100
  )

  const saran =
    sesi.posturBurukTerlama === 'Membungkuk ke Depan'
      ? 'Posisikan layar sejajar pandangan, jaga punggung tetap tegak, dan hindari menunduk terlalu lama.'
      : 'Usahakan bahu tetap sejajar, posisikan laptop tepat di depan tubuh, dan hindari bertumpu pada satu sisi terlalu lama.'

  return (
    <main className="min-h-screen bg-[#F7F9FC] text-[#1F2933]">
      <div className="mx-auto max-w-[1100px] px-6 pb-10 pt-10">
        {/* KEMBALI */}
        <Link
          to="/history"
          className="inline-flex items-center gap-2 text-sm font-medium text-[#177D68] hover:underline"
        >
          <ArrowLeft size={17} />
          Kembali ke Riwayat
        </Link>

        {/* HEADER */}
        <div className="mt-7">
          <h1 className="text-[30px] font-bold tracking-tight">
            Detail Riwayat Monitoring
          </h1>

          <p className="mt-2 flex items-center gap-2 text-sm text-[#64748B]">
            <CalendarDays size={15} />
            {formatTanggal(sesi.tanggal)} • {sesi.jam} WIB
          </p>
        </div>

        <p className="mt-4 text-xs text-[#94A3B8]">
          Pratinjau menggunakan data simulasi, bukan hasil deteksi kamera.
        </p>

        {/* RINGKASAN */}
        <section className="mt-7 grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div className="rounded-2xl bg-white p-6 shadow-sm">
            <div className="flex items-center justify-between">
              <p className="text-xs font-medium uppercase text-[#64748B]">
                Total Monitoring
              </p>
              <Clock3 size={18} className="text-[#64748B]" />
            </div>
            <p className="mt-2 text-[28px] font-bold">
              {formatDurasi(sesi.durasiMenit)}
            </p>
          </div>

          <div className="rounded-2xl bg-white p-6 shadow-sm">
            <div className="flex items-center justify-between">
              <p className="text-xs font-medium uppercase text-[#64748B]">
                Total Istirahat
              </p>
              <Timer size={18} className="text-[#64748B]" />
            </div>
            <p className="mt-2 text-[28px] font-bold">
              {sesi.istirahatMenit} menit
            </p>
          </div>

          <div className="rounded-2xl bg-white p-6 shadow-sm">
            <div className="flex items-center justify-between gap-2">
              <p className="text-xs font-medium uppercase text-[#64748B]">
                Postur Baik
              </p>
              {sesi.posturBaik < 60 && (
                <span className="rounded-full bg-[#FBEDEC] px-2 py-1 text-[11px] font-medium text-[#B45353]">
                  ● Perlu Perbaikan
                </span>
              )}
            </div>
            <p className={`mt-2 text-[28px] font-bold ${
              sesi.posturBaik >= 60
                ? 'text-[#177D68]'
                : 'text-[#B45353]'
            }`}>
              {sesi.posturBaik}%
            </p>
          </div>

          <div className="rounded-2xl bg-white p-6 shadow-sm">
            <div className="flex items-center justify-between gap-2">
              <p className="text-xs font-medium uppercase text-[#64748B]">
                Postur Buruk
              </p>
              {persentaseBuruk > 50 && (
                <span className="rounded-full bg-[#FBEDEC] px-2 py-1 text-[11px] font-medium text-[#B45353]">
                  ● Dominan
                </span>
              )}
            </div>
            <p className="mt-2 text-[28px] font-bold text-[#B45353]">
              {persentaseBuruk}%
            </p>
          </div>
        </section>

        {/* DISTRIBUSI POSTUR */}
        <section className="mt-6 rounded-2xl bg-white p-6 shadow-sm">
          <div className="mb-8 flex flex-wrap items-center justify-between gap-3">
            <h2 className="flex items-center gap-3 text-base font-semibold">
              <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#E5F3EF] text-[#177D68]">
                <ChartNoAxesColumn size={20} />
              </span>
              Durasi Setiap Postur
            </h2>

            <span className="rounded-full bg-[#F1F5F9] px-3 py-1 text-xs text-[#64748B]">
              Total {sesi.durasiMenit} Menit
            </span>
          </div>

          <div className="space-y-6">
            {distribusi.map((postur) => {
              const detik = Math.round(
                (durasiTotalDetik * postur.persentase) / 100
              )

              return (
                <div key={postur.nama}>
                  <div className="mb-2 flex flex-wrap items-center justify-between gap-2 text-sm">
                    <span className="flex items-center gap-2">
                      <span className={`h-2.5 w-2.5 rounded-full ${
                        postur.baik ? 'bg-[#177D68]' : 'bg-[#D19A9A]'
                      }`} />
                      {postur.nama}
                    </span>

                    <span className="text-[#64748B]">
                      {formatDurasiDetail(detik)}{' '}
                      <span className={
                        postur.baik ? 'text-[#177D68]' : 'text-[#B45353]'
                      }>
                        ({postur.persentase.toLocaleString('id-ID', {
                          maximumFractionDigits: 1,
                        })}%)
                      </span>
                    </span>
                  </div>

                  <div className="h-3 overflow-hidden rounded-full bg-[#E5E7EB]">
                    <div
                      className={`h-full rounded-full ${
                        postur.baik ? 'bg-[#177D68]' : 'bg-[#D19A9A]'
                      }`}
                      style={{ width: `${postur.persentase}%` }}
                    />
                  </div>
                </div>
              )
            })}
          </div>
        </section>

        {/* EVALUASI */}
        <section className="mt-6 flex items-start gap-4 rounded-2xl bg-white p-6 shadow-sm">
          <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-[#FFF3D6] text-[#D68A18]">
            <Lightbulb size={23} />
          </span>

          <div>
            <h2 className="font-semibold">Evaluasi &amp; Saran</h2>

            <p className="mt-2 text-sm">
              Postur buruk terlama:{' '}
              <span className="font-semibold text-[#B45353]">
                {sesi.posturBurukTerlama} — {formatDurasiDetail(durasiDominan)}
              </span>
            </p>

            <p className="mt-2 text-sm leading-relaxed text-[#64748B]">
              {saran}
            </p>
          </div>
        </section>
      </div>

      {/* FOOTER */}
      <footer className="border-t border-[#E2E8F0] bg-white px-6 py-5 lg:px-12">
        <div className="mx-auto flex max-w-[1440px] flex-col justify-between gap-3 text-xs text-[#64748B] sm:flex-row">
          <p>PostureCare — Sistem Pemantauan Postur Duduk Berbasis Web</p>
          <p>© 2026</p>
        </div>
      </footer>
    </main>
  )
}

export default DetailRiwayat

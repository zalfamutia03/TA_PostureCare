
import { Lightbulb } from 'lucide-react'
import { Link } from 'react-router-dom'

const dataPostur = [
  {
    nama: 'Tegak',
    durasi: 78,
    persentase: 65,
    warna: '#177D68',
  },
  {
    nama: 'Membungkuk ke Depan',
    durasi: 18,
    persentase: 15,
    warna: '#D19A9A',
  },
  {
    nama: 'Condong ke Kiri',
    durasi: 20,
    persentase: 16.67,
    warna: '#D19A9A',
  },
  {
    nama: 'Condong ke Kanan',
    durasi: 4,
    persentase: 3.33,
    warna: '#D19A9A',
  },
]

function HasilAnalisis() {
  return (
    <main className="min-h-screen bg-[#F7F9FC] text-[#1F2933]">
      <div className="mx-auto max-w-[1100px] px-6 py-12">
        <h1 className="mb-7 text-[30px] font-bold tracking-tight">
          Hasil Analisis Postur
        </h1>

        {/* KARTU RINGKASAN */}
        <section className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div className="rounded-2xl border border-[#E2E8F0] bg-white p-6 shadow-sm">
            <p className="text-sm text-[#52606D]">Total Monitoring</p>
            <p className="mt-2 text-[28px] font-bold">2 jam</p>
          </div>

          <div className="rounded-2xl border border-[#E2E8F0] bg-white p-6 shadow-sm">
            <p className="text-sm text-[#52606D]">Total Istirahat</p>
            <p className="mt-2 text-[28px] font-bold">10 menit</p>
          </div>

          <div className="rounded-2xl border border-[#E2E8F0] bg-white p-6 shadow-sm">
            <p className="text-sm text-[#52606D]">Postur Baik</p>
            <p className="mt-2 text-[28px] font-bold text-[#177D68]">
              65%
            </p>
          </div>

          <div className="rounded-2xl border border-[#E2E8F0] bg-white p-6 shadow-sm">
            <p className="text-sm text-[#52606D]">Postur Buruk</p>
            <p className="mt-2 text-[28px] font-bold text-[#B45353]">
              35%
            </p>
          </div>
        </section>

        {/* DURASI SETIAP POSTUR */}
        <section className="mt-7 rounded-2xl border border-[#E2E8F0] bg-white p-7 shadow-sm">
          <h2 className="mb-7 text-lg font-semibold">
            Durasi Setiap Postur
          </h2>

          <div className="space-y-6">
            {dataPostur.map((postur) => (
              <div key={postur.nama}>
                <div className="mb-2 flex items-center justify-between gap-3 text-sm">
                  <span>{postur.nama}</span>

                  <span
                    className={
                      postur.nama === 'Tegak'
                        ? 'font-medium text-[#177D68]'
                        : 'text-[#52606D]'
                    }
                  >
                    {postur.durasi} menit (
                    {postur.persentase.toLocaleString('id-ID')}%)
                  </span>
                </div>

                <div className="h-3 overflow-hidden rounded-full bg-[#EAF0F5]">
                  <div
                    className="h-full rounded-full"
                    style={{
                      width: `${postur.persentase}%`,
                      backgroundColor: postur.warna,
                    }}
                  />
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* EVALUASI DAN SARAN */}
        <section className="mt-7 flex items-start gap-4 rounded-2xl border border-[#E2E8F0] bg-white p-6 shadow-sm">
          <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-[#FFF3D6] text-[#D68A18]">
            <Lightbulb size={23} />
          </div>

          <div>
            <h2 className="text-base font-semibold">
              Evaluasi &amp; Saran
            </h2>

            <p className="mt-2 text-sm font-medium">
              Postur buruk terlama:{' '}
              <span className="font-semibold text-[#B45353]">
                Condong ke Kiri — 20 menit
              </span>
            </p>

            <p className="mt-2 text-sm leading-relaxed text-[#52606D]">
              Usahakan bahu tetap sejajar, letakkan laptop tepat di depan
              tubuh, dan hindari bertumpu pada satu sisi terlalu lama.
            </p>
          </div>
        </section>

        {/* TOMBOL NAVIGASI */}
        <div className="mt-7 flex flex-wrap justify-end gap-3">
          <Link
            to="/history"
            className="rounded-xl border border-[#E2E8F0] bg-white px-6 py-3 text-sm font-medium text-[#1F2933] transition hover:bg-[#F1F5F9]"
          >
            Lihat Riwayat
          </Link>

          <Link
            to="/monitoring"
            className="rounded-xl bg-[#177D68] px-6 py-3 text-sm font-medium text-white transition hover:bg-[#126653]"
          >
            Monitoring Lagi
          </Link>
        </div>
      </div>

      {/* FOOTER */}
      <footer className="border-t border-[#E2E8F0] bg-white px-6 py-5 lg:px-12">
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

export default HasilAnalisis

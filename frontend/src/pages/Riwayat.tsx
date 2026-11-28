
import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight,
  CalendarDays,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  History,
} from 'lucide-react'
import { dataRiwayat } from '../data/RiwayatMonitoring'

const JUMLAH_PER_HALAMAN = 8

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

function Riwayat() {
  const [filterTanggal, setFilterTanggal] = useState('semua')
  const [halaman, setHalaman] = useState(1)

  const dataTersaring = useMemo(() => {
    if (filterTanggal === 'semua') return dataRiwayat

    return dataRiwayat.filter(
      (sesi) => sesi.tanggal === filterTanggal
    )
  }, [filterTanggal])

  const totalHalaman = Math.max(
    1,
    Math.ceil(dataTersaring.length / JUMLAH_PER_HALAMAN)
  )

  const dataDitampilkan = dataTersaring.slice(
    (halaman - 1) * JUMLAH_PER_HALAMAN,
    halaman * JUMLAH_PER_HALAMAN
  )

  const tanggalTersedia = [
    ...new Set(dataRiwayat.map((sesi) => sesi.tanggal)),
  ]

  function ubahFilter(nilai: string) {
    setFilterTanggal(nilai)
    setHalaman(1)
  }

  return (
    <main className="min-h-screen bg-[#F7F9FC] text-[#1F2933]">
      <div className="mx-auto max-w-[1440px] px-6 pb-12 pt-10 lg:px-10">
        {/* HEADER */}
        <div className="mb-7 flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-[30px] font-bold tracking-tight">
              Riwayat Monitoring
            </h1>

            <p className="mt-1 text-sm text-[#64748B]">
              Lihat hasil monitoring postur duduk sebelumnya.
            </p>
          </div>

          {/* FILTER TANGGAL */}
          <div className="relative flex items-center rounded-xl border border-[#E2E8F0] bg-white px-3 py-2.5 shadow-sm">
            <CalendarDays
              size={17}
              className="mr-2 text-[#177D68]"
            />

            <select
              value={filterTanggal}
              onChange={(e) => ubahFilter(e.target.value)}
              aria-label="Filter tanggal monitoring"
              className="min-w-[140px] cursor-pointer appearance-none bg-transparent pr-7 text-sm font-medium outline-none"
            >
              <option value="semua">Semua Tanggal</option>

              {tanggalTersedia.map((tanggal) => (
                <option key={tanggal} value={tanggal}>
                  {formatTanggal(tanggal)}
                </option>
              ))}
            </select>

            <ChevronDown
              size={15}
              className="pointer-events-none absolute right-3 text-[#64748B]"
            />
          </div>
        </div>

        {/* KETERANGAN DATA SIMULASI */}
        <p className="mb-4 text-xs text-[#94A3B8]">
          Data contoh untuk pratinjau tampilan. Belum terhubung
          ke penyimpanan sesi monitoring.
        </p>

        {/* TABEL RIWAYAT */}
        <div className="overflow-hidden rounded-2xl border border-[#E2E8F0] bg-white">
          <div className="overflow-x-auto">
            <table className="w-full min-w-[850px] border-collapse text-left text-sm">
              <thead className="bg-[#EEF4F1] text-[12px] font-semibold uppercase tracking-wide text-[#52606D]">
                <tr>
                  <th className="px-6 py-5">
                    Tanggal &amp; Jam
                  </th>
                  <th className="px-6 py-5">
                    Durasi Monitoring
                  </th>
                  <th className="px-6 py-5">
                    Postur Baik
                  </th>
                  <th className="px-6 py-5">
                    Postur Buruk Terlama
                  </th>
                  <th className="px-6 py-5 text-right">
                    Aksi
                  </th>
                </tr>
              </thead>

              <tbody>
                {dataDitampilkan.map((sesi) => {
                  const warnaPersentase =
                    sesi.posturBaik >= 60
                      ? 'bg-[#E5F3EF] text-[#177D68]'
                      : sesi.posturBaik >= 50
                        ? 'bg-[#FFF3D6] text-[#C47A12]'
                        : 'bg-[#FBEDEC] text-[#B45353]'

                  return (
                    <tr
                      key={sesi.id}
                      className="border-t border-[#EDF1F5] transition hover:bg-[#FAFCFD]"
                    >
                      <td className="px-6 py-5">
                        <p className="font-semibold">
                          {formatTanggal(sesi.tanggal)}
                        </p>

                        <p className="mt-1 text-xs text-[#94A3B8]">
                          {sesi.jam} WIB
                        </p>
                      </td>

                      <td className="px-6 py-5 text-[#334155]">
                        {formatDurasi(sesi.durasiMenit)}
                      </td>

                      <td className="px-6 py-5">
                        <span
                          className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold ${warnaPersentase}`}
                        >
                          <span className="h-1.5 w-1.5 rounded-full bg-current" />
                          {sesi.posturBaik}%
                        </span>
                      </td>

                      <td className="px-6 py-5">
                        <span className="inline-flex items-center gap-1.5 rounded-full bg-[#FBEDEC] px-3 py-1 text-xs font-medium text-[#B45353]">
                          <span className="h-1.5 w-1.5 rounded-full bg-current" />
                          {sesi.posturBurukTerlama}
                        </span>
                      </td>

                      <td className="px-6 py-5 text-right">
                        <Link
                          to={`/history/${sesi.id}`}
                          className="inline-flex items-center gap-1 whitespace-nowrap text-sm font-semibold text-[#07869B] hover:underline"
                        >
                          Lihat Detail
                          <ArrowRight size={16} />
                        </Link>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>

          {dataDitampilkan.length === 0 && (
            <div className="flex flex-col items-center gap-2 px-6 py-16 text-center">
              <History
                size={32}
                className="text-[#94A3B8]"
              />

              <p className="font-semibold">
                Belum Ada Riwayat
              </p>

              <p className="text-sm text-[#64748B]">
                Tidak ada sesi monitoring pada tanggal
                yang dipilih.
              </p>
            </div>
          )}
        </div>

        {/* PAGINATION */}
        <div className="mt-5 flex flex-wrap items-center justify-between gap-4">
          <p className="text-xs text-[#64748B]">
            {dataTersaring.length === 0
              ? 'Tidak ada sesi monitoring'
              : `Menampilkan ${
                  (halaman - 1) * JUMLAH_PER_HALAMAN + 1
                }–${Math.min(
                  halaman * JUMLAH_PER_HALAMAN,
                  dataTersaring.length
                )} dari ${dataTersaring.length} sesi monitoring`}
          </p>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() =>
                setHalaman((nilai) => Math.max(1, nilai - 1))
              }
              disabled={halaman === 1}
              className="inline-flex items-center gap-1 rounded-lg border border-[#E2E8F0] bg-white px-3 py-2 text-xs font-medium disabled:cursor-not-allowed disabled:opacity-40"
            >
              <ChevronLeft size={14} />
              Sebelumnya
            </button>

            {Array.from(
              { length: totalHalaman },
              (_, i) => i + 1
            ).map((nomor) => (
              <button
                key={nomor}
                type="button"
                onClick={() => setHalaman(nomor)}
                aria-current={
                  halaman === nomor ? 'page' : undefined
                }
                className={`h-9 min-w-9 rounded-lg px-2 text-xs font-semibold ${
                  halaman === nomor
                    ? 'bg-[#177D68] text-white'
                    : 'bg-white text-[#334155]'
                }`}
              >
                {nomor}
              </button>
            ))}

            <button
              type="button"
              onClick={() =>
                setHalaman((nilai) =>
                  Math.min(totalHalaman, nilai + 1)
                )
              }
              disabled={halaman === totalHalaman}
              className="inline-flex items-center gap-1 rounded-lg border border-[#E2E8F0] bg-white px-3 py-2 text-xs font-medium disabled:cursor-not-allowed disabled:opacity-40"
            >
              Berikutnya
              <ChevronRight size={14} />
            </button>
          </div>
        </div>
      </div>

      {/* FOOTER */}
      <footer className="border-t border-[#E2E8F0] bg-white px-6 py-5 lg:px-12">
        <div className="mx-auto flex max-w-[1440px] flex-col justify-between gap-3 text-xs text-[#64748B] sm:flex-row">
          <p>
            PostureCare — Sistem Pemantauan Postur Duduk Berbasis Web
          </p>
          <p>© 2026</p>
        </div>
      </footer>
    </main>
  )
}

export default Riwayat

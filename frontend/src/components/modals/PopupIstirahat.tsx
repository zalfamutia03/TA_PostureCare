import { Clock3 } from 'lucide-react'
import istirahat from '../../assets/images/istirahat.png'

interface PopupIstirahatProps {
  terbuka: boolean
  sisaWaktu: number
  intervalMenit: number
}

function formatCountdown(detik: number) {
  const nilai = Math.max(0, Math.ceil(detik))
  const menit = Math.floor(nilai / 60)
  const sisaDetik = nilai % 60

  return `${String(menit).padStart(2, '0')}:${String(
    sisaDetik
  ).padStart(2, '0')}`
}

export default function PopupIstirahat({
  terbuka,
  sisaWaktu,
  intervalMenit,
}: PopupIstirahatProps) {
  if (!terbuka) return null

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-[#102D26]/45 px-4 py-6 backdrop-blur-[3px]">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="judul-istirahat"
        aria-describedby="deskripsi-istirahat"
        className="w-full max-w-[520px] rounded-[28px] border border-[#E2EBE6] bg-white px-6 pb-9 pt-9 text-center shadow-[0_24px_80px_rgba(20,64,48,0.20)] sm:px-9"
      >
        <img
        src={istirahat}
        alt="Ilustrasi seseorang sedang meregangkan tubuh"
        className="mx-auto h-[160px] w-[220px] object-contain"
/>

        <h2
          id="judul-istirahat"
          className="mt-7 text-[26px] font-bold tracking-tight text-[#1F2933]"
        >
          Waktunya Istirahat!
        </h2>

        <p
          id="deskripsi-istirahat"
          className="mx-auto mt-3 max-w-[420px] text-[14px] leading-relaxed text-[#64748B]"
        >
          Kamu sudah melakukan monitoring selama{' '}
          {intervalMenit} menit. Saatnya beristirahat sejenak.
        </p>

        <div className="mt-7 rounded-[18px] border border-[#CBE7D9] bg-[#E5F3EF] px-4 py-5">
          <div className="flex items-center justify-between gap-3">
            <div className="flex min-w-0 items-center gap-3 text-left">
              <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl border border-[#BCE0D1] bg-white text-[#177D68]">
                <Clock3 size={24} />
              </div>

              <div className="min-w-0">
                <p className="text-[11px] font-bold uppercase tracking-[0.06em] text-[#177D68]">
                  Istirahat Berlangsung
                </p>

                <p className="mt-1 text-[12px] text-[#52606D]">
                  Sisa waktu istirahat
                </p>
              </div>
            </div>

            <span
              role="timer"
              aria-label={`Sisa waktu istirahat ${formatCountdown(sisaWaktu)}`}
              className="shrink-0 font-mono text-[30px] font-bold tracking-tight tabular-nums text-[#177D68] sm:text-[37px]"
            >
              {formatCountdown(sisaWaktu)}
            </span>
          </div>
        </div>

        <p className="mx-auto mt-6 max-w-[400px] text-[12px] leading-relaxed text-[#94A3B8]">
          Pemantauan postur dijeda sementara selama istirahat
          dan akan dilanjutkan secara otomatis setelah waktu habis.
        </p>
      </div>
    </div>
  )
}


export type SesiMonitoring = {
  id: number
  tanggal: string
  jam: string
  durasiMenit: number
  istirahatMenit: number
  posturBaik: number
  posturBurukTerlama: string
}

export const dataRiwayat: SesiMonitoring[] = [
  { id: 1, tanggal: '2024-10-24', jam: '09:00', durasiMenit: 144, istirahatMenit: 10, posturBaik: 76, posturBurukTerlama: 'Condong ke Kanan' },
  { id: 2, tanggal: '2024-10-23', jam: '13:15', durasiMenit: 190, istirahatMenit: 10, posturBaik: 84, posturBurukTerlama: 'Membungkuk ke Depan' },
  { id: 3, tanggal: '2024-10-22', jam: '10:30', durasiMenit: 105, istirahatMenit: 10, posturBaik: 45, posturBurukTerlama: 'Condong ke Kanan' },
  { id: 4, tanggal: '2024-10-21', jam: '14:00', durasiMenit: 170, istirahatMenit: 10, posturBaik: 79, posturBurukTerlama: 'Condong ke Kiri' },
  { id: 5, tanggal: '2024-10-19', jam: '08:45', durasiMenit: 185, istirahatMenit: 10, posturBaik: 50, posturBurukTerlama: 'Membungkuk ke Depan' },
  { id: 6, tanggal: '2024-10-18', jam: '10:20', durasiMenit: 120, istirahatMenit: 10, posturBaik: 68, posturBurukTerlama: 'Condong ke Kanan' },
  { id: 7, tanggal: '2024-10-17', jam: '09:10', durasiMenit: 90, istirahatMenit: 10, posturBaik: 62, posturBurukTerlama: 'Condong ke Kiri' },
  { id: 8, tanggal: '2024-10-16', jam: '14:30', durasiMenit: 135, istirahatMenit: 10, posturBaik: 77, posturBurukTerlama: 'Membungkuk ke Depan' },
  { id: 9, tanggal: '2024-10-15', jam: '09:30', durasiMenit: 160, istirahatMenit: 10, posturBaik: 81, posturBurukTerlama: 'Condong ke Kiri' },
  { id: 10, tanggal: '2024-10-14', jam: '13:00', durasiMenit: 115, istirahatMenit: 10, posturBaik: 72, posturBurukTerlama: 'Condong ke Kanan' },
  { id: 11, tanggal: '2024-10-12', jam: '10:00', durasiMenit: 100, istirahatMenit: 10, posturBaik: 58, posturBurukTerlama: 'Membungkuk ke Depan' },
  { id: 12, tanggal: '2024-10-11', jam: '08:30', durasiMenit: 180, istirahatMenit: 10, posturBaik: 86, posturBurukTerlama: 'Condong ke Kiri' },
]

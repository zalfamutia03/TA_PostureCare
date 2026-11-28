import { Routes, Route } from 'react-router-dom'
import Navbar from './components/layout/Navbar'
import Beranda from './pages/Beranda'
import LiveMonitoring from './pages/LiveMonitoring'
import HasilAnalisis from './pages/HasilAnalisis'
import Riwayat from './pages/Riwayat'
import DetailRiwayat from './pages/DetailRiwayat'

function App() {
  return (
    <div className="min-h-screen bg-[#F7F9FC]">
      <Navbar />

      <Routes>
        <Route path="/" element={<Beranda />} />
        <Route path="/monitoring" element={<LiveMonitoring />} />
        <Route path="/results" element={<HasilAnalisis />} />
        <Route path="/history" element={<Riwayat />} />
        <Route path="/history/:id" element={<DetailRiwayat />} />
      </Routes>
    </div>
  )
}

export default App
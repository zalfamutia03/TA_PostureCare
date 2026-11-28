
import { NavLink } from 'react-router-dom'
import logoPostureCare from '../../assets/images/logo-posturecare.png'

const navItems = [
  { label: 'Beranda', path: '/' },
  { label: 'Live Monitoring', path: '/monitoring' },
  { label: 'Hasil Analisis', path: '/results' },
  { label: 'Riwayat', path: '/history' },
]

function Navbar() {
  return (
    <header className="relative z-50 w-full border-b border-[#DCEAE4] bg-white">
      <nav className="relative mx-auto flex h-16 max-w-[1440px] items-center justify-between px-6 lg:px-12">
        {/* Logo PostureCare */}
        <NavLink
          to="/"
          aria-label="Kembali ke Beranda PostureCare"
          className="flex h-full shrink-0 items-center"
        >
          <img
            src={logoPostureCare}
            alt="PostureCare"
            className="block h-11 max-w-[245px] w-auto object-contain"
          />
        </NavLink>

        {/* Menu navigasi */}
        <div className="flex shrink-0 items-center gap-0.5 rounded-full border border-[#E7EFEB] bg-[#F4F8F6] p-1 md:absolute md:left-1/2 md:-translate-x-1/2">
          {navItems.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              end={item.path === '/'}
              className={({ isActive }) =>
                `inline-flex h-9 items-center justify-center whitespace-nowrap rounded-full px-3.5 text-[13px] font-medium transition-all duration-200 ${
                  isActive
                    ? 'bg-[#E0F0E8] font-semibold text-[#177D68]'
                    : 'text-[#52606D] hover:bg-white hover:text-[#177D68]'
                }`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </div>
      </nav>
    </header>
  )
}

export default Navbar

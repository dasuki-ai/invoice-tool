import { Outlet, NavLink } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function Layout() {
  const { logout } = useAuth();

  return (
    <div className="min-h-screen bg-ink-950">
      {/* Top bar */}
      <header className="bg-ink-900 border-b border-ink-800">
        <div className="max-w-5xl mx-auto px-4 h-14 flex items-center justify-between">
          <div className="flex items-center gap-8">
            <h1 className="font-display font-bold text-lg text-ink-100">
              <span className="text-accent-400">●</span> Tuntiseuranta
            </h1>
            <nav className="flex gap-1">
              <NavLink
                to="/"
                end
                className={({ isActive }) =>
                  `px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-accent-500/20 text-accent-400'
                      : 'text-ink-400 hover:text-ink-200 hover:bg-ink-800'
                  }`
                }
              >
                Etusivu
              </NavLink>
              <NavLink
                to="/invoices"
                className={({ isActive }) =>
                  `px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-accent-500/20 text-accent-400'
                      : 'text-ink-400 hover:text-ink-200 hover:bg-ink-800'
                  }`
                }
              >
                Laskut
              </NavLink>
              <NavLink
                to="/settings"
                className={({ isActive }) =>
                  `px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-accent-500/20 text-accent-400'
                      : 'text-ink-400 hover:text-ink-200 hover:bg-ink-800'
                  }`
                }
              >
                Asetukset
              </NavLink>
            </nav>
          </div>
          <button
            onClick={logout}
            className="text-ink-500 hover:text-ink-300 text-sm transition-colors"
          >
            Kirjaudu ulos
          </button>
        </div>
      </header>

      {/* Main content */}
      <main className="max-w-5xl mx-auto px-4 py-8">
        <Outlet />
      </main>
    </div>
  );
}

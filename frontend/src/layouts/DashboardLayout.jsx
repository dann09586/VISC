import React, { useState } from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import { 
  LayoutDashboard, 
  FileUp, 
  Database, 
  LogOut, 
  Menu,
  X, 
  Activity, 
  Sun, 
  Moon,
  Compass
} from 'lucide-react';
import { useAuth } from '../auth';

const SidebarItem = ({ to, icon: Icon, label }) => (
  <NavLink
    to={to}
    className={({ isActive }) =>
      `flex items-center gap-3 px-4 py-3 rounded-2xl transition-all duration-300 group overflow-hidden relative ${
        isActive
          ? 'bg-primary-600 text-white font-bold shadow-[0_0_20px_rgba(35,133,213,0.3)] dark:shadow-[0_0_20px_rgba(35,133,213,0.15)] ring-1 ring-primary-500/50'
          : 'text-slate-500 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-[#0f2442] font-medium hover:scale-[1.02]'
      }`
    }
  >
    <div className="relative z-10 flex items-center gap-3 w-full">
      <Icon size={20} className="flex-shrink-0" />
      <span className="whitespace-nowrap transition-opacity duration-300">{label}</span>
    </div>
  </NavLink>
);

const DashboardLayout = () => {
  const [isSidebarOpen, setSidebarOpen] = useState(true);
  const [isDark, setIsDark] = useState(false);
  const { user, logoutUser } = useAuth();

  const toggleTheme = () => {
    setIsDark(!isDark);
    document.documentElement.classList.toggle('dark');
  };

  return (
    <div className={`min-h-screen flex bg-slate-50 dark:bg-slate-950 transition-colors duration-300 font-sans`}>
      {/* Sidebar */}
      <aside
        className={`${
          isSidebarOpen ? 'w-64' : 'w-20'
        } fixed inset-y-0 left-0 glass z-50 transition-all duration-300 border-r border-slate-200/50 dark:border-slate-800/50 p-4 hidden md:flex flex-col`}
      >
        <div className="flex items-center gap-3 px-2 mb-10">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-primary-500 to-accent-500 flex items-center justify-center text-white shadow-lg shadow-primary-500/20">
            <Activity size={24} />
          </div>
          {isSidebarOpen && (
            <span className="text-xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-slate-900 to-slate-600 dark:from-white dark:to-slate-400">
              VSIC
            </span>
          )}
        </div>

        <nav className="flex-1 space-y-2">
          <SidebarItem to="/" icon={LayoutDashboard} label={isSidebarOpen ? "Dashboard" : ""} />
          <SidebarItem to="/market" icon={Compass} label={isSidebarOpen ? "Explorateur Marché" : ""} />
          <SidebarItem to="/tenders" icon={Database} label={isSidebarOpen ? "Base de Données" : ""} />
          <SidebarItem to="/upload" icon={FileUp} label={isSidebarOpen ? "Importation" : ""} />
        </nav>

        <div className="mt-auto space-y-4 pt-4 border-t border-slate-200 dark:border-slate-800">
          <button 
            onClick={toggleTheme}
            className="w-full flex items-center gap-3 px-4 py-3 rounded-xl text-slate-500 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800/50 transition-all"
          >
            {isDark ? <Sun size={20} /> : <Moon size={20} />}
            {isSidebarOpen && <span className="font-medium">{isDark ? "Light Mode" : "Dark Mode"}</span>}
          </button>
          
          <button
            onClick={logoutUser}
            className="w-full flex items-center gap-3 px-4 py-3 rounded-xl text-red-500 hover:bg-red-50 dark:text-red-400 dark:hover:bg-red-500/10 transition-all"
          >
            <LogOut size={20} />
            {isSidebarOpen && <span className="font-medium">Déconnexion</span>}
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className={`flex-1 ${isSidebarOpen ? 'md:ml-64' : 'md:ml-20'} transition-all duration-300`}>
        {/* Header */}
        <header className="sticky top-0 z-40 glass border-b border-slate-200/50 dark:border-slate-800/50 px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <button
              onClick={() => setSidebarOpen(!isSidebarOpen)}
              className="p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 transition-all md:block hidden"
            >
              {isSidebarOpen ? <X size={20} /> : <Menu size={20} />}
            </button>
            <h1 className="text-lg font-semibold text-slate-800 dark:text-slate-100">
              Visualisation et Suivi des Informations Commerciales
            </h1>
          </div>

          <div className="flex items-center gap-4">
            <div className="text-right hidden sm:block">
              <p className="text-sm font-medium text-slate-700 dark:text-slate-200">{user?.username}</p>
              <p className="text-xs text-slate-500 dark:text-slate-400 capitalize">{user?.role}</p>
            </div>
            <div className="w-10 h-10 rounded-full bg-slate-200 dark:bg-slate-800 flex items-center justify-center text-slate-600 dark:text-slate-300 font-bold border border-slate-300 dark:border-slate-700">
              {user?.username?.charAt(0).toUpperCase()}
            </div>
          </div>
        </header>

        {/* Page Content */}
        <div className="p-6">
          <Outlet />
        </div>
      </main>
    </div>
  );
};

export default DashboardLayout;

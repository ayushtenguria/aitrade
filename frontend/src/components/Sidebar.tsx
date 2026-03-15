import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  TrendingUp,
  History,
  Brain,
  Settings,
  Activity,
} from 'lucide-react';

const navItems = [
  { to: '/', icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/strategies', icon: TrendingUp, label: 'Strategies' },
  { to: '/trades', icon: History, label: 'Trade History' },
  { to: '/ai', icon: Brain, label: 'AI Insights' },
  { to: '/market', icon: Activity, label: 'Market' },
  { to: '/settings', icon: Settings, label: 'Settings' },
];

export default function Sidebar() {
  return (
    <aside className="w-60 h-screen bg-[#1a1d29] border-r border-[#2a2d3e] flex flex-col fixed left-0 top-0">
      <div className="p-5 border-b border-[#2a2d3e]">
        <h1 className="text-xl font-bold text-indigo-400 flex items-center gap-2">
          <Activity size={24} />
          AI Trade
        </h1>
        <p className="text-xs text-zinc-500 mt-1">Algorithmic Trading Platform</p>
      </div>

      <nav className="flex-1 p-3 space-y-1">
        {navItems.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm transition-colors ${
                isActive
                  ? 'bg-indigo-500/15 text-indigo-400'
                  : 'text-zinc-400 hover:bg-[#2a2d3e] hover:text-zinc-200'
              }`
            }
          >
            <Icon size={18} />
            {label}
          </NavLink>
        ))}
      </nav>

      <div className="p-4 border-t border-[#2a2d3e] text-xs text-zinc-500">
        v0.1.0 MVP
      </div>
    </aside>
  );
}

import React from 'react';
import { 
  LayoutDashboard, 
  UtensilsCrossed, 
  BarChart3, 
  LogOut,
  Sparkles,
  User
} from 'lucide-react';

interface SidebarProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
  onLogout: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ 
  activeTab, 
  setActiveTab, 
  onLogout 
}) => {
  const menuItems = [
    { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { id: 'logger', label: 'Log Meal', icon: UtensilsCrossed, highlight: true },
    { id: 'analytics', label: 'Analytics', icon: BarChart3 },
    { id: 'profile', label: 'Profile Settings', icon: User }
  ];

  return (
    <aside className="fixed inset-y-0 left-0 z-20 hidden w-64 flex-col border-r border-slate-800/60 bg-slate-950/80 p-6 backdrop-blur-xl lg:flex">
      {/* Brand logo header */}
      <div className="mb-10 flex items-center gap-3">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-tr from-indigo-500 to-violet-500 text-white shadow-lg shadow-indigo-500/20">
          <Sparkles className="h-5 w-5" />
        </div>
        <div>
          <h1 className="text-lg font-bold tracking-tight text-white">Smart Nutrition</h1>
          <p className="text-xs font-medium text-slate-500">AI Powered Health</p>
        </div>
      </div>

      {/* Nav links */}
      <nav className="flex-1 space-y-1.5">
        {menuItems.map((item) => {
          const Icon = item.icon;
          const isActive = activeTab === item.id;
          
          return (
            <button
              key={item.id}
              onClick={() => setActiveTab(item.id)}
              className={`flex w-full items-center gap-3.5 rounded-xl px-4 py-3 text-sm font-medium transition-all duration-200 ${
                isActive 
                  ? item.highlight 
                    ? 'bg-gradient-to-tr from-indigo-600 to-violet-600 text-white shadow-md shadow-indigo-600/10'
                    : 'bg-slate-800/60 text-indigo-400 border-l-2 border-indigo-500'
                  : 'text-slate-400 hover:bg-slate-900/50 hover:text-slate-100'
              }`}
            >
              <Icon className={`h-5 w-5 ${isActive && !item.highlight ? 'text-indigo-400' : ''}`} />
              {item.label}
              {item.highlight && !isActive && (
                <span className="ml-auto rounded-full bg-indigo-500/10 px-2 py-0.5 text-[10px] font-semibold text-indigo-400">
                  AI
                </span>
              )}
            </button>
          );
        })}
      </nav>

      {/* Logout button bottom */}
      <div className="border-t border-slate-900 pt-4">
        <button
          onClick={onLogout}
          className="flex w-full items-center gap-3.5 rounded-xl px-4 py-3 text-sm font-medium text-slate-500 hover:bg-red-500/5 hover:text-red-400 transition-all duration-200"
        >
          <LogOut className="h-5 w-5" />
          Sign Out
        </button>
      </div>
    </aside>
  );
};

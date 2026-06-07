import React, { useState } from 'react';
import { 
  Sparkles, 
  Menu, 
  X,
  LayoutDashboard,
  UtensilsCrossed,
  BarChart3,
  LogOut,
  User as UserIcon
} from 'lucide-react';
import type { User } from '../../types';

interface NavbarProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
  user: User | null;
  onLogout: () => void;
  isMockMode: boolean;
}

export const Navbar: React.FC<NavbarProps> = ({
  activeTab,
  setActiveTab,
  user,
  onLogout,
  isMockMode
}) => {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const getPageTitle = () => {
    switch (activeTab) {
      case 'dashboard': return 'Dashboard Overview';
      case 'logger': return 'Natural Language Food Log';
      case 'analytics': return 'Nutrition Analytics';
      case 'profile': return 'User Profile Settings';
      default: return 'Smart Nutrition Analyzer';
    }
  };

  const menuItems = [
    { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { id: 'logger', label: 'Log Meal', icon: UtensilsCrossed },
    { id: 'analytics', label: 'Analytics', icon: BarChart3 },
    { id: 'profile', label: 'Profile Settings', icon: UserIcon },
  ];

  return (
    <header className="sticky top-0 z-30 w-full border-b border-slate-900/80 bg-slate-950/70 py-4 px-6 backdrop-blur-md lg:pl-72">
      <div className="flex items-center justify-between">
        
        {/* Page title for desktop / Logo for mobile */}
        <div className="flex items-center gap-3">
          <button 
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-900 hover:text-white lg:hidden"
          >
            {mobileMenuOpen ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
          </button>
          
          <div className="flex items-center gap-2 lg:hidden">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-tr from-indigo-500 to-violet-500 text-white">
              <Sparkles className="h-4 w-4" />
            </div>
            <span className="font-bold text-white text-md">Smart Nutrition</span>
          </div>

          <h2 className="hidden text-xl font-semibold text-white lg:block">
            {getPageTitle()}
          </h2>
        </div>

        {/* User profile dropdown & status */}
        <div className="flex items-center gap-4">
          {isMockMode && (
            <span className="hidden rounded-full bg-amber-500/10 px-2.5 py-0.5 text-xs font-semibold text-amber-400 border border-amber-500/20 md:block">
              Demo Database
            </span>
          )}
          
          <div 
            onClick={() => setActiveTab('profile')}
            className="flex items-center gap-3 rounded-xl bg-slate-900/60 p-1.5 pr-3.5 border border-slate-800/40 cursor-pointer hover:bg-slate-900/85 hover:border-slate-700/60 transition-all"
          >
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-600 text-white font-bold text-sm">
              <UserIcon className="h-4 w-4" />
            </div>
            <div className="text-left">
              <p className="text-xs font-semibold text-white">{user?.full_name || 'Guest User'}</p>
              <p className="text-[10px] text-slate-400">{user?.email || 'not-logged-in'}</p>
            </div>
          </div>
        </div>
      </div>

      {/* Mobile Drawer Menu */}
      {mobileMenuOpen && (
        <div className="absolute inset-x-0 top-full bg-slate-950 border-b border-slate-900 p-4 shadow-xl transition-all duration-200 lg:hidden">
          <nav className="space-y-1">
            {menuItems.map((item) => {
              const Icon = item.icon;
              const isActive = activeTab === item.id;
              
              return (
                <button
                  key={item.id}
                  onClick={() => {
                    setActiveTab(item.id);
                    setMobileMenuOpen(false);
                  }}
                  className={`flex w-full items-center gap-3.5 rounded-xl px-4 py-3 text-sm font-medium transition-all ${
                    isActive 
                      ? 'bg-indigo-600 text-white'
                      : 'text-slate-400 hover:bg-slate-900/60 hover:text-white'
                  }`}
                >
                  <Icon className="h-5 w-5" />
                  {item.label}
                </button>
              );
            })}
            
            <button
              onClick={() => {
                onLogout();
                setMobileMenuOpen(false);
              }}
              className="flex w-full items-center gap-3.5 rounded-xl px-4 py-3 text-sm font-medium text-slate-500 hover:bg-red-500/5 hover:text-red-400 transition-all"
            >
              <LogOut className="h-5 w-5" />
              Sign Out
            </button>
          </nav>
        </div>
      )}
    </header>
  );
};

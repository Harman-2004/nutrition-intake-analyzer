import { useState, useEffect } from 'react';
import { Sidebar } from './components/layout/Sidebar';
import { Navbar } from './components/layout/Navbar';
import { Dashboard } from './pages/Dashboard';
import { DietEntryPage } from './pages/DietEntryPage';
import { AnalyticsPage } from './pages/AnalyticsPage';
import { ProfilePage } from './pages/ProfilePage';
import { apiService } from './services/api';
import type { User, DietLog } from './types';
import { Sparkles, Mail, Lock, User as UserIcon, LogIn, Dumbbell } from 'lucide-react';

function App() {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [user, setUser] = useState<User | null>(null);
  const [activeTab, setActiveTab] = useState('dashboard');
  const [editingLog, setEditingLog] = useState<DietLog | null>(null);
  const [isMockMode, setIsMockMode] = useState(true);
  const [loading, setLoading] = useState(true);
  
  // Auth Form states
  const [isRegister, setIsRegister] = useState(false);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [fullName, setFullName] = useState('');
  const [calorieTarget, setCalorieTarget] = useState(2000);
  const [authError, setAuthError] = useState('');
  const [authLoading, setAuthLoading] = useState(false);

  // Check health on startup to toggle live/mock state, and load user if token exists
  useEffect(() => {
    const initApp = async () => {
      try {
        await apiService.checkHealth();
        setIsMockMode(apiService.isMockMode());
        
        const currentUser = await apiService.getCurrentUser();
        if (currentUser) {
          setUser(currentUser);
          setIsAuthenticated(true);
        }
      } catch (e) {
        console.error("Initialization check failed", e);
      } finally {
        setLoading(false);
      }
    };
    initApp();
  }, []);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email || !password) return;
    
    setAuthLoading(true);
    setAuthError('');
    try {
      const { user: loggedUser } = await apiService.login(email, password);
      setUser(loggedUser);
      setIsAuthenticated(true);
      setIsMockMode(apiService.isMockMode());
    } catch (err: any) {
      setAuthError(err.message || 'Login failed. Please check your credentials.');
    } finally {
      setAuthLoading(false);
    }
  };

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email || !password || !fullName) return;
    
    setAuthLoading(true);
    setAuthError('');
    try {
      await apiService.register(email, fullName, password, calorieTarget);
      // Automatically log in after registration
      const { user: loggedUser } = await apiService.login(email, password);
      setUser(loggedUser);
      setIsAuthenticated(true);
      setIsMockMode(apiService.isMockMode());
    } catch (err: any) {
      setAuthError(err.message || 'Registration failed.');
    } finally {
      setAuthLoading(false);
    }
  };

  const handleLogout = () => {
    apiService.logout();
    setUser(null);
    setIsAuthenticated(false);
    setActiveTab('dashboard');
    setEmail('');
    setPassword('');
  };

  const renderActivePage = () => {
    switch (activeTab) {
      case 'dashboard':
        return (
          <Dashboard 
            onAddMealClick={() => { setEditingLog(null); setActiveTab('logger'); }} 
            onEditMealClick={(log) => { setEditingLog(log); setActiveTab('logger'); }} 
          />
        );
      case 'logger':
        return (
          <DietEntryPage 
            onSaveSuccess={() => { setEditingLog(null); setActiveTab('dashboard'); }} 
            editingLog={editingLog}
            onCancelEdit={() => { setEditingLog(null); setActiveTab('dashboard'); }}
          />
        );
      case 'analytics':
        return <AnalyticsPage />;
      case 'profile':
        return <ProfilePage user={user} onProfileUpdate={(updatedUser) => setUser(updatedUser)} />;
      default:
        return (
          <Dashboard 
            onAddMealClick={() => { setEditingLog(null); setActiveTab('logger'); }} 
            onEditMealClick={(log) => { setEditingLog(log); setActiveTab('logger'); }} 
          />
        );
    }
  };

  if (loading) {
    return (
      <div className="flex h-screen w-screen items-center justify-center bg-[#0b0f19]">
        <div className="flex flex-col items-center">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-tr from-indigo-500 to-violet-500 text-white shadow-xl mb-4 animate-bounce">
            <Sparkles className="h-6 w-6" />
          </div>
          <div className="h-6 w-6 animate-spin rounded-full border-2 border-indigo-500 border-t-transparent"></div>
        </div>
      </div>
    );
  }

  // --- UNAUTHENTICATED SIGN IN/SIGN UP VIEWS ---
  if (!isAuthenticated) {
    return (
      <div className="relative flex min-h-screen items-center justify-center bg-[#0b0f19] px-6 py-12 overflow-hidden">
        {/* Colorful backgrounds objects */}
        <div className="absolute top-1/4 left-1/4 h-72 w-72 rounded-full bg-indigo-500/10 blur-[100px] pointer-events-none"></div>
        <div className="absolute bottom-1/4 right-1/4 h-80 w-80 rounded-full bg-violet-500/10 blur-[120px] pointer-events-none"></div>
        
        <div className="w-full max-w-md">
          {/* Logo Brand Title */}
          <div className="text-center mb-8">
            <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-tr from-indigo-500 to-violet-500 text-white shadow-xl shadow-indigo-500/25 mb-4">
              <Sparkles className="h-7 w-7" />
            </div>
            <h1 className="text-3xl font-extrabold text-white tracking-tight">Smart Nutrition</h1>
            <p className="text-sm text-slate-500 mt-1.5 font-medium">Log diet in natural language, get immediate AI analysis.</p>
          </div>

          {/* Form Panel card */}
          <div className="glass-panel rounded-3xl p-8 shadow-2xl border border-slate-800/80">
            <h2 className="text-lg font-bold text-white mb-6">
              {isRegister ? 'Create your profile' : 'Sign in to tracker'}
            </h2>
            
            {authError && (
              <div className="mb-5 rounded-xl bg-red-500/10 border border-red-500/20 p-3.5 text-xs font-semibold text-red-400">
                {authError}
              </div>
            )}

            <form onSubmit={isRegister ? handleRegister : handleLogin} className="space-y-4">
              {isRegister && (
                <>
                  <div>
                    <label className="block text-[10px] font-bold uppercase tracking-wider text-slate-500 mb-1.5">
                      Full Name
                    </label>
                    <div className="relative">
                      <UserIcon className="absolute left-3.5 top-3 h-4.5 w-4.5 text-slate-500" />
                      <input
                        type="text"
                        required
                        value={fullName}
                        onChange={(e) => setFullName(e.target.value)}
                        placeholder="John Doe"
                        className="glass-input w-full rounded-xl pl-10.5 pr-4 py-2.5 text-xs text-white"
                      />
                    </div>
                  </div>

                  <div>
                    <label className="block text-[10px] font-bold uppercase tracking-wider text-slate-500 mb-1.5">
                      Daily Calorie Target (kcal)
                    </label>
                    <div className="relative">
                      <Dumbbell className="absolute left-3.5 top-3 h-4.5 w-4.5 text-slate-500" />
                      <input
                        type="number"
                        required
                        min="500"
                        max="10000"
                        value={calorieTarget}
                        onChange={(e) => setCalorieTarget(Number(e.target.value))}
                        placeholder="2000"
                        className="glass-input w-full rounded-xl pl-10.5 pr-4 py-2.5 text-xs text-white"
                      />
                    </div>
                  </div>
                </>
              )}

              <div>
                <label className="block text-[10px] font-bold uppercase tracking-wider text-slate-500 mb-1.5">
                  Email Address
                </label>
                <div className="relative">
                  <Mail className="absolute left-3.5 top-3 h-4.5 w-4.5 text-slate-500" />
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="name@example.com"
                    className="glass-input w-full rounded-xl pl-10.5 pr-4 py-2.5 text-xs text-white"
                  />
                </div>
              </div>

              <div>
                <label className="block text-[10px] font-bold uppercase tracking-wider text-slate-500 mb-1.5">
                  Password
                </label>
                <div className="relative">
                  <Lock className="absolute left-3.5 top-3 h-4.5 w-4.5 text-slate-500" />
                  <input
                    type="password"
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="••••••••"
                    className="glass-input w-full rounded-xl pl-10.5 pr-4 py-2.5 text-xs text-white"
                  />
                </div>
              </div>

              <button
                type="submit"
                disabled={authLoading}
                className="w-full flex h-11 items-center justify-center gap-2 rounded-xl bg-gradient-to-tr from-indigo-600 to-violet-600 font-semibold text-xs text-white hover:from-indigo-500 hover:to-violet-500 disabled:opacity-50 transition-all shadow-lg shadow-indigo-600/10 mt-6"
              >
                <LogIn className="h-4 w-4" />
                {authLoading ? 'Signing processing...' : isRegister ? 'Register Account' : 'Sign In'}
              </button>
            </form>

            <div className="mt-6 text-center text-xs">
              <button
                onClick={() => {
                  setIsRegister(!isRegister);
                  setAuthError('');
                }}
                className="text-slate-400 hover:text-indigo-400 transition-colors"
              >
                {isRegister 
                  ? 'Already have an account? Sign in' 
                  : "Don't have an account? Sign up"}
              </button>
            </div>
            
            {/* Demo logs helper helper instructions */}
            {!isRegister && (
              <div className="mt-6 border-t border-slate-900 pt-5 text-center text-[10px] text-slate-500 leading-normal">
                To test the demo immediately, click Sign In with <br/> 
                <span className="font-bold text-slate-400">demo@example.com</span> and any password.
              </div>
            )}
          </div>
        </div>
      </div>
    );
  }

  // --- MAIN LAYOUT APP VIEWS ---
  return (
    <div className="min-h-screen bg-[#0b0f19]">
      <Sidebar 
        activeTab={activeTab} 
        setActiveTab={setActiveTab} 
        onLogout={handleLogout} 
      />
      
      <div className="flex flex-col">
        <Navbar 
          activeTab={activeTab} 
          setActiveTab={setActiveTab} 
          user={user} 
          onLogout={handleLogout}
          isMockMode={isMockMode}
        />
        
        <main className="flex-1 py-4">
          {renderActivePage()}
        </main>
      </div>
    </div>
  );
}

export default App;

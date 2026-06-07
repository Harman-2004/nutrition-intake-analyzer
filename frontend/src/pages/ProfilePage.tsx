import React, { useState } from 'react';
import { 
  User as UserIcon, 
  Mail, 
  Dumbbell, 
  Lock, 
  Save, 
  CheckCircle,
  Sparkles
} from 'lucide-react';
import type { User } from '../types';
import { apiService } from '../services/api';

interface ProfilePageProps {
  user: User | null;
  onProfileUpdate: (updatedUser: User) => void;
}

export const ProfilePage: React.FC<ProfilePageProps> = ({ 
  user, 
  onProfileUpdate 
}) => {
  const [fullName, setFullName] = useState(user?.full_name || '');
  const [email, setEmail] = useState(user?.email || '');
  const [calorieTarget, setCalorieTarget] = useState(user?.daily_calorie_target || 2000);
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  
  // Status states
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [successMsg, setSuccessMsg] = useState('');

  const handleUpdate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!fullName) {
      setError('Full Name is required');
      return;
    }
    if (calorieTarget < 500 || calorieTarget > 10000) {
      setError('Calorie target must be between 500 and 10000');
      return;
    }
    if (password) {
      if (password.length < 6) {
        setError('Password must be at least 6 characters long');
        return;
      }
      if (password !== confirmPassword) {
        setError('Passwords do not match');
        return;
      }
    }

    setLoading(true);
    setError('');
    setSuccessMsg('');

    try {
      const updatePayload: Record<string, any> = {
        full_name: fullName,
        email: email,
        daily_calorie_target: calorieTarget
      };
      
      if (password) {
        updatePayload.password = password;
      }

      const updatedUser = await apiService.updateProfile(updatePayload);
      onProfileUpdate(updatedUser);
      setSuccessMsg('Profile updated successfully!');
      setPassword('');
      setConfirmPassword('');
    } catch (err: any) {
      setError(err.message || 'Failed to update profile settings.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mx-auto max-w-4xl p-6 lg:pl-72">
      <div className="grid gap-6 md:grid-cols-3">
        
        {/* Profile Card Left (Read Only Details) */}
        <div className="glass-panel rounded-3xl p-6 shadow-xl flex flex-col items-center text-center relative overflow-hidden">
          <div className="absolute top-0 right-0 h-24 w-24 bg-indigo-500/5 rounded-full blur-2xl"></div>
          
          <div className="flex h-20 w-20 items-center justify-center rounded-full bg-indigo-500/10 text-indigo-400 border border-indigo-500/25 mb-4 shadow-inner">
            <UserIcon className="h-10 w-10" />
          </div>
          
          <h3 className="text-md font-bold text-white tracking-tight">{user?.full_name}</h3>
          <p className="text-xs text-slate-500 mt-1">{user?.email}</p>
          
          <div className="w-full border-t border-slate-900/60 my-5 pt-5 space-y-3.5 text-left text-xs">
            <div className="flex justify-between">
              <span className="text-slate-500">Member Since:</span>
              <span className="font-semibold text-slate-300">
                {user?.created_at 
                  ? new Date(user.created_at).toLocaleDateString([], { year: 'numeric', month: 'short' }) 
                  : 'N/A'}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Daily Target:</span>
              <span className="font-bold text-indigo-400">{user?.daily_calorie_target} kcal</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Database Engine:</span>
              <span className="rounded-full bg-slate-900 border border-slate-800/80 px-2 py-0.5 text-[9px] font-extrabold uppercase text-slate-400">
                {apiService.isMockMode() ? 'In-Browser Local' : 'Live PostgreSQL'}
              </span>
            </div>
          </div>
        </div>

        {/* Profile Editor Form Panel Right */}
        <div className="glass-panel rounded-3xl p-6 md:col-span-2 shadow-xl relative overflow-hidden">
          <div className="absolute top-0 right-0 h-40 w-40 bg-indigo-500/5 rounded-full blur-3xl -z-10"></div>
          
          <div className="mb-6">
            <h3 className="text-md font-bold text-white tracking-tight flex items-center gap-2">
              <Sparkles className="h-4.5 w-4.5 text-indigo-400" />
              Edit Profile Settings
            </h3>
            <p className="text-[10px] text-slate-500 mt-0.5">Customize your metrics and login credentials</p>
          </div>

          {successMsg && (
            <div className="mb-5 flex items-center gap-2.5 rounded-xl bg-emerald-500/10 border border-emerald-500/20 p-3.5 text-xs font-semibold text-emerald-400">
              <CheckCircle className="h-4.5 w-4.5" />
              {successMsg}
            </div>
          )}

          {error && (
            <div className="mb-5 rounded-xl bg-red-500/10 border border-red-500/20 p-3.5 text-xs font-semibold text-red-400">
              {error}
            </div>
          )}

          <form onSubmit={handleUpdate} className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              
              {/* Full Name */}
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
                    className="glass-input w-full rounded-xl pl-10.5 pr-4 py-2.5 text-xs text-white"
                  />
                </div>
              </div>

              {/* Email Address */}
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
                    className="glass-input w-full rounded-xl pl-10.5 pr-4 py-2.5 text-xs text-white"
                  />
                </div>
              </div>

              {/* Calorie target */}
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
                    className="glass-input w-full rounded-xl pl-10.5 pr-4 py-2.5 text-xs text-white"
                  />
                </div>
              </div>

            </div>

            {/* Change Password Block */}
            <div className="border-t border-slate-900/60 pt-5 mt-5">
              <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-4">Change Password</h4>
              <div className="grid gap-4 sm:grid-cols-2">
                
                {/* New Password */}
                <div>
                  <label className="block text-[10px] font-bold uppercase tracking-wider text-slate-500 mb-1.5">
                    New Password (optional)
                  </label>
                  <div className="relative">
                    <Lock className="absolute left-3.5 top-3 h-4.5 w-4.5 text-slate-500" />
                    <input
                      type="password"
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder="••••••••"
                      className="glass-input w-full rounded-xl pl-10.5 pr-4 py-2.5 text-xs text-white"
                    />
                  </div>
                </div>

                {/* Confirm Password */}
                <div>
                  <label className="block text-[10px] font-bold uppercase tracking-wider text-slate-500 mb-1.5">
                    Confirm New Password
                  </label>
                  <div className="relative">
                    <Lock className="absolute left-3.5 top-3 h-4.5 w-4.5 text-slate-500" />
                    <input
                      type="password"
                      value={confirmPassword}
                      onChange={(e) => setConfirmPassword(e.target.value)}
                      placeholder="••••••••"
                      className="glass-input w-full rounded-xl pl-10.5 pr-4 py-2.5 text-xs text-white"
                    />
                  </div>
                </div>

              </div>
            </div>

            {/* Submit Button */}
            <div className="flex justify-end border-t border-slate-900/60 pt-5 mt-6">
              <button
                type="submit"
                disabled={loading}
                className="flex items-center justify-center gap-2 rounded-xl bg-indigo-600 px-6 py-2.5 font-semibold text-xs text-white hover:bg-indigo-500 disabled:opacity-50 transition-all shadow-md shadow-indigo-600/10"
              >
                <Save className="h-4 w-4" />
                {loading ? 'Saving adjustments...' : 'Save Profile Details'}
              </button>
            </div>

          </form>
        </div>

      </div>
    </div>
  );
};

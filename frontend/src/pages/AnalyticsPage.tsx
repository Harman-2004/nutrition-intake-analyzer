import React, { useEffect, useState } from 'react';
import { TrendingUp } from 'lucide-react';
import type { NutritionSummary, DietLog } from '../types';
import { apiService } from '../services/api';

export const AnalyticsPage: React.FC = () => {
  const [summary, setSummary] = useState<NutritionSummary | null>(null);
  const [history, setHistory] = useState<DietLog[]>([]);
  const [loading, setLoading] = useState(true);

  const loadData = async () => {
    try {
      setLoading(true);
      
      const today = new Date();
      const todayStr = today.toISOString().split('T')[0];
      
      // Fetch past 7 days
      const start = new Date(today.getTime() - 6 * 24 * 60 * 60 * 1000);
      const startStr = start.toISOString().split('T')[0];
      
      const stats = await apiService.getSummary(startStr, todayStr);
      const pastLogs = await apiService.getLogs(startStr, todayStr);
      
      setSummary(stats);
      setHistory(pastLogs);
    } catch (error) {
      console.error("Error loading analytics data", error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const getDayAbbreviation = (dateStr: string) => {
    const days = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
    const date = new Date(dateStr);
    return days[date.getDay()];
  };

  if (loading) {
    return (
      <div className="flex min-height-[60vh] items-center justify-center p-8 lg:pl-72">
        <div className="h-10 w-10 animate-spin rounded-full border-4 border-indigo-500 border-t-transparent"></div>
      </div>
    );
  }

  const dailyLogs = summary?.daily_logs || [];
  const calorieTarget = summary?.daily_calorie_target || 2000;
  
  // Find maximum calories logged to scale the bar chart appropriately (fallback to target if max is low)
  const maxCal = Math.max(...dailyLogs.map(d => d.totals.calories), calorieTarget, 1000);
  
  // Chart dimensions
  const chartHeight = 150;
  const paddingBottom = 24;

  return (
    <div className="mx-auto max-w-7xl p-6 lg:pl-72">
      
      {/* 1. Summary aggregations grid */}
      <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
        
        {/* Average Calories Card */}
        <div className="glass-panel rounded-2xl p-5 shadow-md border border-slate-800/40 relative overflow-hidden">
          <div className="absolute top-0 right-0 h-16 w-16 bg-orange-500/5 rounded-full blur-xl"></div>
          <p className="text-[10px] font-bold uppercase tracking-wider text-slate-500">Average Calories</p>
          <div className="mt-3 flex items-baseline justify-between">
            <h4 className="text-xl font-extrabold text-white">
              {Math.round(summary?.average_daily_intake.calories || 0)} <span className="text-xs font-semibold text-slate-400">kcal</span>
            </h4>
            <span className="flex items-center text-[10px] font-bold text-orange-400">
              Daily Avg
            </span>
          </div>
        </div>

        {/* Average Protein Card */}
        <div className="glass-panel rounded-2xl p-5 shadow-md border border-slate-800/40 relative overflow-hidden">
          <div className="absolute top-0 right-0 h-16 w-16 bg-indigo-500/5 rounded-full blur-xl"></div>
          <p className="text-[10px] font-bold uppercase tracking-wider text-slate-500">Average Protein</p>
          <div className="mt-3 flex items-baseline justify-between">
            <h4 className="text-xl font-extrabold text-white">
              {Math.round(summary?.average_daily_intake.protein || 0)} <span className="text-xs font-semibold text-slate-400">g</span>
            </h4>
            <span className="flex items-center text-[10px] font-bold text-indigo-400">
              Muscle
            </span>
          </div>
        </div>

        {/* Average Carbs Card */}
        <div className="glass-panel rounded-2xl p-5 shadow-md border border-slate-800/40 relative overflow-hidden">
          <div className="absolute top-0 right-0 h-16 w-16 bg-emerald-500/5 rounded-full blur-xl"></div>
          <p className="text-[10px] font-bold uppercase tracking-wider text-slate-500">Average Carbs</p>
          <div className="mt-3 flex items-baseline justify-between">
            <h4 className="text-xl font-extrabold text-white">
              {Math.round(summary?.average_daily_intake.carbs || 0)} <span className="text-xs font-semibold text-slate-400">g</span>
            </h4>
            <span className="flex items-center text-[10px] font-bold text-emerald-400">
              Energy
            </span>
          </div>
        </div>

        {/* Average Fats Card */}
        <div className="glass-panel rounded-2xl p-5 shadow-md border border-slate-800/40 relative overflow-hidden">
          <div className="absolute top-0 right-0 h-16 w-16 bg-amber-500/5 rounded-full blur-xl"></div>
          <p className="text-[10px] font-bold uppercase tracking-wider text-slate-500">Average Fats</p>
          <div className="mt-3 flex items-baseline justify-between">
            <h4 className="text-xl font-extrabold text-white">
              {Math.round(summary?.average_daily_intake.fat || 0)} <span className="text-xs font-semibold text-slate-400">g</span>
            </h4>
            <span className="flex items-center text-[10px] font-bold text-amber-400">
              Hormones
            </span>
          </div>
        </div>

      </div>

      {/* 2. Custom SVG Bar Chart */}
      <div className="glass-panel rounded-3xl p-6 mt-6 shadow-lg relative overflow-hidden">
        <div className="absolute top-0 right-0 h-40 w-40 bg-indigo-500/5 rounded-full blur-3xl -z-10"></div>
        
        <div className="mb-6 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
          <div>
            <h3 className="text-md font-bold text-white flex items-center gap-1.5">
              <TrendingUp className="h-4.5 w-4.5 text-indigo-400" />
              Weekly Intake Chart
            </h3>
            <p className="text-[10px] text-slate-500 mt-0.5">Calorie intake compared to your target threshold</p>
          </div>
          <div className="flex items-center gap-3 text-xs text-slate-400">
            <span className="flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded bg-indigo-500"></span> Calorie Count
            </span>
            <span className="flex items-center gap-1.5">
              <span className="border-t border-dashed border-red-500/70 w-5"></span> Calorie Target ({calorieTarget} kcal)
            </span>
          </div>
        </div>

        {/* SVG rendering the bar chart */}
        <div className="relative w-full h-[180px] mt-4 flex items-end">
          
          {/* Target line placement */}
          <div 
            className="absolute left-0 right-0 border-t border-dashed border-red-500/40 z-10 transition-all duration-300 pointer-events-none"
            style={{ bottom: `${(calorieTarget / maxCal) * chartHeight + paddingBottom}px` }}
          >
            <span className="absolute right-0 -top-5 rounded bg-red-950/80 border border-red-900/50 px-1.5 py-0.5 text-[8px] font-extrabold text-red-400 tracking-wider">
              TARGET LIMIT
            </span>
          </div>

          <div className="flex w-full justify-between items-end px-2 sm:px-6 z-20">
            {dailyLogs.map((day, idx) => {
              const calVal = day.totals.calories;
              const barHeight = (calVal / maxCal) * chartHeight;
              const dayLabel = getDayAbbreviation(day.log_date);
              
              return (
                <div key={idx} className="flex flex-col items-center flex-1 group">
                  
                  {/* Tooltip value */}
                  <div className="opacity-0 group-hover:opacity-100 mb-1 transition-opacity duration-200 bg-slate-900 text-slate-200 rounded px-1.5 py-0.5 text-[9px] font-bold border border-slate-800 shadow-md">
                    {Math.round(calVal)} kcal
                  </div>

                  {/* Colored bar */}
                  <div 
                    className="w-8 sm:w-12 rounded-t-lg bg-gradient-to-t from-indigo-600/90 to-indigo-500 transition-all duration-500 group-hover:from-indigo-500 group-hover:to-violet-500 group-hover:shadow-md group-hover:shadow-indigo-500/10 cursor-pointer"
                    style={{ height: `${Math.max(barHeight, 6)}px` }}
                  ></div>

                  {/* Day Label */}
                  <span className="mt-2 text-[10px] font-semibold text-slate-500 group-hover:text-slate-300">
                    {dayLabel}
                  </span>
                </div>
              );
            })}
          </div>

        </div>
      </div>

      {/* 3. History Feed Table */}
      <div className="mt-8">
        <h3 className="text-md font-bold text-white mb-4">Chronological History</h3>
        
        {history.length === 0 ? (
          <div className="glass-panel rounded-2xl p-6 text-center border-slate-900 border text-slate-500 text-xs">
            No logs found in this period.
          </div>
        ) : (
          <div className="glass-panel rounded-2xl overflow-hidden border border-slate-900">
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="bg-slate-900/60 border-b border-slate-800/80 text-[10px] font-bold uppercase tracking-wider text-slate-400">
                    <th className="p-4">Date</th>
                    <th className="p-4">Natural Description</th>
                    <th className="p-4 text-right">Calories</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-900 text-xs">
                  {history.map((entry) => (
                    <tr key={entry.id} className="hover:bg-slate-900/20 text-slate-300 transition-colors">
                      <td className="p-4 text-[10px] font-semibold text-slate-400">
                        {new Date(entry.log_date).toLocaleDateString([], { month: 'short', day: 'numeric' })}
                      </td>
                      <td className="p-4 font-medium max-w-xl truncate italic whitespace-pre-line">
                        {entry.raw_text}
                      </td>
                      <td className="p-4 text-right font-bold text-white">
                        {Math.round(entry.total_calories)} kcal
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

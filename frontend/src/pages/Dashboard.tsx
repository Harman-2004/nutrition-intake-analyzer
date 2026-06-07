import React, { useEffect, useState } from 'react';
import { 
  Plus, 
  Trash2, 
  Coffee, 
  Flame, 
  ChevronDown,
  Edit2
} from 'lucide-react';
import type { DietLog, NutritionSummary } from '../types';
import { apiService } from '../services/api';

interface DashboardProps {
  onAddMealClick: () => void;
  onEditMealClick: (log: DietLog) => void;
}

export const Dashboard: React.FC<DashboardProps> = ({ 
  onAddMealClick,
  onEditMealClick
}) => {
  const [logs, setLogs] = useState<DietLog[]>([]);
  const [summary, setSummary] = useState<NutritionSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [expandedLogId, setExpandedLogId] = useState<string | null>(null);

  // Fetch today's data
  const loadData = async () => {
    try {
      setLoading(true);
      const todayStr = new Date().toISOString().split('T')[0];
      const todayLogs = await apiService.getLogs(todayStr, todayStr);
      const weeklySummary = await apiService.getSummary(todayStr, todayStr);
      setLogs(todayLogs);
      setSummary(weeklySummary);
    } catch (error) {
      console.error("Error loading dashboard data", error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleDelete = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    if (confirm('Are you sure you want to delete this log?')) {
      try {
        await apiService.deleteLog(id);
        loadData();
      } catch (error) {
        console.error("Error deleting log", error);
      }
    }
  };

  const toggleExpand = (id: string) => {
    setExpandedLogId(expandedLogId === id ? null : id);
  };

  const todayTotals = summary?.daily_logs[0]?.totals || {
    calories: 0,
    protein: 0,
    carbs: 0,
    fat: 0
  };

  const calorieTarget = summary?.daily_calorie_target || 2000;
  const calPercent = Math.min(Math.round((todayTotals.calories / calorieTarget) * 100), 100);
  
  // Calculate SVG circular dasharray
  const radius = 60;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (calPercent / 100) * circumference;

  if (loading) {
    return (
      <div className="flex min-height-[60vh] items-center justify-center p-8 lg:pl-72">
        <div className="h-10 w-10 animate-spin rounded-full border-4 border-indigo-500 border-t-transparent"></div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-7xl p-6 lg:pl-72">
      
      {/* 1. Nutrition Rings and Highlights */}
      <div className="grid gap-6 md:grid-cols-3">
        
        {/* Calorie Ring Tracker */}
        <div className="glass-panel rounded-3xl p-6 flex flex-col justify-center items-center text-center shadow-lg relative overflow-hidden">
          <div className="absolute top-0 right-0 h-32 w-32 bg-indigo-500/5 rounded-full blur-3xl -z-10"></div>
          
          <h3 className="text-slate-400 text-sm font-semibold mb-6 flex items-center gap-1.5 justify-center">
            <Flame className="h-4 w-4 text-orange-400" />
            Calorie Target
          </h3>
          
          <div className="relative flex items-center justify-center">
            {/* SVG circle ring loader */}
            <svg className="h-40 w-40 transform -rotate-90">
              <circle
                cx="80"
                cy="80"
                r={radius}
                className="stroke-slate-800"
                strokeWidth="10"
                fill="transparent"
              />
              <circle
                cx="80"
                cy="80"
                r={radius}
                className="stroke-indigo-500 transition-all duration-500 ease-out"
                strokeWidth="10"
                fill="transparent"
                strokeDasharray={circumference}
                strokeDashoffset={strokeDashoffset}
                strokeLinecap="round"
              />
            </svg>
            <div className="absolute flex flex-col items-center justify-center">
              <span className="text-3xl font-extrabold text-white">{Math.round(todayTotals.calories)}</span>
              <span className="text-xs text-slate-500">/ {calorieTarget} kcal</span>
            </div>
          </div>
          <div className="mt-5">
            <span className="rounded-full bg-indigo-500/10 px-3 py-1 text-xs font-bold text-indigo-400">
              {calPercent}% Completed
            </span>
          </div>
        </div>

        {/* Macros card */}
        <div className="glass-panel rounded-3xl p-6 md:col-span-2 flex flex-col justify-between shadow-lg">
          <h3 className="text-slate-400 text-sm font-semibold mb-5">Daily Macronutrients</h3>
          
          <div className="space-y-6">
            {/* Protein bar */}
            <div>
              <div className="flex justify-between text-sm mb-1.5">
                <span className="font-semibold text-slate-200 flex items-center gap-2">
                  <span className="h-2 w-2 rounded-full bg-indigo-400"></span>
                  Protein
                </span>
                <span className="text-slate-400 font-medium">
                  {Math.round(todayTotals.protein)}g / <span className="text-slate-500">120g</span>
                </span>
              </div>
              <div className="h-3 w-full rounded-full bg-slate-900 overflow-hidden">
                <div 
                  className="h-full rounded-full bg-gradient-to-r from-indigo-500 to-violet-500 transition-all duration-500"
                  style={{ width: `${Math.min((todayTotals.protein / 120) * 100, 100)}%` }}
                ></div>
              </div>
            </div>

            {/* Carbs bar */}
            <div>
              <div className="flex justify-between text-sm mb-1.5">
                <span className="font-semibold text-slate-200 flex items-center gap-2">
                  <span className="h-2 w-2 rounded-full bg-emerald-400"></span>
                  Carbohydrates
                </span>
                <span className="text-slate-400 font-medium">
                  {Math.round(todayTotals.carbs)}g / <span className="text-slate-500">230g</span>
                </span>
              </div>
              <div className="h-3 w-full rounded-full bg-slate-900 overflow-hidden">
                <div 
                  className="h-full rounded-full bg-gradient-to-r from-emerald-500 to-teal-500 transition-all duration-500"
                  style={{ width: `${Math.min((todayTotals.carbs / 230) * 100, 100)}%` }}
                ></div>
              </div>
            </div>

            {/* Fat bar */}
            <div>
              <div className="flex justify-between text-sm mb-1.5">
                <span className="font-semibold text-slate-200 flex items-center gap-2">
                  <span className="h-2 w-2 rounded-full bg-amber-400"></span>
                  Fats
                </span>
                <span className="text-slate-400 font-medium">
                  {Math.round(todayTotals.fat)}g / <span className="text-slate-500">65g</span>
                </span>
              </div>
              <div className="h-3 w-full rounded-full bg-slate-900 overflow-hidden">
                <div 
                  className="h-full rounded-full bg-gradient-to-r from-amber-500 to-orange-500 transition-all duration-500"
                  style={{ width: `${Math.min((todayTotals.fat / 65) * 100, 100)}%` }}
                ></div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* 2. Today's Meal Logs */}
      <div className="mt-8">
        <div className="mb-5 flex items-center justify-between">
          <h3 className="text-lg font-bold text-white tracking-tight">Today's Diet Logs</h3>
          <button
            onClick={onAddMealClick}
            className="flex items-center gap-1.5 rounded-xl bg-indigo-600 px-4 py-2 text-xs font-bold text-white hover:bg-indigo-500 transition-all shadow-md shadow-indigo-600/10"
          >
            <Plus className="h-3.5 w-3.5" /> Log Daily Diet
          </button>
        </div>

        {logs.length === 0 ? (
          /* Empty State */
          <div className="glass-panel rounded-3xl p-10 text-center border-dashed border-2 border-slate-800">
            <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-indigo-500/10 text-indigo-400 mb-4">
              <Coffee className="h-7 w-7" />
            </div>
            <h4 className="text-md font-semibold text-white mb-1">No diet logs found today</h4>
            <p className="text-sm text-slate-500 mb-6 max-w-sm mx-auto">
              Record what you ate for breakfast, lunch, and dinner to aggregate your nutrition.
            </p>
            <button
              onClick={onAddMealClick}
              className="rounded-xl bg-slate-900 hover:bg-slate-800 text-slate-300 border border-slate-800 px-4.5 py-2.5 text-xs font-bold transition-all"
            >
              Analyze Your Daily Diet
            </button>
          </div>
        ) : (
          /* Diet Logs list */
          <div className="space-y-4">
            {logs.map((log) => {
              const isExpanded = expandedLogId === log.id;
              
              return (
                <div
                  key={log.id}
                  onClick={() => toggleExpand(log.id)}
                  className="glass-card hover:bg-slate-800/40 rounded-2xl p-5 border border-slate-800/50 cursor-pointer transition-all duration-200"
                >
                  <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
                    {/* Log info */}
                    <div className="flex items-start gap-4">
                      <div className="text-2xl mt-0.5">🗓️</div>
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="text-xs font-bold uppercase text-slate-400 tracking-wider">
                            Diet Log
                          </span>
                          <span className="text-[10px] text-slate-500 font-medium">
                            {new Date(log.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                          </span>
                        </div>
                        <p className="text-sm font-medium text-slate-200 mt-1.5 whitespace-pre-line line-clamp-2 italic max-w-xl">
                          {log.raw_text}
                        </p>
                      </div>
                    </div>

                    {/* Diet Log Nutrition breakdown */}
                    <div className="flex items-center justify-between sm:justify-end gap-6 border-t border-slate-900 pt-3 sm:border-0 sm:pt-0">
                      <div className="flex gap-4.5 text-right">
                        <div>
                          <p className="text-xs text-slate-500">Calories</p>
                          <p className="text-sm font-extrabold text-white">{Math.round(log.total_calories)} kcal</p>
                        </div>
                        <div className="hidden md:block">
                          <p className="text-xs text-slate-500">Protein</p>
                          <p className="text-sm font-bold text-indigo-400">{Math.round(log.total_protein)}g</p>
                        </div>
                        <div className="hidden md:block">
                          <p className="text-xs text-slate-500">Carbs</p>
                          <p className="text-sm font-bold text-emerald-400">{Math.round(log.total_carbs)}g</p>
                        </div>
                        <div className="hidden md:block">
                          <p className="text-xs text-slate-500">Fat</p>
                          <p className="text-sm font-bold text-amber-400">{Math.round(log.total_fat)}g</p>
                        </div>
                      </div>
                      
                      <div className="flex items-center gap-1.5">
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            onEditMealClick(log);
                          }}
                          className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-900 hover:text-indigo-400 transition-all border border-slate-900 hover:border-slate-800"
                        >
                          <Edit2 className="h-3.5 w-3.5" />
                        </button>
                        <button
                          onClick={(e) => handleDelete(log.id, e)}
                          className="rounded-lg p-1.5 text-slate-500 hover:bg-red-500/10 hover:text-red-400 transition-all"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                        <ChevronDown className={`h-4 w-4 text-slate-500 transition-transform ${isExpanded ? 'rotate-180' : ''}`} />
                      </div>
                    </div>
                  </div>

                  {/* Expanded individual foods list */}
                  {isExpanded && log.food_items && (
                    <div className="mt-5 border-t border-slate-900/60 pt-4 animate-fadeIn">
                      <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-3">Parsed Ingredients</h4>
                      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                        {log.food_items.map((food, idx) => (
                          <div key={idx} className="bg-slate-950/40 rounded-xl p-3 border border-slate-900">
                            <div className="flex items-center justify-between gap-2">
                              <p className="text-sm font-bold text-white truncate">{food.name}</p>
                              {food.meal_time && (
                                <span className="text-[8px] font-extrabold uppercase tracking-wider text-slate-400 bg-slate-900/60 px-1.5 py-0.5 rounded shrink-0">
                                  {food.meal_time === 'morning' ? '🌅 Morn' : food.meal_time === 'afternoon' ? '☀️ Noon' : food.meal_time === 'evening' ? '🌆 Eve' : '🌙 Night'}
                                </span>
                              )}
                            </div>
                            <p className="text-[10px] text-slate-500 mt-0.5">{food.quantity} {food.unit}</p>
                            <div className="mt-2.5 flex justify-between text-xs border-t border-slate-900 pt-2 text-slate-400">
                              <span>🔥 {Math.round(food.calories)} kcal</span>
                              <span>💪 P: {Math.round(food.protein)}g</span>
                              <span>🍞 C: {Math.round(food.carbs)}g</span>
                              <span>🥑 F: {Math.round(food.fat)}g</span>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
};

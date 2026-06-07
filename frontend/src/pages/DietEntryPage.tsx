import React, { useState, useEffect } from 'react';
import { 
  Sparkles, 
  Plus, 
  Trash2, 
  Flame, 
  Save, 
  ArrowLeft,
  RotateCcw
} from 'lucide-react';
import type { FoodItem, AnalyzeResponse, DietLog } from '../types';
import { apiService } from '../services/api';

interface DietEntryPageProps {
  onSaveSuccess: () => void;
  editingLog: DietLog | null;
  onCancelEdit: () => void;
}

export const DietEntryPage: React.FC<DietEntryPageProps> = ({ 
  onSaveSuccess,
  editingLog,
  onCancelEdit
}) => {
  const [inputText, setInputText] = useState('');
  const [entryDate, setEntryDate] = useState<string>(new Date().toISOString().split('T')[0]);
  
  // App States
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisStep, setAnalysisStep] = useState(0);
  const [parsedData, setParsedData] = useState<AnalyzeResponse | null>(null);
  const [isSaving, setIsSaving] = useState(false);

  // Initialize if editing
  useEffect(() => {
    if (editingLog) {
      setInputText(editingLog.raw_text);
      setEntryDate(editingLog.log_date);
      setParsedData({
        total_calories: editingLog.total_calories,
        total_protein: editingLog.total_protein,
        total_carbs: editingLog.total_carbs,
        total_fat: editingLog.total_fat,
        food_items: editingLog.food_items || []
      });
    } else {
      setInputText('');
      setEntryDate(new Date().toISOString().split('T')[0]);
      setParsedData(null);
    }
  }, [editingLog]);

  // Simulated AI steps
  const loadingSteps = [
    "Analyzing daily food description text...",
    "Splitting entry into breakfast, lunch, and dinner segments...",
    "Extracting specific foods (chapati, eggs, dal, chicken curry)...",
    "Calculating calorie weights and macronutrients...",
    "Finalizing aggregate nutritional values..."
  ];

  const handleAnalyze = async () => {
    if (!inputText.trim()) return;

    setIsAnalyzing(true);
    setAnalysisStep(0);
    setParsedData(null);

    // Simulate stepping through the parsing sequence
    const interval = setInterval(() => {
      setAnalysisStep((prev) => {
        if (prev < loadingSteps.length - 1) {
          return prev + 1;
        }
        clearInterval(interval);
        return prev;
      });
    }, 400);

    try {
      const response = await apiService.analyze(inputText, entryDate);
      
      // Keep loading visible briefly for high-fidelity feeling
      setTimeout(() => {
        setParsedData(response);
        setIsAnalyzing(false);
        clearInterval(interval);
      }, 2000);
    } catch (error) {
      console.error("Analysis failed", error);
      setIsAnalyzing(false);
      clearInterval(interval);
      alert("Analysis failed. Please try again.");
    }
  };

  // Inline edits for individual food items
  const handleItemChange = (index: number, field: keyof FoodItem, value: any) => {
    if (!parsedData) return;
    
    const updatedItems = [...parsedData.food_items];
    const item = { ...updatedItems[index], [field]: value };
    
    // Recalculate calories and macros if quantity changes
    if (field === 'quantity') {
      const qty = Number(value);
      const baseCal = item.base_calories !== undefined ? item.base_calories : (item.calories / (updatedItems[index].quantity || 1));
      const baseProt = item.base_protein !== undefined ? item.base_protein : (item.protein / (updatedItems[index].quantity || 1));
      const baseCarb = item.base_carbs !== undefined ? item.base_carbs : (item.carbs / (updatedItems[index].quantity || 1));
      const baseFat = item.base_fat !== undefined ? item.base_fat : (item.fat / (updatedItems[index].quantity || 1));

      item.base_calories = baseCal;
      item.base_protein = baseProt;
      item.base_carbs = baseCarb;
      item.base_fat = baseFat;

      if (isFinite(qty) && qty >= 0) {
        item.calories = Math.round(baseCal * qty * 10) / 10;
        item.protein = Math.round(baseProt * qty * 10) / 10;
        item.carbs = Math.round(baseCarb * qty * 10) / 10;
        item.fat = Math.round(baseFat * qty * 10) / 10;
      }
    }
    
    updatedItems[index] = item;
    
    // Re-evaluate aggregate totals
    const totalCal = updatedItems.reduce((acc, item) => acc + Number(item.calories || 0), 0);
    const totalProt = updatedItems.reduce((acc, item) => acc + Number(item.protein || 0), 0);
    const totalCarb = updatedItems.reduce((acc, item) => acc + Number(item.carbs || 0), 0);
    const totalFat = updatedItems.reduce((acc, item) => acc + Number(item.fat || 0), 0);

    setParsedData({
      ...parsedData,
      total_calories: Math.round(totalCal * 10) / 10,
      total_protein: Math.round(totalProt * 10) / 10,
      total_carbs: Math.round(totalCarb * 10) / 10,
      total_fat: Math.round(totalFat * 10) / 10,
      food_items: updatedItems
    });
  };

  const handleDeleteItem = (index: number) => {
    if (!parsedData) return;
    const updatedItems = parsedData.food_items.filter((_, idx) => idx !== index);
    
    const totalCal = updatedItems.reduce((acc, item) => acc + Number(item.calories || 0), 0);
    const totalProt = updatedItems.reduce((acc, item) => acc + Number(item.protein || 0), 0);
    const totalCarb = updatedItems.reduce((acc, item) => acc + Number(item.carbs || 0), 0);
    const totalFat = updatedItems.reduce((acc, item) => acc + Number(item.fat || 0), 0);

    setParsedData({
      ...parsedData,
      total_calories: Math.round(totalCal * 10) / 10,
      total_protein: Math.round(totalProt * 10) / 10,
      total_carbs: Math.round(totalCarb * 10) / 10,
      total_fat: Math.round(totalFat * 10) / 10,
      food_items: updatedItems
    });
  };

  const handleAddItem = () => {
    if (!parsedData) return;
    const newItem: FoodItem = {
      name: 'Custom Ingredient',
      quantity: 1,
      unit: 'serving',
      calories: 100,
      protein: 5,
      carbs: 15,
      fat: 2
    };
    
    const updatedItems = [...parsedData.food_items, newItem];
    
    setParsedData({
      ...parsedData,
      total_calories: parsedData.total_calories + 100,
      total_protein: parsedData.total_protein + 5,
      total_carbs: parsedData.total_carbs + 15,
      total_fat: parsedData.total_fat + 2,
      food_items: updatedItems
    });
  };

  const handleSave = async () => {
    if (!parsedData) return;
    setIsSaving(true);
    try {
      const logPayload = {
        raw_text: inputText,
        log_date: entryDate,
        total_calories: parsedData.total_calories,
        total_protein: parsedData.total_protein,
        total_carbs: parsedData.total_carbs,
        total_fat: parsedData.total_fat,
        food_items: parsedData.food_items
      };

      if (editingLog) {
        await apiService.updateLog(editingLog.id, logPayload);
      } else {
        await apiService.createLog(logPayload);
      }
      onSaveSuccess();
    } catch (e) {
      console.error("Save log failed", e);
      alert("Failed to save diet log.");
    } finally {
      setIsSaving(false);
    }
  };

  const handleReset = () => {
    setParsedData(null);
    setInputText('');
  };

  const renderFoodGroup = (groupItems: FoodItem[], title: string, icon: string, colorClass: string) => {
    const itemsWithOriginalIndex = parsedData
      ? parsedData.food_items
          .map((item, idx) => ({ item, originalIdx: idx }))
          .filter(({ item }) => {
            const itemTime = item.meal_time || 'morning';
            if (title.toLowerCase().includes('morning')) return itemTime === 'morning';
            if (title.toLowerCase().includes('afternoon')) return itemTime === 'afternoon';
            if (title.toLowerCase().includes('evening')) return itemTime === 'evening';
            return itemTime === 'night';
          })
      : [];

    return (
      <div className="space-y-3">
        <h4 className={`text-xs font-bold uppercase tracking-wider flex items-center gap-1.5 ${colorClass} mt-2`}>
          <span>{icon}</span> {title}
        </h4>
        {itemsWithOriginalIndex.length === 0 ? (
          <p className="text-[11px] text-slate-600 italic pl-5 py-2.5 bg-slate-950/20 rounded-xl border border-slate-900/40">No items categorized here.</p>
        ) : (
          <div className="space-y-3">
            {itemsWithOriginalIndex.map(({ item, originalIdx }) => (
              <div 
                key={originalIdx} 
                className="glass-card rounded-2xl p-4 border border-slate-800/80 hover:border-slate-700/80 transition-all duration-300 flex flex-col gap-3 relative overflow-hidden group shadow-md"
              >
                <div className="absolute top-0 left-0 w-1.5 h-full bg-gradient-to-b from-indigo-500 to-violet-500 opacity-0 group-hover:opacity-100 transition-opacity duration-300"></div>

                {/* Food Name */}
                <div>
                  <label className="block text-[9px] font-bold uppercase tracking-wider text-slate-500 mb-1">
                    Food Item Name
                  </label>
                  <input
                    type="text"
                    value={item.name}
                    onChange={(e) => handleItemChange(originalIdx, 'name', e.target.value)}
                    className="glass-input w-full rounded-xl px-3 py-2 text-xs text-white font-medium"
                  />
                </div>

                {/* Qty, Unit, and Time of Day dropdown */}
                <div className="grid grid-cols-3 gap-3">
                  <div>
                    <label className="block text-[9px] font-bold uppercase tracking-wider text-slate-500 mb-1">
                      Qty
                    </label>
                    <input
                      type="number"
                      min="0.01"
                      step="any"
                      value={item.quantity}
                      onChange={(e) => handleItemChange(originalIdx, 'quantity', Number(e.target.value))}
                      className="glass-input w-full rounded-xl px-3 py-2 text-xs text-white font-semibold"
                    />
                  </div>
                  <div>
                    <label className="block text-[9px] font-bold uppercase tracking-wider text-slate-500 mb-1">
                      Unit
                    </label>
                    <input
                      type="text"
                      value={item.unit}
                      onChange={(e) => handleItemChange(originalIdx, 'unit', e.target.value)}
                      className="glass-input w-full rounded-xl px-3 py-2 text-xs text-slate-300 font-medium"
                    />
                  </div>
                  <div>
                    <label className="block text-[9px] font-bold uppercase tracking-wider text-slate-500 mb-1">
                      Time slot
                    </label>
                    <select
                      value={item.meal_time || 'morning'}
                      onChange={(e) => handleItemChange(originalIdx, 'meal_time', e.target.value)}
                      className="glass-input w-full rounded-xl px-2 py-2 text-[10px] text-white font-medium cursor-pointer"
                    >
                      <option value="morning">🌅 Morning</option>
                      <option value="afternoon">☀️ Noon</option>
                      <option value="evening">🌆 Evening</option>
                      <option value="night">🌙 Night</option>
                    </select>
                  </div>
                </div>

                {/* Estimated energy and delete */}
                <div className="flex items-center justify-between border-t border-slate-900/40 pt-2.5 mt-0.5">
                  <div className="flex items-center gap-1.5">
                    <span className="text-[10px] font-extrabold text-orange-400 bg-orange-500/10 px-2 py-0.5 rounded-md">
                      🔥 {Math.round(item.calories)} kcal
                    </span>
                  </div>
                  
                  <button
                    onClick={() => handleDeleteItem(originalIdx)}
                    className="rounded-lg p-1.5 text-slate-400 hover:bg-red-500/10 hover:text-red-400 transition-all cursor-pointer"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    );
  };

  return (
    <div className="mx-auto max-w-7xl p-6 lg:pl-72">
      
      {/* Header / Breadcrumb */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
        <div>
          <h2 className="text-xl font-bold text-white tracking-tight flex items-center gap-2">
            <Sparkles className="h-5.5 w-5.5 text-indigo-400" />
            {editingLog ? 'Edit Daily Diet Log' : 'AI Diet Log Playground'}
          </h2>
          <p className="text-xs text-slate-500 mt-1">
            Log your meals in natural language, adjust parsed entries, and review nutritional aggregates.
          </p>
        </div>
        
        <div className="flex items-center gap-3">
          <div className="flex flex-col">
            <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500 mb-1">Log Date</span>
            <input
              type="date"
              value={entryDate}
              onChange={(e) => setEntryDate(e.target.value)}
              disabled={isAnalyzing}
              className="glass-input rounded-xl px-3 py-2 text-xs text-slate-300 font-semibold cursor-pointer"
            />
          </div>
          {(parsedData || editingLog) && (
            <button 
              onClick={editingLog ? onCancelEdit : () => setParsedData(null)}
              className="h-[37px] mt-4 flex items-center gap-1.5 rounded-xl bg-slate-900 border border-slate-800 px-3.5 text-xs font-bold text-slate-400 hover:text-white transition-all cursor-pointer"
            >
              <ArrowLeft className="h-4 w-4" /> {editingLog ? 'Back' : 'Clear'}
            </button>
          )}
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        
        {/* COLUMN 1: Raw text input area (4 columns on large screens) */}
        <div className="lg:col-span-4 flex flex-col gap-5">
          <div className="glass-panel rounded-3xl p-5 shadow-xl relative overflow-hidden flex flex-col gap-4">
            <div className="absolute top-0 right-0 h-32 w-32 bg-indigo-500/5 rounded-full blur-3xl -z-10"></div>
            
            <h3 className="text-sm font-bold text-slate-200 tracking-tight flex items-center gap-2">
              📝 Diet Description
            </h3>
            
            <textarea
              value={inputText}
              onChange={(e) => setInputText(e.target.value)}
              placeholder="e.g., Today I had 2 boiled eggs in the morning with a glass of milk and later ate a banana around noon."
              rows={12}
              disabled={isAnalyzing}
              className="glass-input w-full rounded-2xl p-4 text-sm text-slate-100 placeholder-slate-600 resize-none font-mono leading-relaxed"
            />

            <button
              onClick={handleAnalyze}
              disabled={isAnalyzing || !inputText.trim()}
              className="w-full flex h-11 items-center justify-center gap-2 rounded-xl bg-gradient-to-tr from-indigo-600 to-violet-600 font-semibold text-xs text-white hover:from-indigo-500 hover:to-violet-500 disabled:opacity-40 disabled:pointer-events-none transition-all shadow-lg shadow-indigo-600/10 cursor-pointer"
            >
              <Sparkles className="h-4 w-4" />
              {parsedData ? '🔄 Re-Analyze & Update' : 'Analyze Diet Description'}
            </button>

            {/* PARSER LOADING SEQUENCE (in column 1) */}
            {isAnalyzing && (
              <div className="border-t border-slate-900/60 pt-4 flex flex-col justify-center items-center py-2 animate-fadeIn">
                <div className="h-7 w-7 animate-spin rounded-full border-3 border-indigo-500 border-t-transparent mb-3"></div>
                <div className="w-full bg-slate-950 rounded-full h-1 overflow-hidden mb-2">
                  <div 
                    className="bg-indigo-500 h-full rounded-full transition-all duration-300"
                    style={{ width: `${((analysisStep + 1) / loadingSteps.length) * 100}%` }}
                  ></div>
                </div>
                <p className="text-[10px] text-slate-400 font-medium text-center italic animate-pulse">
                  {loadingSteps[analysisStep]}
                </p>
              </div>
            )}
          </div>
        </div>

        {/* COLUMN 2 & 3: Results Display (8 columns on large screens) */}
        <div className="lg:col-span-8">
          {!parsedData ? (
            /* EMPTY STATE: Waiting for analysis */
            <div className="glass-panel rounded-3xl p-10 text-center border-dashed border-2 border-slate-800/80 min-h-[400px] flex flex-col justify-center items-center">
              <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-indigo-500/10 text-indigo-400 mb-4 animate-pulse">
                <Sparkles className="h-7 w-7" />
              </div>
              <h4 className="text-md font-bold text-white mb-2">Awaiting Food Analysis</h4>
              <p className="text-xs text-slate-500 mb-4 max-w-md mx-auto leading-relaxed">
                Describe your daily diet logs in detail on the left panel (e.g. quantities, units, and meal times).
              </p>
              <div className="bg-slate-950/40 rounded-2xl p-4 border border-slate-900 max-w-md text-left text-[11px] text-slate-400 leading-normal space-y-2">
                <p className="font-bold text-slate-300">💡 Tips for best results:</p>
                <p>• Include clear numbers (e.g. <i>"2 eggs"</i>, <i>"250ml milk"</i>, <i>"1 banana"</i>).</p>
                <p>• Group chronologically using keywords like <i>"morning"</i>, <i>"noon"</i>, <i>"evening"</i> to split meal slots automatically.</p>
              </div>
            </div>
          ) : (
            /* PLAYGROUND GRID: Parsed Foods list and Daily Totals sidebar */
            <div className="grid gap-6 md:grid-cols-12">
              
              {/* Parsed Foods Grouped list (7 columns) */}
              <div className="md:col-span-7 glass-panel rounded-3xl p-5 shadow-xl flex flex-col gap-4">
                <div className="flex items-center justify-between mb-2">
                  <div>
                    <h3 className="text-sm font-bold text-white flex items-center gap-1.5">
                      🥗 Parsed Ingredients
                    </h3>
                    <p className="text-[10px] text-slate-500 mt-0.5">Time slots detected from description</p>
                  </div>
                  <button
                    onClick={handleAddItem}
                    className="flex items-center gap-1 rounded-xl bg-slate-900 hover:bg-slate-800 text-slate-300 border border-slate-800 px-3 py-1.5 text-xs font-bold transition-all cursor-pointer"
                  >
                    <Plus className="h-3.5 w-3.5" /> Add Food
                  </button>
                </div>

                <div className="space-y-6 max-h-[520px] overflow-y-auto pr-1">
                  {/* Group 1: Morning */}
                  {renderFoodGroup(parsedData.food_items, "Morning / Breakfast", "🌅", "text-indigo-400")}
                  
                  {/* Group 2: Afternoon */}
                  {renderFoodGroup(parsedData.food_items, "Afternoon / Noon", "☀️", "text-emerald-400")}
                  
                  {/* Group 3: Evening */}
                  {renderFoodGroup(parsedData.food_items, "Evening / Snacks", "🌆", "text-amber-400")}

                  {/* Group 4: Night */}
                  {renderFoodGroup(parsedData.food_items, "Night / Dinner", "🌙", "text-rose-400")}
                </div>
              </div>

              {/* Totals & Save Actions Panel (5 columns) */}
              <div className="md:col-span-5 flex flex-col gap-6">
                
                {/* Nutrition summary */}
                <div className="glass-panel rounded-3xl p-5 shadow-xl">
                  <h3 className="text-slate-400 text-xs font-bold uppercase tracking-wider mb-4">Daily Nutrition Totals</h3>
                  
                  <div className="bg-slate-950/60 rounded-2xl p-4 border border-slate-900 mb-5 flex items-center justify-between">
                    <div>
                      <p className="text-[9px] text-slate-500 font-bold uppercase tracking-wider">Total Calories</p>
                      <p className="text-2xl font-extrabold text-white mt-1">
                        {Math.round(parsedData.total_calories)} <span className="text-xs font-normal text-slate-500">kcal</span>
                      </p>
                    </div>
                    <div className="h-10 w-10 rounded-xl bg-orange-500/10 flex items-center justify-center text-orange-400">
                      <Flame className="h-5 w-5" />
                    </div>
                  </div>

                  <div className="space-y-3">
                    <div className="flex items-center justify-between text-xs border-b border-slate-900/60 pb-2.5">
                      <span className="text-slate-400 flex items-center gap-1.5">
                        <span className="h-2 w-2 rounded-full bg-indigo-400"></span> Protein
                      </span>
                      <span className="font-bold text-indigo-400">{Math.round(parsedData.total_protein)}g</span>
                    </div>
                    <div className="flex items-center justify-between text-xs border-b border-slate-900/60 pb-2.5">
                      <span className="text-slate-400 flex items-center gap-1.5">
                        <span className="h-2 w-2 rounded-full bg-emerald-400"></span> Carbs
                      </span>
                      <span className="font-bold text-emerald-400">{Math.round(parsedData.total_carbs)}g</span>
                    </div>
                    <div className="flex items-center justify-between text-xs pb-1">
                      <span className="text-slate-400 flex items-center gap-1.5">
                        <span className="h-2 w-2 rounded-full bg-amber-400"></span> Fats
                      </span>
                      <span className="font-bold text-amber-400">{Math.round(parsedData.total_fat)}g</span>
                    </div>
                  </div>
                </div>

                {/* Save and Reset Actions */}
                <div className="space-y-3">
                  <button
                    onClick={handleSave}
                    disabled={isSaving || parsedData.food_items.length === 0}
                    className="w-full flex items-center justify-center gap-2 rounded-2xl bg-indigo-600 py-3 font-semibold text-xs text-white hover:bg-indigo-500 disabled:opacity-40 disabled:pointer-events-none transition-all shadow-lg shadow-indigo-600/10 cursor-pointer"
                  >
                    <Save className="h-4 w-4" />
                    {isSaving ? "Saving Diet Log..." : editingLog ? "Update Diet Log" : "Save Diet Log"}
                  </button>

                  {!editingLog && (
                    <button
                      onClick={handleReset}
                      disabled={isSaving}
                      className="w-full flex items-center justify-center gap-2 rounded-2xl bg-slate-900 hover:bg-slate-800 border border-slate-800 py-3 font-semibold text-xs text-slate-400 transition-all cursor-pointer"
                    >
                      <RotateCcw className="h-4 w-4" />
                      Reset & Clear Page
                    </button>
                  )}
                </div>

              </div>
              
            </div>
          )}
        </div>

      </div>
    </div>
  );
};

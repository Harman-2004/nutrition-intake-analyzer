export interface User {
  id: string;
  email: string;
  full_name: string;
  daily_calorie_target: number;
  created_at: string;
  updated_at: string;
}

export interface FoodItem {
  id?: string;
  name: string;
  quantity: number;
  unit: string;
  calories: number;
  protein: number;
  carbs: number;
  fat: number;
  meal_time?: 'morning' | 'afternoon' | 'evening' | 'night';
  base_calories?: number;
  base_protein?: number;
  base_carbs?: number;
  base_fat?: number;
  created_at?: string;
}

export interface DietLog {
  id: string;
  user_id: string;
  raw_text: string;
  log_date: string;
  total_calories: number;
  total_protein: number;
  total_carbs: number;
  total_fat: number;
  created_at: string;
  updated_at: string;
  food_items?: FoodItem[];
}

export interface AnalyzeRequest {
  text: string;
  log_date?: string;
}

export interface AnalyzeResponse {
  total_calories: number;
  total_protein: number;
  total_carbs: number;
  total_fat: number;
  food_items: FoodItem[];
}

export interface DaySummary {
  log_date: string;
  totals: {
    calories: number;
    protein: number;
    carbs: number;
    fat: number;
  };
}

export interface NutritionSummary {
  start_date: string;
  end_date: string;
  daily_logs: DaySummary[];
  average_daily_intake: {
    calories: number;
    protein: number;
    carbs: number;
    fat: number;
  };
  daily_calorie_target: number;
}

export interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
}

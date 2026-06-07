import type { 
  User, 
  DietLog, 
  FoodItem, 
  AnalyzeResponse, 
  NutritionSummary
} from '../types';

const API_BASE_URL = 'http://localhost:8000/api/v1';

// Heuristic to detect meal time based on keywords near the food name/index in the text log
export function detectMealTime(foodIndexOrName: string | number, text: string): 'morning' | 'afternoon' | 'evening' | 'night' {
  const lowerText = text.toLowerCase();
  let foodIndex = -1;
  
  if (typeof foodIndexOrName === 'number') {
    foodIndex = foodIndexOrName;
  } else {
    // Search for the food name or its words
    const lowerFood = foodIndexOrName.toLowerCase();
    foodIndex = lowerText.indexOf(lowerFood);
    
    if (foodIndex === -1) {
      // Try to match parts of the food name (e.g. if name is "Medium Banana", search for "banana")
      const words = lowerFood.split(/[\s,()\/.\-+_]+/);
      for (const word of words) {
        if (word.length > 2 && !['large', 'medium', 'small', 'cooked', 'raw', 'whole', 'fresh', 'glass', 'piece', 'bowl', 'slice', 'fat', 'whole', 'breasts', 'breast', 'fillet', 'fillets'].includes(word)) {
          const wordIdx = lowerText.indexOf(word);
          if (wordIdx !== -1) {
            foodIndex = wordIdx;
            break;
          }
        }
      }
    }
  }
  
  const markers: { index: number; type: 'morning' | 'afternoon' | 'evening' | 'night' }[] = [];
  const morningKeywords = ['morning', 'breakfast', 'am', 'brunch', 'woke up'];
  const afternoonKeywords = ['afternoon', 'lunch', 'noon', 'midday'];
  const eveningKeywords = ['evening', 'snack', 'snacks', 'tea', '5-7pm', '5pm', '6pm', '7pm'];
  const nightKeywords = ['dinner', 'night', 'pm', 'supper', 'bedtime', 'late', '9pm', '10pm', '8pm'];
  
  const findIndices = (kw: string, type: 'morning' | 'afternoon' | 'evening' | 'night') => {
    let idx = lowerText.indexOf(kw);
    while (idx !== -1) {
      markers.push({ index: idx, type });
      idx = lowerText.indexOf(kw, idx + 1);
    }
  };
  
  morningKeywords.forEach(kw => findIndices(kw, 'morning'));
  afternoonKeywords.forEach(kw => findIndices(kw, 'afternoon'));
  eveningKeywords.forEach(kw => findIndices(kw, 'evening'));
  nightKeywords.forEach(kw => findIndices(kw, 'night'));
  
  if (markers.length === 0) {
    return 'morning';
  }
  
  let closestType: 'morning' | 'afternoon' | 'evening' | 'night' = 'morning';
  let minDistance = Infinity;
  
  markers.forEach(marker => {
    const refIndex = foodIndex !== -1 ? foodIndex : 0;
    const distance = Math.abs(marker.index - refIndex);
    if (distance < minDistance) {
      minDistance = distance;
      closestType = marker.type;
    }
  });
  
  return closestType;
}

// Helper to decode meal time from name prefix, e.g. "[morning] Egg"
export function decodeFoodItems(items?: FoodItem[], rawText?: string): FoodItem[] {
  if (!items) return [];
  return items.map((item) => {
    const qty = item.quantity || 1;
    let decodedName = item.name;
    let decodedMealTime = item.meal_time;

    const nameMatch = /^\[(morning|afternoon|evening|night)\]\s*(.*)$/.exec(item.name);
    if (nameMatch) {
      decodedMealTime = nameMatch[1] as 'morning' | 'afternoon' | 'evening' | 'night';
      decodedName = nameMatch[2];
    } else if (!decodedMealTime) {
      decodedMealTime = rawText ? detectMealTime(item.name, rawText) : 'morning';
    }

    return {
      ...item,
      name: decodedName,
      meal_time: decodedMealTime,
      base_calories: item.base_calories !== undefined ? item.base_calories : (item.calories / qty),
      base_protein: item.base_protein !== undefined ? item.base_protein : (item.protein / qty),
      base_carbs: item.base_carbs !== undefined ? item.base_carbs : (item.carbs / qty),
      base_fat: item.base_fat !== undefined ? item.base_fat : (item.fat / qty),
    };
  });
}

// Helper to encode meal time into name prefix, e.g. "[morning] Egg"
export function encodeFoodItems(items: FoodItem[]): FoodItem[] {
  return items.map(item => ({
    ...item,
    name: item.meal_time ? `[${item.meal_time}] ${item.name}` : item.name,
    quantity: item.quantity,
    unit: item.unit,
    calories: item.calories,
    protein: item.protein,
    carbs: item.carbs,
    fat: item.fat
  }));
}

// Toggle this to force mock mode or let it auto-detect based on backend availability
let useMock = false;

// Mock Database Keys in localStorage
const STORAGE_KEYS = {
  USERS: 'sna_users',
  LOGS: 'sna_logs',
  TOKEN: 'sna_token',
  CURRENT_USER: 'sna_current_user'
};

// Keyword dictionary for frontend simulation matching the backend parser
const MOCK_FOOD_DATABASE: Record<string, Omit<FoodItem, 'id'>> = {
  "egg": { name: "Large Scrambled Egg", quantity: 1, unit: "piece", calories: 70, protein: 6, carbs: 0.5, fat: 5 },
  "eggs": { name: "Large Scrambled Egg", quantity: 1, unit: "piece", calories: 70, protein: 6, carbs: 0.5, fat: 5 },
  "toast": { name: "Whole Wheat Toast", quantity: 1, unit: "slice", calories: 80, protein: 3, carbs: 15, fat: 1 },
  "oatmeal": { name: "Cooked Oatmeal", quantity: 1, unit: "bowl", calories: 150, protein: 5, carbs: 27, fat: 2.5 },
  "milk": { name: "Semi-skimmed Milk", quantity: 200, unit: "ml", calories: 100, protein: 6.8, carbs: 9.6, fat: 3.6 },
  "banana": { name: "Medium Banana", quantity: 1, unit: "piece", calories: 105, protein: 1.3, carbs: 27, fat: 0.3 },
  "coffee": { name: "Black Coffee", quantity: 1, unit: "cup", calories: 2, protein: 0.2, carbs: 0, fat: 0 },
  "chicken curry": { name: "Chicken Curry", quantity: 1, unit: "serving", calories: 280, protein: 28, carbs: 10, fat: 14 },
  "chicken": { name: "Grilled Chicken Breast", quantity: 150, unit: "g", calories: 250, protein: 46, carbs: 0, fat: 6 },
  "salad": { name: "Mixed Green Salad with Olive Oil", quantity: 1, unit: "plate", calories: 120, protein: 2, carbs: 8, fat: 10 },
  "rice": { name: "Brown Rice", quantity: 1, unit: "cup", calories: 215, protein: 5, carbs: 45, fat: 1.6 },
  "apple": { name: "Medium Red Apple", quantity: 1, unit: "piece", calories: 95, protein: 0.5, carbs: 25, fat: 0.3 },
  "salmon": { name: "Baked Salmon Fillet", quantity: 120, unit: "g", calories: 240, protein: 26, carbs: 0, fat: 15 },
  "avocado": { name: "Fresh Avocado", quantity: 0.5, unit: "piece", calories: 120, protein: 1.5, carbs: 6, fat: 11 },
  "chapati": { name: "Whole Wheat Chapati", quantity: 1, unit: "piece", calories: 80, protein: 3, carbs: 15, fat: 0.5 },
  "roti": { name: "Whole Wheat Roti", quantity: 1, unit: "piece", calories: 80, protein: 3, carbs: 15, fat: 0.5 },
  "rotis": { name: "Whole Wheat Roti", quantity: 1, unit: "piece", calories: 80, protein: 3, carbs: 15, fat: 0.5 },
  "poha": { name: "Cooked Poha", quantity: 1, unit: "plate", calories: 250, protein: 3.5, carbs: 45, fat: 6 },
  "tea": { name: "Milk Tea", quantity: 1, unit: "cup", calories: 60, protein: 1.5, carbs: 8, fat: 2.2 },
  "dal": { name: "Yellow Dal", quantity: 1, unit: "bowl", calories: 150, protein: 8, carbs: 24, fat: 2 },
  "curry": { name: "Mixed Vegetable Curry", quantity: 1, unit: "serving", calories: 180, protein: 4, carbs: 18, fat: 9 },
};

// Seed mock data if empty
if (!localStorage.getItem(STORAGE_KEYS.LOGS)) {
  const mockLogs: DietLog[] = [
    {
      id: 'mock-1',
      user_id: 'mock-user-id',
      raw_text: 'Breakfast:\n2 eggs\n1 banana\nBlack coffee',
      log_date: new Date(Date.now() - 2 * 24 * 60 * 60 * 1000).toISOString().split('T')[0],
      total_calories: 247,
      total_protein: 13.5,
      total_carbs: 28,
      total_fat: 10.3,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      food_items: [
        { name: 'Large Scrambled Egg', quantity: 2, unit: 'piece', calories: 140, protein: 12, carbs: 1, fat: 10 },
        { name: 'Medium Banana', quantity: 1, unit: 'piece', calories: 105, protein: 1.3, carbs: 27, fat: 0.3 },
        { name: 'Black Coffee', quantity: 1, unit: 'cup', calories: 2, protein: 0.2, carbs: 0, fat: 0 }
      ]
    },
    {
      id: 'mock-2',
      user_id: 'mock-user-id',
      raw_text: 'Lunch:\n2 chapati\ndal\nSalad',
      log_date: new Date(Date.now() - 1 * 24 * 60 * 60 * 1000).toISOString().split('T')[0],
      total_calories: 430,
      total_protein: 16,
      total_carbs: 62,
      total_fat: 13,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      food_items: [
        { name: 'Whole Wheat Chapati', quantity: 2, unit: 'piece', calories: 160, protein: 6, carbs: 30, fat: 1 },
        { name: 'Yellow Dal', quantity: 1, unit: 'bowl', calories: 150, protein: 8, carbs: 24, fat: 2 },
        { name: 'Mixed Green Salad with Olive Oil', quantity: 1, unit: 'plate', calories: 120, protein: 2, carbs: 8, fat: 10 }
      ]
    },
    {
      id: 'mock-3',
      user_id: 'mock-user-id',
      raw_text: 'Breakfast:\noatmeal with milk\nDinner:\nrice\nchicken curry',
      log_date: new Date().toISOString().split('T')[0],
      total_calories: 745,
      total_protein: 44.8,
      total_carbs: 91.6,
      total_fat: 21.7,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      food_items: [
        { name: 'Cooked Oatmeal', quantity: 1, unit: 'bowl', calories: 150, protein: 5, carbs: 27, fat: 2.5 },
        { name: 'Semi-skimmed Milk', quantity: 200, unit: 'ml', calories: 100, protein: 6.8, carbs: 9.6, fat: 3.6 },
        { name: 'Brown Rice', quantity: 1, unit: 'cup', calories: 215, protein: 5, carbs: 45, fat: 1.6 },
        { name: 'Chicken Curry', quantity: 1, unit: 'serving', calories: 280, protein: 28, carbs: 10, fat: 14 }
      ]
    }
  ];
  localStorage.setItem(STORAGE_KEYS.LOGS, JSON.stringify(mockLogs));
}

// Seed mock user if empty
if (!localStorage.getItem(STORAGE_KEYS.CURRENT_USER)) {
  const defaultUser: User = {
    id: 'mock-user-id',
    email: 'demo@example.com',
    full_name: 'Alex Nutritionist',
    daily_calorie_target: 2000,
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString()
  };
  localStorage.setItem(STORAGE_KEYS.CURRENT_USER, JSON.stringify(defaultUser));
  localStorage.setItem(STORAGE_KEYS.TOKEN, 'mock-jwt-token');
}

// Helper to make API headers
function getHeaders() {
  const token = localStorage.getItem(STORAGE_KEYS.TOKEN);
  const headers: Record<string, string> = {
    'Content-Type': 'application/json'
  };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  return headers;
}

// Helper to execute safe fetch with automatic fallback to mock database
async function safeFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
  if (useMock) {
    throw new Error('Forced Mock Mode');
  }

  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      headers: {
        ...getHeaders(),
        ...(options.headers || {})
      }
    });

    if (!response.ok) {
      if (response.status === 401) {
        // Token expired or invalid
        localStorage.removeItem(STORAGE_KEYS.TOKEN);
        localStorage.removeItem(STORAGE_KEYS.CURRENT_USER);
        window.location.reload();
      }
      const err = await response.json().catch(() => ({ detail: 'API Error' }));
      throw new Error(err.detail || 'Network response was not ok');
    }

    return await response.json();
  } catch (error: any) {
    // If connection failed (e.g. Server is down), switch to mock database
    if (error.name === 'TypeError' || error.message.includes('Failed to fetch')) {
      console.warn('Backend API server not reached. Switching to mock local storage database.');
      useMock = true;
      throw new Error('Fallback to mock database');
    }
    throw error;
  }
}

export const apiService = {
  // Check if server is running, resets mock state
  async checkHealth(): Promise<boolean> {
    try {
      const res = await fetch(`${API_BASE_URL.replace('/api/v1', '')}/`);
      if (res.ok) {
        useMock = false;
        return true;
      }
    } catch {
      useMock = true;
    }
    return false;
  },

  isMockMode() {
    return useMock;
  },

  // --- AUTH SERVICES ---
  async login(email: string, password: string): Promise<{ user: User; token: string }> {
    try {
      const data = await safeFetch<{ access_token: string; token_type: string }>('/auth/login', {
        method: 'POST',
        body: JSON.stringify({ email, password })
      });
      localStorage.setItem(STORAGE_KEYS.TOKEN, data.access_token);
      const user = await safeFetch<User>('/auth/me');
      localStorage.setItem(STORAGE_KEYS.CURRENT_USER, JSON.stringify(user));
      return { user, token: data.access_token };
    } catch (e) {
      // Mock Fallback
      if (useMock) {
        const users = JSON.parse(localStorage.getItem(STORAGE_KEYS.USERS) || '[]');
        const user = users.find((u: any) => u.email === email);
        if (user) {
          localStorage.setItem(STORAGE_KEYS.TOKEN, 'mock-jwt-token');
          localStorage.setItem(STORAGE_KEYS.CURRENT_USER, JSON.stringify(user));
          return { user, token: 'mock-jwt-token' };
        }
        // If demo user log in with correct credentials
        if (email === 'demo@example.com') {
          const defaultUser = JSON.parse(localStorage.getItem(STORAGE_KEYS.CURRENT_USER) || '{}');
          localStorage.setItem(STORAGE_KEYS.TOKEN, 'mock-jwt-token');
          return { user: defaultUser, token: 'mock-jwt-token' };
        }
        throw new Error('Invalid email or password (Local DB)');
      }
      throw e;
    }
  },

  async register(email: string, full_name: string, password: string, daily_calorie_target: number = 2000): Promise<User> {
    try {
      return await safeFetch<User>('/auth/register', {
        method: 'POST',
        body: JSON.stringify({ email, full_name, password, daily_calorie_target })
      });
    } catch (e) {
      if (useMock) {
        const users = JSON.parse(localStorage.getItem(STORAGE_KEYS.USERS) || '[]');
        if (users.some((u: any) => u.email === email)) {
          throw new Error('User already exists (Local DB)');
        }
        const newUser: User = {
          id: `usr-${Math.random().toString(36).substring(2, 11)}`,
          email,
          full_name,
          daily_calorie_target,
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString()
        };
        users.push(newUser);
        localStorage.setItem(STORAGE_KEYS.USERS, JSON.stringify(users));
        return newUser;
      }
      throw e;
    }
  },

  async getCurrentUser(): Promise<User | null> {
    try {
      const user = await safeFetch<User>('/auth/me');
      localStorage.setItem(STORAGE_KEYS.CURRENT_USER, JSON.stringify(user));
      return user;
    } catch {
      if (useMock) {
        const stored = localStorage.getItem(STORAGE_KEYS.CURRENT_USER);
        return stored ? JSON.parse(stored) : null;
      }
      return null;
    }
  },

  async updateProfile(userUpdate: Partial<User> & { password?: string }): Promise<User> {
    try {
      const data = await safeFetch<User>('/auth/me', {
        method: 'PUT',
        body: JSON.stringify(userUpdate)
      });
      localStorage.setItem(STORAGE_KEYS.CURRENT_USER, JSON.stringify(data));
      return data;
    } catch (e) {
      if (useMock) {
        const currentUser = JSON.parse(localStorage.getItem(STORAGE_KEYS.CURRENT_USER) || '{}');
        const updated = {
          ...currentUser,
          ...userUpdate,
          updated_at: new Date().toISOString()
        };
        // Remove password from local storage representation
        delete updated.password;
        
        // Update user database list
        const users = JSON.parse(localStorage.getItem(STORAGE_KEYS.USERS) || '[]');
        const idx = users.findIndex((u: any) => u.id === currentUser.id);
        if (idx !== -1) {
          users[idx] = { ...users[idx], ...updated };
          localStorage.setItem(STORAGE_KEYS.USERS, JSON.stringify(users));
        }

        localStorage.setItem(STORAGE_KEYS.CURRENT_USER, JSON.stringify(updated));
        
        // Mimic network latency
        await new Promise(resolve => setTimeout(resolve, 500));
        return updated;
      }
      throw e;
    }
  },

  logout() {
    localStorage.removeItem(STORAGE_KEYS.TOKEN);
    localStorage.removeItem(STORAGE_KEYS.CURRENT_USER);
  },

  // --- NUTRITION SERVICES ---
  async analyze(text: string, log_date?: string): Promise<AnalyzeResponse> {
    try {
      const data = await safeFetch<AnalyzeResponse>('/nutrition/analyze', {
        method: 'POST',
        body: JSON.stringify({ text, log_date })
      });
      return {
        ...data,
        food_items: decodeFoodItems(data.food_items, text)
      };
    } catch (e) {
      if (useMock) {
        const cleanedText = text.toLowerCase();
        const parsedItems: FoodItem[] = [];
        
        // Sort keywords by length descending (like the backend) to prevent overlapping matches
        const sortedKeywords = Object.keys(MOCK_FOOD_DATABASE).sort((a, b) => b.length - a.length);
        let tempText = cleanedText;

        for (const keyword of sortedKeywords) {
          const foodDef = MOCK_FOOD_DATABASE[keyword];
          const regex = new RegExp(`\\b${keyword}s?\\b`);
          const match = regex.exec(tempText);
          
          if (match) {
            // Check context for numbers
            const matchIndex = match.index;
            const context = tempText.slice(Math.max(0, matchIndex - 12), matchIndex);
            
            let scale = 1;
            if (/two|2\s|double/.test(context)) scale = 2;
            else if (/three|3\s/.test(context)) scale = 3;
            else if (/four|4\s/.test(context)) scale = 4;
            else if (/half|0\.5/.test(context)) scale = 0.5;

            parsedItems.push({
              name: foodDef.name,
              quantity: foodDef.quantity * scale,
              unit: foodDef.unit,
              calories: Math.round(foodDef.calories * scale * 10) / 10,
              protein: Math.round(foodDef.protein * scale * 10) / 10,
              carbs: Math.round(foodDef.carbs * scale * 10) / 10,
              fat: Math.round(foodDef.fat * scale * 10) / 10,
              meal_time: detectMealTime(matchIndex, text)
            });
            
            // Mask match
            tempText = tempText.replace(regex, ' [matched] ');
          }
        }

        if (parsedItems.length === 0) {
          parsedItems.push({
            name: "Generic Meal (Unrecognized ingredients)",
            quantity: 1,
            unit: "serving",
            calories: 320,
            protein: 12,
            carbs: 45,
            fat: 10
          });
        }

        const totalCal = parsedItems.reduce((acc, item) => acc + item.calories, 0);
        const totalProt = parsedItems.reduce((acc, item) => acc + item.protein, 0);
        const totalCarb = parsedItems.reduce((acc, item) => acc + item.carbs, 0);
        const totalFat = parsedItems.reduce((acc, item) => acc + item.fat, 0);

        // Mimic network latency
        await new Promise(resolve => setTimeout(resolve, 800));

        return {
          total_calories: Math.round(totalCal * 10) / 10,
          total_protein: Math.round(totalProt * 10) / 10,
          total_carbs: Math.round(totalCarb * 10) / 10,
          total_fat: Math.round(totalFat * 10) / 10,
          food_items: decodeFoodItems(parsedItems, text)
        };
      }
      throw e;
    }
  },

  async createLog(logData: Omit<DietLog, 'id' | 'user_id' | 'created_at' | 'updated_at'>): Promise<DietLog> {
    try {
      const encodedData = {
        ...logData,
        food_items: encodeFoodItems(logData.food_items)
      };
      const data = await safeFetch<DietLog>('/nutrition/logs', {
        method: 'POST',
        body: JSON.stringify(encodedData)
      });
      return {
        ...data,
        food_items: decodeFoodItems(data.food_items, data.raw_text)
      };
    } catch (e) {
      if (useMock) {
        const logs = JSON.parse(localStorage.getItem(STORAGE_KEYS.LOGS) || '[]');
        const newLog: DietLog = {
          ...logData,
          food_items: encodeFoodItems(logData.food_items),
          id: `log-${Math.random().toString(36).substring(2, 11)}`,
          user_id: 'mock-user-id',
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString()
        };
        logs.push(newLog);
        localStorage.setItem(STORAGE_KEYS.LOGS, JSON.stringify(logs));
        return {
          ...newLog,
          food_items: decodeFoodItems(newLog.food_items, newLog.raw_text)
        };
      }
      throw e;
    }
  },

  async updateLog(id: string, logData: Omit<DietLog, 'id' | 'user_id' | 'created_at' | 'updated_at'>): Promise<DietLog> {
    try {
      const encodedData = {
        ...logData,
        food_items: encodeFoodItems(logData.food_items)
      };
      const data = await safeFetch<DietLog>(`/nutrition/logs/${id}`, {
        method: 'PUT',
        body: JSON.stringify(encodedData)
      });
      return {
        ...data,
        food_items: decodeFoodItems(data.food_items, data.raw_text)
      };
    } catch (e) {
      if (useMock) {
        const logs = JSON.parse(localStorage.getItem(STORAGE_KEYS.LOGS) || '[]');
        const idx = logs.findIndex((l: DietLog) => l.id === id);
        if (idx === -1) {
          throw new Error('Diet log not found (Local DB)');
        }
        const updatedLog: DietLog = {
          ...logs[idx],
          ...logData,
          food_items: encodeFoodItems(logData.food_items),
          updated_at: new Date().toISOString()
        };
        logs[idx] = updatedLog;
        localStorage.setItem(STORAGE_KEYS.LOGS, JSON.stringify(logs));
        return {
          ...updatedLog,
          food_items: decodeFoodItems(updatedLog.food_items, updatedLog.raw_text)
        };
      }
      throw e;
    }
  },

  async getLogs(start_date?: string, end_date?: string): Promise<DietLog[]> {
    try {
      const query = new URLSearchParams();
      if (start_date) query.append('start_date', start_date);
      if (end_date) query.append('end_date', end_date);
      const data = await safeFetch<DietLog[]>(`/nutrition/logs?${query.toString()}`);
      return data.map((log: DietLog) => ({
        ...log,
        food_items: decodeFoodItems(log.food_items, log.raw_text)
      }));
    } catch (e) {
      if (useMock) {
        let logs = JSON.parse(localStorage.getItem(STORAGE_KEYS.LOGS) || '[]');
        
        if (start_date) {
          logs = logs.filter((log: DietLog) => log.log_date >= start_date);
        }
        if (end_date) {
          logs = logs.filter((log: DietLog) => log.log_date <= end_date);
        }
        
        // Return sorted newest first and decode items
        return logs.map((log: DietLog) => ({
          ...log,
          food_items: decodeFoodItems(log.food_items, log.raw_text)
        })).sort((a: DietLog, b: DietLog) => b.log_date.localeCompare(a.log_date));
      }
      throw e;
    }
  },

  async deleteLog(id: string): Promise<void> {
    try {
      await safeFetch<void>(`/nutrition/logs/${id}`, {
        method: 'DELETE'
      });
    } catch (e) {
      if (useMock) {
        let logs = JSON.parse(localStorage.getItem(STORAGE_KEYS.LOGS) || '[]');
        logs = logs.filter((log: DietLog) => log.id !== id);
        localStorage.setItem(STORAGE_KEYS.LOGS, JSON.stringify(logs));
        return;
      }
      throw e;
    }
  },

  async getSummary(start_date?: string, end_date?: string): Promise<NutritionSummary> {
    try {
      const query = new URLSearchParams();
      if (start_date) query.append('start_date', start_date);
      if (end_date) query.append('end_date', end_date);
      return await safeFetch<NutritionSummary>(`/nutrition/summary?${query.toString()}`);
    } catch (e) {
      if (useMock) {
        const logs = JSON.parse(localStorage.getItem(STORAGE_KEYS.LOGS) || '[]');
        const user = JSON.parse(localStorage.getItem(STORAGE_KEYS.CURRENT_USER) || '{}');
        
        const today = new Date();
        const end = end_date ? new Date(end_date) : today;
        const start = start_date ? new Date(start_date) : new Date(end.getTime() - 6 * 24 * 60 * 60 * 1000);
        
        const dailyLogs: any[] = [];
        let curr = new Date(start);
        
        while (curr <= end) {
          const dateStr = curr.toISOString().split('T')[0];
          const daysLogs = logs.filter((log: DietLog) => log.log_date === dateStr);
          
          const totals = daysLogs.reduce((acc: any, log: DietLog) => ({
            calories: acc.calories + log.total_calories,
            protein: acc.protein + log.total_protein,
            carbs: acc.carbs + log.total_carbs,
            fat: acc.fat + log.total_fat,
          }), { calories: 0, protein: 0, carbs: 0, fat: 0 });

          // Round values
          totals.calories = Math.round(totals.calories * 10) / 10;
          totals.protein = Math.round(totals.protein * 10) / 10;
          totals.carbs = Math.round(totals.carbs * 10) / 10;
          totals.fat = Math.round(totals.fat * 10) / 10;

          dailyLogs.push({
            log_date: dateStr,
            totals
          });
          
          curr.setDate(curr.getDate() + 1);
        }

        const numDays = dailyLogs.length;
        const avg = dailyLogs.reduce((acc: any, day: any) => ({
          calories: acc.calories + day.totals.calories,
          protein: acc.protein + day.totals.protein,
          carbs: acc.carbs + day.totals.carbs,
          fat: acc.fat + day.totals.fat,
        }), { calories: 0, protein: 0, carbs: 0, fat: 0 });

        avg.calories = Math.round((avg.calories / numDays) * 10) / 10;
        avg.protein = Math.round((avg.protein / numDays) * 10) / 10;
        avg.carbs = Math.round((avg.carbs / numDays) * 10) / 10;
        avg.fat = Math.round((avg.fat / numDays) * 10) / 10;

        return {
          start_date: start.toISOString().split('T')[0],
          end_date: end.toISOString().split('T')[0],
          daily_logs: dailyLogs,
          average_daily_intake: avg,
          daily_calorie_target: user.daily_calorie_target || 2000
        };
      }
      throw e;
    }
  }
};

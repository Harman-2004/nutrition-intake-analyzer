from app.schemas.goals import GoalAnalysisRequest, GoalAnalysisResponse

class GoalAnalysisService:
    @staticmethod
    def analyze_goal(payload: GoalAnalysisRequest) -> GoalAnalysisResponse:
        """
        Calculates BMR, TDEE, target macros, calorie/macro gaps, and qualitative diet assessments.
        """
        # 1. BMR Calculation (Mifflin-St Jeor)
        if payload.gender == "male":
            bmr = 10.0 * payload.weight + 6.25 * payload.height - 5.0 * payload.age + 5.0
        else:
            bmr = 10.0 * payload.weight + 6.25 * payload.height - 5.0 * payload.age - 161.0

        # 2. TDEE Calculation (Activity Multipliers)
        multipliers = {
            "sedentary": 1.2,
            "light": 1.375,
            "moderate": 1.55,
            "active": 1.725,
            "very_active": 1.9
        }
        activity_multiplier = multipliers.get(payload.activity_level, 1.2)
        tdee = bmr * activity_multiplier

        # 3. Target Calories based on Goal
        # maintenance: TDEE
        # weight_loss: TDEE - 500
        # weight_gain: TDEE + 500
        # muscle_gain: TDEE + 300
        goal_offsets = {
            "maintenance": 0.0,
            "weight_loss": -500.0,
            "weight_gain": 500.0,
            "muscle_gain": 300.0
        }
        offset = goal_offsets.get(payload.goal, 0.0)
        target_calories = tdee + offset
        
        # Enforce healthy minimums (e.g. 1200 kcal for females, 1500 kcal for males)
        min_safe_calories = 1500.0 if payload.gender == "male" else 1200.0
        if target_calories < min_safe_calories:
            target_calories = min_safe_calories

        # 4. Recommended Protein (g) based on goal & bodyweight
        # weight_loss: 2.0g/kg (to preserve lean mass in deficit)
        # muscle_gain: 2.2g/kg (to build lean tissue)
        # maintenance: 1.6g/kg
        # weight_gain: 1.8g/kg
        protein_multipliers = {
            "maintenance": 1.6,
            "weight_loss": 2.0,
            "weight_gain": 1.8,
            "muscle_gain": 2.2
        }
        prot_multiplier = protein_multipliers.get(payload.goal, 1.6)
        recommended_protein = payload.weight * prot_multiplier

        # 5. Recommended Fat (g) (25% of target calories)
        # Fat has 9 kcal per gram
        recommended_fat = (target_calories * 0.25) / 9.0

        # 6. Recommended Carbs (g) (Remainder of calories)
        # Carbohydrates have 4 kcal per gram
        protein_calories = recommended_protein * 4.0
        fat_calories = recommended_fat * 9.0
        carb_calories = target_calories - protein_calories - fat_calories
        
        # Ensure carbs doesn't fall below a safe baseline (e.g. 50g)
        recommended_carbs = carb_calories / 4.0
        if recommended_carbs < 50.0:
            recommended_carbs = 50.0

        # 7. Compare actual intake vs recommended intake (actual - recommended)
        calorie_gap = payload.daily_nutrition.calories - target_calories
        protein_gap = payload.daily_nutrition.protein - recommended_protein
        carb_gap = payload.daily_nutrition.carbs - recommended_carbs
        fat_gap = payload.daily_nutrition.fat - recommended_fat

        # 8. Assessment & Recommendations Generation
        assessment_parts = []
        recommendations = []

        # Calorie check
        if calorie_gap < -150:
            assessment_parts.append(f"Your calorie intake is in a deficit by {-calorie_gap:.0f} kcal compared to your target of {target_calories:.0f} kcal.")
            if payload.goal in ("muscle_gain", "weight_gain"):
                recommendations.append("Increase daily calorie intake by incorporating calorie-dense whole foods like nuts, avocados, seeds, and peanut butter.")
            elif payload.goal == "weight_loss":
                recommendations.append("Your calorie deficit supports weight loss, but monitor energy levels to ensure it is not too aggressive.")
        elif calorie_gap > 150:
            assessment_parts.append(f"Your calorie intake is in a surplus by {calorie_gap:.0f} kcal compared to your target of {target_calories:.0f} kcal.")
            if payload.goal == "weight_loss":
                recommendations.append("Reduce calorie intake to achieve a calorie deficit. Focus on high-volume, low-calorie foods like vegetables and lean proteins.")
            elif payload.goal == "muscle_gain":
                recommendations.append("Your surplus supports muscle building, but keep it moderate (200-300 kcal above TDEE) to minimize body fat accumulation.")
        else:
            assessment_parts.append("Your calorie intake matches your daily goal closely.")
            recommendations.append("Maintain your current calorie intake level to stay on track.")

        # Protein check
        if protein_gap < -10:
            assessment_parts.append(f"Protein intake is deficient by {-protein_gap:.1f}g.")
            recommendations.append("Boost protein intake by adding lean meats, chicken breast, fish, eggs, tofu, paneer, Greek yogurt, or whey protein to your meals.")
        elif protein_gap > 10:
            assessment_parts.append(f"Protein intake is in a surplus of {protein_gap:.1f}g.")
            recommendations.append("Your protein intake is excellent and fully supports muscle recovery and satiety.")
        else:
            assessment_parts.append("Protein intake matches your target range.")

        # Carb check
        if carb_gap < -20:
            assessment_parts.append(f"Carbohydrate intake is below recommended by {-carb_gap:.1f}g.")
            if payload.goal in ("muscle_gain", "weight_gain") or payload.activity_level in ("active", "very_active"):
                recommendations.append("Increase complex carbohydrates (oatmeal, brown rice, whole wheat chapatis, sweet potatoes) to provide energy for your workouts.")
        elif carb_gap > 20:
            assessment_parts.append(f"Carbohydrate intake is above recommended by {carb_gap:.1f}g.")
            recommendations.append("Monitor carbohydrate portions. Consider shifting some calories towards protein or healthy fats if needed.")

        # Fat check
        if fat_gap < -10:
            assessment_parts.append(f"Fat intake is below recommended by {-fat_gap:.1f}g.")
            recommendations.append("Incorporate more healthy fats like olive oil, mixed nuts, chia seeds, flaxseeds, and fatty fish.")
        elif fat_gap > 10:
            assessment_parts.append(f"Fat intake is above recommended by {fat_gap:.1f}g.")
            recommendations.append("Moderate your intake of dietary fats, especially saturated fats from fried or highly processed items.")

        assessment = " ".join(assessment_parts)

        # Fallback if no specific recommendations generated
        if not recommendations:
            recommendations.append("Your diet is well balanced. Continue tracking daily nutritional intake to stay aligned with health goals.")

        return GoalAnalysisResponse(
            bmr=round(bmr, 2),
            tdee=round(tdee, 2),
            target_calories=round(target_calories, 2),
            recommended_protein=round(recommended_protein, 2),
            recommended_carbs=round(recommended_carbs, 2),
            recommended_fat=round(recommended_fat, 2),
            protein_gap=round(protein_gap, 2),
            calorie_gap=round(calorie_gap, 2),
            carb_gap=round(carb_gap, 2),
            fat_gap=round(fat_gap, 2),
            assessment=assessment,
            recommendations=recommendations
        )

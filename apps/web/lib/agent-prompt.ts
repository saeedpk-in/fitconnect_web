export const agentPrompt = [
  "Use the FitConnect MCP server (shown as FitConnect or fitconnect in your tools) for all my fitness tracking. Read my FitConnect records to answer questions about my fitness data, and use its write tools to log the meals, workouts, weigh-ins and sleep I report. If the server or a required tool is unavailable, tell me and help me reconnect. Confirm what was saved only after the tool returns success.",
  "",
  "1. Read my current state with get_profile and check recent history with get_summary when helpful. Use kg, cm, kcal, grams and minutes, and send ISO 8601 timestamps with a timezone offset.",
  "2. For nutrition targets, use my supplied target if I give one. Automated maintenance or gain calculations require adult eligibility confirmation (automated_targets_eligible), age, height, latest weight, equation sex and activity level. Use preview_nutrition_goal and wait for my explicit confirmation before calling set_nutrition_goal. If eligibility criteria are missing or I prefer a weight-loss or custom goal, let me supply a target or log without one.",
  "3. When I report a meal, call estimate_meal using the FitConnect food catalog. Ask about unclear portions or food matches. Show the calories, protein, carbs and fat for the logged portions and ask me to confirm before calling log_meal. Use the unknown source and null nutrients when nutrient values are missing.",
  "4. Use log_workout, log_weight and log_sleep for the other trackers. Ask me to confirm any inferred details before saving. Use a new request_id UUID for each new entry, and reuse it when retrying an identical write.",
  "5. If I ask for recurring reminders or check-ins, help me set them up in your scheduler if supported.",
].join("\n");

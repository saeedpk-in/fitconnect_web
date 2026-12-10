CREATE OR REPLACE FUNCTION public.set_updated_at()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = ''
AS $$
BEGIN
  NEW.updated_at := now();
  RETURN NEW;
END;
$$;

REVOKE ALL ON FUNCTION public.set_updated_at() FROM PUBLIC, anon, authenticated;

-- 1. profiles
CREATE TABLE IF NOT EXISTS public.profiles (
  user_id uuid PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  timezone text NOT NULL DEFAULT 'Etc/UTC',
  height_cm numeric(5,1) CHECK (height_cm IS NULL OR (height_cm > 0 AND height_cm <= 300)),
  age_years smallint CHECK (age_years IS NULL OR (age_years >= 1 AND age_years <= 130)),
  equation_sex text CHECK (equation_sex IS NULL OR equation_sex IN ('female', 'male')),
  activity_level text CHECK (activity_level IS NULL OR activity_level IN ('sedentary', 'light', 'moderate', 'very_active')),
  automated_targets_eligible boolean NOT NULL DEFAULT false,
  updated_at timestamptz NOT NULL DEFAULT now()
);

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_trigger WHERE tgname = 'profiles_set_updated_at') THEN
    CREATE TRIGGER profiles_set_updated_at
      BEFORE UPDATE ON public.profiles
      FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();
  END IF;
END $$;

-- 2. nutrition_goals
CREATE TABLE IF NOT EXISTS public.nutrition_goals (
  user_id uuid PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  goal text NOT NULL CHECK (goal IN ('maintain', 'gain', 'lose')),
  maintenance_kcal integer CHECK (maintenance_kcal IS NULL OR maintenance_kcal > 0),
  daily_target_kcal integer CHECK (daily_target_kcal IS NULL OR daily_target_kcal >= 1200),
  protein_g numeric(7,1) CHECK (protein_g IS NULL OR protein_g >= 0),
  carbs_g numeric(7,1) CHECK (carbs_g IS NULL OR carbs_g >= 0),
  fat_g numeric(7,1) CHECK (fat_g IS NULL OR fat_g >= 0),
  target_source text CHECK (target_source IS NULL OR target_source IN ('user_provided', 'estimated')),
  method_version text,
  updated_at timestamptz NOT NULL DEFAULT now()
);

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_trigger WHERE tgname = 'nutrition_goals_set_updated_at') THEN
    CREATE TRIGGER nutrition_goals_set_updated_at
      BEFORE UPDATE ON public.nutrition_goals
      FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();
  END IF;
END $$;

-- 3. food_catalog
CREATE TABLE IF NOT EXISTS public.food_catalog (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  food_name text NOT NULL,
  aliases text[] NOT NULL DEFAULT '{}',
  serving_label text NOT NULL,
  serving_g numeric(8,2) NOT NULL CHECK (serving_g > 0),
  kcal_per_100g numeric(8,2) NOT NULL CHECK (kcal_per_100g >= 0),
  protein_g_per_100g numeric(8,2) NOT NULL CHECK (protein_g_per_100g >= 0),
  carbs_g_per_100g numeric(8,2) NOT NULL CHECK (carbs_g_per_100g >= 0),
  fat_g_per_100g numeric(8,2) NOT NULL CHECK (fat_g_per_100g >= 0),
  source_ref text NOT NULL,
  version text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE UNIQUE INDEX IF NOT EXISTS food_catalog_name_version_uidx
  ON public.food_catalog (lower(food_name), version);
CREATE INDEX IF NOT EXISTS food_catalog_aliases_gin_idx
  ON public.food_catalog USING gin (aliases);

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_trigger WHERE tgname = 'food_catalog_set_updated_at') THEN
    CREATE TRIGGER food_catalog_set_updated_at
      BEFORE UPDATE ON public.food_catalog
      FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();
  END IF;
END $$;

-- 4. meal_logs
CREATE TABLE IF NOT EXISTS public.meal_logs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  request_id uuid NOT NULL,
  request_hash text NOT NULL,
  logged_at timestamptz NOT NULL,
  meal_slot text NOT NULL CHECK (meal_slot IN ('breakfast', 'lunch', 'dinner', 'snack', 'other')),
  created_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT meal_logs_user_request_unique UNIQUE (user_id, request_id)
);

CREATE INDEX IF NOT EXISTS meal_logs_user_logged_at_idx
  ON public.meal_logs (user_id, logged_at DESC);

-- 5. meal_items
CREATE TABLE IF NOT EXISTS public.meal_items (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  meal_id uuid NOT NULL REFERENCES public.meal_logs(id) ON DELETE CASCADE,
  line_no smallint NOT NULL CHECK (line_no > 0),
  food_name text NOT NULL CHECK (char_length(trim(food_name)) > 0),
  portion_description text NOT NULL,
  quantity_g numeric(8,2) CHECK (quantity_g IS NULL OR quantity_g > 0),
  energy_kcal numeric(8,2) CHECK (energy_kcal IS NULL OR energy_kcal >= 0),
  protein_g numeric(8,2) CHECK (protein_g IS NULL OR protein_g >= 0),
  carbs_g numeric(8,2) CHECK (carbs_g IS NULL OR carbs_g >= 0),
  fat_g numeric(8,2) CHECK (fat_g IS NULL OR fat_g >= 0),
  source text NOT NULL CHECK (source IN ('food_catalog', 'package_label', 'agent_estimate', 'manual', 'unknown')),
  source_ref text,
  assumptions text,
  CONSTRAINT meal_items_meal_line_unique UNIQUE (meal_id, line_no),
  CONSTRAINT meal_items_unknown_null_nutrients CHECK (
    source <> 'unknown'
    OR (energy_kcal IS NULL AND protein_g IS NULL AND carbs_g IS NULL AND fat_g IS NULL)
  )
);

CREATE INDEX IF NOT EXISTS meal_items_meal_id_idx
  ON public.meal_items (meal_id);

-- 6. workout_logs
CREATE TABLE IF NOT EXISTS public.workout_logs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  request_id uuid NOT NULL,
  request_hash text NOT NULL,
  logged_at timestamptz NOT NULL,
  title text NOT NULL CHECK (char_length(trim(title)) > 0),
  duration_min integer NOT NULL CHECK (duration_min > 0),
  exercises jsonb NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(exercises) = 'array'),
  created_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT workout_logs_user_request_unique UNIQUE (user_id, request_id)
);

CREATE INDEX IF NOT EXISTS workout_logs_user_logged_at_idx
  ON public.workout_logs (user_id, logged_at DESC);

-- 7. weight_logs
CREATE TABLE IF NOT EXISTS public.weight_logs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  request_id uuid NOT NULL,
  request_hash text NOT NULL,
  logged_at timestamptz NOT NULL,
  weight_kg numeric(6,2) NOT NULL CHECK (weight_kg > 0),
  created_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT weight_logs_user_request_unique UNIQUE (user_id, request_id)
);

CREATE INDEX IF NOT EXISTS weight_logs_user_logged_at_idx
  ON public.weight_logs (user_id, logged_at DESC);

-- 8. sleep_logs
CREATE TABLE IF NOT EXISTS public.sleep_logs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  request_id uuid NOT NULL,
  request_hash text NOT NULL,
  started_at timestamptz NOT NULL,
  ended_at timestamptz NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT sleep_logs_ended_after_started CHECK (ended_at > started_at),
  CONSTRAINT sleep_logs_user_request_unique UNIQUE (user_id, request_id)
);

CREATE INDEX IF NOT EXISTS sleep_logs_user_ended_at_idx
  ON public.sleep_logs (user_id, ended_at DESC);

-- Enable RLS
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.nutrition_goals ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.food_catalog ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.meal_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.meal_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.workout_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.weight_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.sleep_logs ENABLE ROW LEVEL SECURITY;

-- Restrict table grants
REVOKE ALL ON TABLE
  public.profiles,
  public.nutrition_goals,
  public.food_catalog,
  public.meal_logs,
  public.meal_items,
  public.workout_logs,
  public.weight_logs,
  public.sleep_logs
FROM PUBLIC, anon, authenticated;

GRANT SELECT ON TABLE public.food_catalog TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE
  public.profiles,
  public.nutrition_goals,
  public.meal_logs,
  public.meal_items,
  public.workout_logs,
  public.weight_logs,
  public.sleep_logs
TO authenticated;

-- RLS policies
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_policies WHERE schemaname = 'public' AND tablename = 'profiles' AND policyname = 'profiles_owner_select') THEN
    CREATE POLICY profiles_owner_select ON public.profiles FOR SELECT TO authenticated USING ((SELECT auth.uid()) = user_id);
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_policies WHERE schemaname = 'public' AND tablename = 'profiles' AND policyname = 'profiles_owner_insert') THEN
    CREATE POLICY profiles_owner_insert ON public.profiles FOR INSERT TO authenticated WITH CHECK ((SELECT auth.uid()) = user_id);
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_policies WHERE schemaname = 'public' AND tablename = 'profiles' AND policyname = 'profiles_owner_update') THEN
    CREATE POLICY profiles_owner_update ON public.profiles FOR UPDATE TO authenticated USING ((SELECT auth.uid()) = user_id) WITH CHECK ((SELECT auth.uid()) = user_id);
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_policies WHERE schemaname = 'public' AND tablename = 'nutrition_goals' AND policyname = 'nutrition_goals_owner_all') THEN
    CREATE POLICY nutrition_goals_owner_all ON public.nutrition_goals FOR ALL TO authenticated USING ((SELECT auth.uid()) = user_id) WITH CHECK ((SELECT auth.uid()) = user_id);
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_policies WHERE schemaname = 'public' AND tablename = 'food_catalog' AND policyname = 'food_catalog_auth_read') THEN
    CREATE POLICY food_catalog_auth_read ON public.food_catalog FOR SELECT TO authenticated USING (true);
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_policies WHERE schemaname = 'public' AND tablename = 'meal_logs' AND policyname = 'meal_logs_owner_all') THEN
    CREATE POLICY meal_logs_owner_all ON public.meal_logs FOR ALL TO authenticated USING ((SELECT auth.uid()) = user_id) WITH CHECK ((SELECT auth.uid()) = user_id);
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_policies WHERE schemaname = 'public' AND tablename = 'meal_items' AND policyname = 'meal_items_parent_owner_all') THEN
    CREATE POLICY meal_items_parent_owner_all ON public.meal_items
      FOR ALL TO authenticated
      USING (EXISTS (SELECT 1 FROM public.meal_logs ml WHERE ml.id = meal_id AND ml.user_id = (SELECT auth.uid())))
      WITH CHECK (EXISTS (SELECT 1 FROM public.meal_logs ml WHERE ml.id = meal_id AND ml.user_id = (SELECT auth.uid())));
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_policies WHERE schemaname = 'public' AND tablename = 'workout_logs' AND policyname = 'workout_logs_owner_all') THEN
    CREATE POLICY workout_logs_owner_all ON public.workout_logs FOR ALL TO authenticated USING ((SELECT auth.uid()) = user_id) WITH CHECK ((SELECT auth.uid()) = user_id);
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_policies WHERE schemaname = 'public' AND tablename = 'weight_logs' AND policyname = 'weight_logs_owner_all') THEN
    CREATE POLICY weight_logs_owner_all ON public.weight_logs FOR ALL TO authenticated USING ((SELECT auth.uid()) = user_id) WITH CHECK ((SELECT auth.uid()) = user_id);
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_policies WHERE schemaname = 'public' AND tablename = 'sleep_logs' AND policyname = 'sleep_logs_owner_all') THEN
    CREATE POLICY sleep_logs_owner_all ON public.sleep_logs FOR ALL TO authenticated USING ((SELECT auth.uid()) = user_id) WITH CHECK ((SELECT auth.uid()) = user_id);
  END IF;
END $$;

-- Auth user profile bootstrap
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
BEGIN
  INSERT INTO public.profiles (user_id)
  VALUES (NEW.id)
  ON CONFLICT (user_id) DO NOTHING;
  RETURN NEW;
END;
$$;

REVOKE ALL ON FUNCTION public.handle_new_user() FROM PUBLIC, anon, authenticated;

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_trigger WHERE tgname = 'on_auth_user_created') THEN
    CREATE TRIGGER on_auth_user_created
      AFTER INSERT ON auth.users
      FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();
  END IF;
END $$;

-- Authenticated compound meal write RPC
CREATE OR REPLACE FUNCTION public.log_meal_with_items(
  p_request_id uuid,
  p_request_hash text,
  p_logged_at timestamptz,
  p_meal_slot text,
  p_items jsonb
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $$
DECLARE
  v_user_id uuid := (SELECT auth.uid());
  v_meal_id uuid;
  v_logged_at timestamptz := COALESCE(p_logged_at, now());
  v_existing public.meal_logs%ROWTYPE;
  v_duplicate boolean := false;
  v_item jsonb;
  v_line_no smallint := 0;
  v_items_out jsonb;
BEGIN
  IF v_user_id IS NULL THEN
    RAISE EXCEPTION 'Authentication required' USING ERRCODE = '42501';
  END IF;

  IF p_items IS NULL OR jsonb_typeof(p_items) <> 'array' OR jsonb_array_length(p_items) < 1 OR jsonb_array_length(p_items) > 20 THEN
    RAISE EXCEPTION 'Meal must contain 1 to 20 items' USING ERRCODE = '22023';
  END IF;

  INSERT INTO public.meal_logs (user_id, request_id, request_hash, logged_at, meal_slot)
  VALUES (v_user_id, p_request_id, p_request_hash, v_logged_at, p_meal_slot)
  ON CONFLICT (user_id, request_id) DO NOTHING
  RETURNING id, logged_at INTO v_meal_id, v_logged_at;

  IF v_meal_id IS NULL THEN
    SELECT * INTO v_existing
    FROM public.meal_logs
    WHERE user_id = v_user_id AND request_id = p_request_id;

    IF v_existing.request_hash <> p_request_hash THEN
      RAISE EXCEPTION 'CONFLICT: request_id already used with a different payload' USING ERRCODE = '23505';
    END IF;

    v_meal_id := v_existing.id;
    v_logged_at := v_existing.logged_at;
    v_duplicate := true;
  ELSE
    FOR v_item IN SELECT value FROM jsonb_array_elements(p_items)
    LOOP
      v_line_no := v_line_no + 1;
      INSERT INTO public.meal_items (
        meal_id,
        line_no,
        food_name,
        portion_description,
        quantity_g,
        energy_kcal,
        protein_g,
        carbs_g,
        fat_g,
        source,
        source_ref,
        assumptions
      )
      VALUES (
        v_meal_id,
        v_line_no,
        v_item->>'food_name',
        COALESCE(v_item->>'portion_description', ''),
        (v_item->>'quantity_g')::numeric,
        (v_item->>'energy_kcal')::numeric,
        (v_item->>'protein_g')::numeric,
        (v_item->>'carbs_g')::numeric,
        (v_item->>'fat_g')::numeric,
        v_item->>'source',
        v_item->>'source_ref',
        v_item->>'assumptions'
      );
    END LOOP;
  END IF;

  SELECT COALESCE(
    jsonb_agg(
      jsonb_build_object(
        'id', mi.id,
        'line_no', mi.line_no,
        'food_name', mi.food_name,
        'portion_description', mi.portion_description,
        'quantity_g', mi.quantity_g,
        'energy_kcal', mi.energy_kcal,
        'protein_g', mi.protein_g,
        'carbs_g', mi.carbs_g,
        'fat_g', mi.fat_g,
        'source', mi.source,
        'source_ref', mi.source_ref,
        'assumptions', mi.assumptions
      )
      ORDER BY mi.line_no
    ),
    '[]'::jsonb
  )
  INTO v_items_out
  FROM public.meal_items mi
  WHERE mi.meal_id = v_meal_id;

  RETURN jsonb_build_object(
    'id', v_meal_id,
    'kind', 'meal',
    'event_at', v_logged_at,
    'duplicate', v_duplicate,
    'items', v_items_out
  );
END;
$$;

REVOKE ALL ON FUNCTION public.log_meal_with_items(uuid, text, timestamptz, text, jsonb) FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION public.log_meal_with_items(uuid, text, timestamptz, text, jsonb) TO authenticated;

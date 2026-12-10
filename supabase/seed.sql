-- Public food catalog fixture from the FitConnect development project.
INSERT INTO public.food_catalog (
  food_name, aliases, serving_label, serving_g, kcal_per_100g,
  protein_g_per_100g, carbs_g_per_100g, fat_g_per_100g, source_ref, version
)
VALUES
  ('Banana', ARRAY['bananas', 'ripe banana']::text[], '1 medium banana', 118.00, 89.00, 1.10, 22.80, 0.30, 'USDA FDC #173944', '2026-12-v1'),
  ('Boiled Egg', ARRAY['boiled eggs', 'hard boiled egg', 'egg']::text[], '1 large boiled egg', 50.00, 155.00, 12.60, 1.10, 10.60, 'USDA FDC #173424', '2026-12-v1'),
  ('Brown Rice (Cooked)', ARRAY['brown rice', 'cooked brown rice', 'rice']::text[], '1 cup cooked', 195.00, 112.00, 2.60, 23.50, 0.90, 'USDA FDC #169704', '2026-12-v1'),
  ('Chapati', ARRAY['roti', 'whole wheat roti', 'phulka']::text[], '1 chapati', 35.00, 297.00, 9.60, 55.80, 3.70, 'IFCT-2017 / NIN reference dish', '2026-12-v1'),
  ('Dal Tadka', ARRAY['yellow dal', 'dal', 'toor dal']::text[], '1 bowl (180 g)', 180.00, 104.00, 5.20, 13.80, 3.10, 'IFCT-2017 / NIN reference dish', '2026-12-v1'),
  ('Grilled Chicken Breast', ARRAY['chicken breast', 'grilled chicken']::text[], '100 g portion', 100.00, 165.00, 31.00, 0.00, 3.60, 'USDA FDC #171477', '2026-12-v1'),
  ('Idli', ARRAY['idlis', 'steamed idli', 'rice idli']::text[], '1 idli', 40.00, 146.00, 4.90, 30.20, 0.40, 'IFCT-2017 / NIN reference dish', '2026-12-v1'),
  ('Masala Dosa', ARRAY['masala dosas', 'dosa']::text[], '1 masala dosa', 180.00, 168.00, 3.90, 27.60, 4.60, 'IFCT-2017 / NIN reference dish', '2026-12-v1'),
  ('Oatmeal (Cooked)', ARRAY['oatmeal', 'oats', 'porridge', 'cooked oats']::text[], '1 bowl (240 g)', 240.00, 71.00, 2.50, 12.00, 1.50, 'USDA FDC #173905', '2026-12-v1'),
  ('Paneer Bhurji', ARRAY['paneer', 'scrambled paneer']::text[], '1 bowl (150 g)', 150.00, 218.00, 12.40, 5.20, 16.50, 'IFCT-2017 / NIN reference dish', '2026-12-v1'),
  ('Sambar', ARRAY['sambhar', 'vegetable sambar', 'lentil sambar']::text[], '1 bowl (200 g)', 200.00, 55.00, 2.30, 8.20, 1.40, 'IFCT-2017 / NIN reference dish', '2026-12-v1'),
  ('Steamed White Rice', ARRAY['white rice', 'cooked white rice', 'rice']::text[], '1 cup cooked', 158.00, 130.00, 2.70, 28.20, 0.30, 'USDA FDC #168878', '2026-12-v1'),
  ('Whole Wheat Toast', ARRAY['whole wheat bread', 'toast', 'brown bread']::text[], '1 slice', 32.00, 247.00, 12.30, 41.30, 3.40, 'USDA FDC #172688', '2026-12-v1')
ON CONFLICT (lower(food_name), version) DO NOTHING;

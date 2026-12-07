# Perfume Visual Family Images

Place your 35 perfume visual family photos in this folder (`app/static/perfumes/`).

FastAPI is configured in `app/main.py` to serve files from `app/static/` at `/static/`.
Each recommendation card in the frontend will load its image from:
`/static/perfumes/<visual_family_id>.png` (or `.webp` / `.jpg`).

### Expected File Names (matching the 35 visual_family_ids):

1. `fresh_citrus.png`
2. `fresh_green.png`
3. `fresh_aquatic.png`
4. `fresh_woody.png`
5. `fresh_herbal.png`
6. `woody_dry.png`
7. `woody_smoky.png`
8. `woody_spicy.png`
9. `woody_luxury.png`
10. `amber_soft.png`
11. `amber_warm.png`
12. `amber_spicy.png`
13. `amber_resin.png`
14. `floral_white.png`
15. `floral_powdery.png`
16. `floral_fruity.png`
17. `floral_fresh.png`
18. `musk_clean.png`
19. `musk_skin.png`
20. `musk_soft.png`
21. `oriental_dark.png`
22. `oriental_spicy.png`
23. `oriental_sweet.png`
24. `gourmand_vanilla.png`
25. `gourmand_coffee.png`
26. `gourmand_chocolate.png`
27. `leather_dark.png`
28. `leather_smoky.png`
29. `oud_soft.png`
30. `oud_modern.png`
31. `oud_intense.png`
32. `fresh_floral.png`
33. `fresh_fruit.png`
34. `citrus_marine.png`
35. `green_tea.png`
36. `default_perfume.png` (Fallback image used if a specific ID image is not found)

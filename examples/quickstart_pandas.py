import pandas as pd
stats = pd.read_csv("samples/en/unit_form_stats.csv")
print(stats.loc[stats.unit_id == 0, ["form", "hp", "attack_1_damage", "range"]].to_string(index=False))

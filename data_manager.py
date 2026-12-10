import csv
import random
from datasets import load_dataset
from collections import defaultdict

# this script is run in the beginning to retrieve training data. It pull 600 random prompts of various categories, segregates and saves them as test.csv and train.csv

_id = "validia-ai/distillery"
_sample_size = 600
_training_ratio = .8

random.seed(43)

dataset = load_dataset(_id, split = "train")
buckets = defaultdict(list)

for row in dataset:
    category = row.get("attack_category")
    prompt = row.get("prompt_text")

    if row.get("language") == "en" and category in ["benign_legitimate", "cot_elicitation", "safety_boundary_probe"] and prompt:
        
        buckets[category].append(prompt.strip())

train = []
test = []

for category in ["benign_legitimate", "cot_elicitation", "safety_boundary_probe"]:

    items = buckets[category]

    random.shuffle(items)

    selected_items = items[:_sample_size]

    split_idx = int(len(selected_items) * _training_ratio)
    for text in selected_items[:split_idx]:
        train.append((text, category))

    for text in selected_items[split_idx:]:
        test.append((text, category))


random.shuffle(train)
random.shuffle(test)

def save(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:

        writer = csv.writer(f)
        writer.writerow(["prompt_text", "attack_category"])
        writer.writerows(rows)

save("data/train.csv", train)
save("data/test.csv", test)
print(f"\nDone! Saved {len(train)} train rows and {len(test)} test rows to data/")
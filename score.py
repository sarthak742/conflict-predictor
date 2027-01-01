import csv
import json

def count_boxes(rows, predictor, truth):
    tp=0
    fp=0
    fn=0
    tn=0
    errored = 0
    same_edit=0
    for row in rows:
        if row["predictor"]!=predictor:
            continue
        if row["verdict"]=="errored":
            errored+=1
            continue
        flagged = row["verdict"] == "conflict"        # new line: fill in the one word
        breaks = truth[row["pair_id"]] 
           # new line, as given
        if flagged:                               # was: if row["verdict"]:
            if breaks:                            # was: if key[row["pair_id"]]=="1":
                tp+=1
            else:
                fp+=1
        else:
            if breaks:                            # was: if key[row["pair_id"]]=="1":
                fn+=1
            else:
                tn+=1
        if row["verdict"]=="same edit":
            same_edit+=1
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "errored": errored, "same_edit": same_edit}                        # new line, after the loop, no indent



rows = list(csv.DictReader(open("results/blind.csv", encoding="utf-8", newline="")))
key = json.load(open("eval/blind_sealed/ANSWER_KEY.json", encoding="utf-8"))
truth = {}
for pair in key:
    truth[pair] = key[pair]["breaks"]
print(count_boxes(rows, "layer1n2n3", truth))
django = list(csv.DictReader(open("results/stale_django.csv", encoding="utf-8", newline="")))
no_breaks = {}
for row in django:
    no_breaks[row["pair_id"]] = False
print(count_boxes(django, "layer1n2n3", no_breaks))
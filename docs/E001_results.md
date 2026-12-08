# E001 - Structured multiclass LightGBM

## Validation
Train: B01-B04 (15679 products)
Validation: B05 (4321 products)
Cold-start products: 1020

## Results
Official category-prior baseline: 0.0222
Documented structured reference: 0.2840
E001 objective: 0.2834

Adjusted stratified NDCG: 0.3551
Adjusted cold-start NDCG: 0.4349
Combined ranking component: 0.3710
Decision score: 0.1518

Average decision loss: 1.2733
Official business floor loss: 1.3953
Relative reduction against floor: 8.74%

Prediction coverage: 100%
Format validation: PASS
Runtime: 3.98 seconds
CPU threads: 1

## Limitations
Single validation batch.
Probabilities not calibrated.
No attribute text learning.
No adaptive evidence fusion.
Python 3.9.6 compatibility pending.
Determinism and memory tests pending.
No superiority over the structured reference established.

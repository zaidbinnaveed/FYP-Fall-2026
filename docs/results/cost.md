# Cost

| Model | Family | Learnt parameters | GFLOPs / patch | CPU latency ms (unit) | Training time (s) |
| --- | --- | ---: | ---: | --- | ---: |
| ResNet50 | CNN | 23510081 | 8.17 | 77.03 (224 px patch) | 1435.1 |
| EfficientNet-B0 | CNN | 4008829 | 0.77 | 32.09 (224 px patch) | 1474.1 |
| DenseNet121 | CNN | 6954881 | 5.67 | 85.98 (224 px patch) | 1921.9 |
| ViT-B/16 | ViT | 85799425 | 35.13 | 217.11 (224 px patch) | 3597.9 |
| Logistic regression (tabular) | Tabular | 68 | n/a | 2.43 (feature row) | 2.2 |
| Random forest (tabular) | Tabular | 70490 | n/a | 128.90 (feature row) | 147.7 |
| Gradient boosting (tabular) | Tabular | 12724 | n/a | 11.45 (feature row) | 665.6 |

Tabular parameters = coefficients (logistic regression) or tree nodes (forests, boosting); image models = network weights. GFLOPs do not apply to the tabular models.

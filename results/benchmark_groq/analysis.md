# Results analysis

Source: `results/benchmark_groq` · 14 successful runs · 14 modules · 1 configurations

## Summary per configuration

Means over modules (each module first averaged over its repetitions).

| Configuration | Modules | Mutation score | Initial score | Line cov. | Branch cov. | Tests | Cost (USD) |
|---|---|---|---|---|---|---|---|
| gpt-oss-120b, TestForge | 14 | 85.4% ± 15.9% | 71.7% ± 21.8% | 92.1% ± 13.2% | 87.6% ± 15.7% | 58.71 | 0.00 |

**Feedback effect, gpt-oss-120b, TestForge:** mean gain +13.7 points over 14 modules (Wilcoxon p = 0.0156, A12 = 0.70).

## Per-module mutation score (final, with initial in brackets)

| Module | gpt-oss-120b, TestForge |
|---|---|
| base58 | 98% (98%) |
| baseconv | 90% (70%) |
| filesize | 98% (33%) |
| formatutils | 64% (42%) |
| humps | 91% (91%) |
| inflection | 66% (66%) |
| isoweek | 97% (83%) |
| mathutils | 74% (41%) |
| ordered_set | 77% (77%) |
| roman | 100% (86%) |
| stringcase | 100% (100%) |
| timeparse | 87% (87%) |
| titlecase | 53% (53%) |
| toposort | 100% (76%) |

## Figures

![mutation_by_config.png](figures/mutation_by_config.png)
![refinement_curve.png](figures/refinement_curve.png)
![feedback_gain_groq_full.png](figures/feedback_gain_groq_full.png)

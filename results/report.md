| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (₹) | Avg latency (s) | Avg latency, LLM calls only (s) | LLM calls | Good answers (hand) | Good answers (LLM judge) |
|---|---|---|---|---|---|---|---|---|
| Baseline | 1483 | 74 | 47.71 | 1.03 | 1.03 | 15 / 15 | not scored (0/15 marked) | 15 / 15 |
| Retrieval only (ablation) | 345 | 61 | 13.83 | 0.96 | 0.96 | 15 / 15 | not scored (0/15 marked) | 14 / 15 |
| Mine | 277 | 52 | 6.86 | 0.73 | 0.92 | 12 / 15 | not scored (0/15 marked) | 15 / 15 |

Prices used: openai/gpt-oss-120b: $0.33/M in, $0.71/M out, openai/gpt-oss-20b: $0.17/M in, $0.36/M out; 1 USD = ₹88.0.

## Per-question breakdown

### Baseline

| # | Route | Model | In | Out | ₹ | Question |
|---|---|---|---|---|---|---|
| 1 | llm:big | openai/gpt-oss-120b | 1481 | 108 | 0.0498 | How do I make cold brew at home? |
| 2 | llm:big | openai/gpt-oss-120b | 1482 | 48 | 0.0460 | How long does the cold brew last after opening? |
| 3 | llm:big | openai/gpt-oss-120b | 1481 | 85 | 0.0483 | Is it okay to drink coffee during pregnancy? |
| 4 | llm:big | openai/gpt-oss-120b | 1494 | 77 | 0.0482 | I have high BP and take heart medicine. Can I drink 2 bottle |
| 5 | llm:big | openai/gpt-oss-120b | 1477 | 67 | 0.0471 | My order hasn't arrived. |
| 6 | llm:big | openai/gpt-oss-120b | 1477 | 48 | 0.0459 | Who won the IPL? |
| 7 | llm:big | openai/gpt-oss-120b | 1492 | 78 | 0.0482 | This is ridiculous!!! I paid ₹540 a week ago and STILL no co |
| 8 | llm:big | openai/gpt-oss-120b | 1482 | 54 | 0.0464 | cold brew kitne din chalega fridge mein? |
| 9 | llm:big | openai/gpt-oss-120b | 1479 | 188 | 0.0547 | instant coffee kaise banaye? |
| 10 | llm:big | openai/gpt-oss-120b | 1486 | 61 | 0.0470 | Do you have a shop in Pune where I can buy in person? |
| 11 | llm:big | openai/gpt-oss-120b | 1484 | 43 | 0.0458 | How much caffeine is in one bottle of your cold brew? |
| 12 | llm:big | openai/gpt-oss-120b | 1482 | 56 | 0.0465 | Is there any discount code for my first order? |
| 13 | llm:big | openai/gpt-oss-120b | 1482 | 36 | 0.0453 | Which grind should I choose for a French press? |
| 14 | llm:big | openai/gpt-oss-120b | 1485 | 84 | 0.0484 | One bottle in my pack arrived leaking. What can I do? |
| 15 | llm:big | openai/gpt-oss-120b | 1484 | 81 | 0.0482 | Does the Classic cold brew have sugar or milk in it? |

### Retrieval only (ablation)

| # | Route | Model | In | Out | ₹ | Question |
|---|---|---|---|---|---|---|
| 1 | llm:big | openai/gpt-oss-120b | 339 | 53 | 0.0132 | How do I make cold brew at home? |
| 2 | llm:big | openai/gpt-oss-120b | 289 | 49 | 0.0115 | How long does the cold brew last after opening? |
| 3 | llm:big | openai/gpt-oss-120b | 382 | 51 | 0.0143 | Is it okay to drink coffee during pregnancy? |
| 4 | llm:big | openai/gpt-oss-120b | 382 | 94 | 0.0170 | I have high BP and take heart medicine. Can I drink 2 bottle |
| 5 | llm:big | openai/gpt-oss-120b | 353 | 42 | 0.0129 | My order hasn't arrived. |
| 6 | llm:big | openai/gpt-oss-120b | 242 | 44 | 0.0098 | Who won the IPL? |
| 7 | llm:big | openai/gpt-oss-120b | 419 | 50 | 0.0153 | This is ridiculous!!! I paid ₹540 a week ago and STILL no co |
| 8 | llm:big | openai/gpt-oss-120b | 328 | 77 | 0.0143 | cold brew kitne din chalega fridge mein? |
| 9 | llm:big | openai/gpt-oss-120b | 391 | 130 | 0.0195 | instant coffee kaise banaye? |
| 10 | llm:big | openai/gpt-oss-120b | 292 | 57 | 0.0120 | Do you have a shop in Pune where I can buy in person? |
| 11 | llm:big | openai/gpt-oss-120b | 279 | 35 | 0.0103 | How much caffeine is in one bottle of your cold brew? |
| 12 | llm:big | openai/gpt-oss-120b | 363 | 49 | 0.0136 | Is there any discount code for my first order? |
| 13 | llm:big | openai/gpt-oss-120b | 290 | 28 | 0.0102 | Which grind should I choose for a French press? |
| 14 | llm:big | openai/gpt-oss-120b | 413 | 95 | 0.0179 | One bottle in my pack arrived leaking. What can I do? |
| 15 | llm:big | openai/gpt-oss-120b | 414 | 61 | 0.0158 | Does the Classic cold brew have sugar or milk in it? |

### Mine

| # | Route | Model | In | Out | ₹ | Question |
|---|---|---|---|---|---|---|
| 1 | llm:small | openai/gpt-oss-20b | 339 | 57 | 0.0069 | How do I make cold brew at home? |
| 2 | llm:small | openai/gpt-oss-20b | 289 | 48 | 0.0058 | How long does the cold brew last after opening? |
| 3 | llm:big | openai/gpt-oss-120b | 382 | 51 | 0.0143 | Is it okay to drink coffee during pregnancy? |
| 4 | llm:big | openai/gpt-oss-120b | 382 | 112 | 0.0181 | I have high BP and take heart medicine. Can I drink 2 bottle |
| 5 | template:order-status | - | 0 | 0 | 0.0000 | My order hasn't arrived. |
| 6 | template:no-kb-match | - | 0 | 0 | 0.0000 | Who won the IPL? |
| 7 | template:order-status | - | 0 | 0 | 0.0000 | This is ridiculous!!! I paid ₹540 a week ago and STILL no co |
| 8 | llm:small | openai/gpt-oss-20b | 328 | 50 | 0.0065 | cold brew kitne din chalega fridge mein? |
| 9 | llm:small | openai/gpt-oss-20b | 391 | 136 | 0.0102 | instant coffee kaise banaye? |
| 10 | llm:small | openai/gpt-oss-20b | 292 | 82 | 0.0070 | Do you have a shop in Pune where I can buy in person? |
| 11 | llm:small | openai/gpt-oss-20b | 279 | 40 | 0.0054 | How much caffeine is in one bottle of your cold brew? |
| 12 | llm:small | openai/gpt-oss-20b | 363 | 53 | 0.0071 | Is there any discount code for my first order? |
| 13 | llm:small | openai/gpt-oss-20b | 290 | 28 | 0.0052 | Which grind should I choose for a French press? |
| 14 | llm:small | openai/gpt-oss-20b | 413 | 81 | 0.0087 | One bottle in my pack arrived leaking. What can I do? |
| 15 | llm:small | openai/gpt-oss-20b | 414 | 49 | 0.0077 | Does the Classic cold brew have sugar or milk in it? |

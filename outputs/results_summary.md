# Results summary
_This file is written automatically from the numbers of the latest run. Check the tables before quoting anything._

## Key findings (read the detail below before using them)

- **Gap 1, all products:** lowest average RMSSE came from TSB in the main test and TSB in the earlier test.
- **Gap 1, by class:** a winner is called firm only if it stays the same in both test periods, by average and by median, and with all eligible products. Firm: none. Not firm: Smooth, Erratic, Intermittent, Lumpy.
- **Gap 2:** the most accurate method (RMSSE) also needed the least stock in 3 of 16 cases. The median extra stock from choosing by accuracy was 6.6%. After resampling products, the extra stock stayed above zero across the whole 95% range in only 2 of 16 cases, so most single-case differences are uncertain.
- **Gap 3:** subtracting returns changed stock needed by a median of -0.2% (range -11.2% to +7.3%); capping large orders changed stock needed by a median of -4.2% (range -46.9% to +9.5%). The best method (RMSSE) differed between cleaning versions in 5 of 8 class-and-period cases.
- **Gap 4:** average distance between achieved and target service, in percentage points (smaller is better): main test: normal 2.6, empirical 4.3; earlier test: normal 3.2, empirical 2.7. This does not allow for differences in stock held.
- **Gap 5:** the validation winner was also the test winner in 2 of 8 class-and-period cases. Where it was not, its RMSSE was at most 2.9% above the test winner.

## Data and cleaning
Rows in the Excel file: 1,067,371. Sales rows after cleaning: 1,003,214. Trading weeks: 103.

| step | rows_removed | rows_left | reason |
|---|---|---|---|
| 1. Remove days repeated in both sheets | 22523 | 1044848 | Same transactions appear in both sheets |
| 2. Remove non-product codes | 5992 | 1038856 | Postage, manual lines, discounts, fees, vouchers, test codes |
| 3. Remove exact duplicate rows | 11800 | 1027056 | All eight columns identical (assumed double entry) |
| 4. Remove rows with price <= 0 | 5928 | 1021128 | Stock adjustments and free lines, not customer demand |
| 5. Remove other invalid rows | 0 | 1021128 | Non-cancellation with negative quantity, or positive cancellation |
| 6. Set cancellation rows aside (used only in the 'net' version) | 17914 | 1003214 | Kept separately for the returns-netted version |

| measure | count |
|---|---|
| rows after removing overlap | 1044848 |
| missing customer ID | 235287 |
| missing description | 4275 |
| cancellation rows (invoice starts with C) | 19165 |
| rows with quantity <= 0 | 22557 |
| rows with price <= 0 | 6029 |
| exact duplicate rows | 11812 |

## Test design
| test_window | training | validation | test |
|---|---|---|---|
| Main test (pre-Christmas) | 2009-11-30 to week of 2011-06-13 (79 weeks) | weeks of 2011-06-20 to 2011-09-05 | weeks of 2011-09-12 to 2011-11-28 |
| Earlier test (non-holiday) | 2009-11-30 to week of 2010-12-20 (55 weeks) | weeks of 2011-01-03 to 2011-03-21 | weeks of 2011-03-28 to 2011-06-13 |

## Products by demand class
| test_window | class | eligible_products | sampled_products |
|---|---|---|---|
| Main test (pre-Christmas) | Smooth | 104 | 50 |
| Main test (pre-Christmas) | Erratic | 956 | 50 |
| Main test (pre-Christmas) | Intermittent | 259 | 50 |
| Main test (pre-Christmas) | Lumpy | 1464 | 50 |
| Earlier test (non-holiday) | Smooth | 135 | 50 |
| Earlier test (non-holiday) | Erratic | 921 | 50 |
| Earlier test (non-holiday) | Intermittent | 321 | 50 |
| Earlier test (non-holiday) | Lumpy | 1535 | 50 |

## Gap 1: which method suits which demand class?
'Clearly better than' counts the other methods (out of 6) that the best RMSSE method beats in a Wilcoxon signed-rank test with Holm correction at 5%. The zero forecast is not counted.

### Main test (pre-Christmas)
| class | best RMSSE | RMSSE | clearly better than | best MASE | MASE | best MAE | zero MASE | zero RMSSE | best median RMSSE | best median MASE |
|---|---|---|---|---|---|---|---|---|---|---|
| Smooth | TSB | 0.989 | 3 of 6 | TSB | 0.929 | TSB | 1.797 | 1.655 | Random forest | Moving average |
| Erratic | TSB | 0.598 | 5 of 6 | TSB | 0.722 | TSB | 1.042 | 0.824 | SBA | SBA |
| Intermittent | SES | 1.839 | 2 of 6 | TSB | 2.699 | Moving average | 2.392 | 1.928 | TSB | TSB |
| Lumpy | Naive | 0.621 | 0 of 6 | Naive | 0.946 | Naive | 1.173 | 0.719 | Naive | Naive |
| All products | TSB | 1.020 | 6 of 6 | TSB | 1.365 | TSB | 1.601 | 1.281 | TSB | TSB |

**Warning check:** the always-zero forecast has a LOWER MASE than every real method for: Intermittent. MASE alone is therefore misleading there; use RMSSE, bias and the stock results too.

**Caution:** the winner by average RMSSE differs from the winner by median RMSSE for: Smooth, Erratic, Intermittent. In these groups a few products drive the average.

All metrics (bias above 0 means forecasting too high):

| class | method | MAE | RMSE | MASE | RMSSE | median_MASE | median_RMSSE | bias | scaled_bias |
|---|---|---|---|---|---|---|---|---|---|
| Smooth | Zero | 184.890 | 216.893 | 1.797 | 1.655 | 1.676 | 1.575 | -184.890 | -1.797 |
| Smooth | Naive | 116.640 | 153.222 | 1.209 | 1.262 | 1.086 | 1.016 | -0.650 | -0.020 |
| Smooth | Moving average | 88.779 | 118.464 | 0.977 | 1.019 | 0.867 | 0.814 | -13.888 | -0.168 |
| Smooth | SES | 87.462 | 117.702 | 0.949 | 1.000 | 0.901 | 0.839 | -16.130 | -0.191 |
| Smooth | Croston | 88.292 | 118.217 | 0.971 | 1.013 | 0.917 | 0.845 | -15.589 | -0.180 |
| Smooth | SBA | 87.365 | 119.003 | 0.962 | 1.017 | 0.891 | 0.875 | -24.054 | -0.261 |
| Smooth | TSB | 86.632 | 117.242 | 0.929 | 0.989 | 0.883 | 0.805 | -16.236 | -0.190 |
| Smooth | Random forest | 93.378 | 119.938 | 0.995 | 0.996 | 0.867 | 0.787 | 7.403 | 0.060 |
| Erratic | Zero | 48.292 | 65.050 | 1.042 | 0.824 | 0.829 | 0.694 | -48.292 | -1.042 |
| Erratic | Naive | 40.697 | 60.173 | 0.885 | 0.746 | 0.658 | 0.643 | 0.203 | -0.015 |
| Erratic | Moving average | 37.063 | 50.740 | 0.775 | 0.639 | 0.642 | 0.500 | -3.656 | -0.219 |
| Erratic | SES | 34.037 | 47.322 | 0.724 | 0.600 | 0.581 | 0.488 | -4.031 | -0.170 |
| Erratic | Croston | 34.508 | 47.753 | 0.739 | 0.609 | 0.580 | 0.483 | -3.582 | -0.156 |
| Erratic | SBA | 33.959 | 47.623 | 0.731 | 0.609 | 0.556 | 0.475 | -5.818 | -0.200 |
| Erratic | TSB | 33.864 | 47.138 | 0.722 | 0.598 | 0.582 | 0.493 | -3.995 | -0.163 |
| Erratic | Random forest | 34.915 | 46.891 | 0.778 | 0.605 | 0.660 | 0.552 | 4.183 | 0.086 |
| Intermittent | Zero | 5.158 | 6.850 | 2.392 | 1.928 | 0.758 | 0.908 | -5.158 | -2.392 |
| Intermittent | Naive | 4.077 | 5.605 | 3.623 | 2.369 | 1.202 | 1.076 | 0.170 | -0.109 |
| Intermittent | Moving average | 3.181 | 4.529 | 2.812 | 1.841 | 1.111 | 0.769 | -0.327 | -1.330 |
| Intermittent | SES | 3.236 | 4.582 | 2.833 | 1.839 | 1.209 | 0.772 | -0.226 | -1.301 |
| Intermittent | Croston | 3.439 | 4.779 | 2.836 | 1.895 | 1.183 | 0.771 | -0.185 | -1.479 |
| Intermittent | SBA | 3.417 | 4.733 | 2.812 | 1.893 | 1.139 | 0.768 | -0.434 | -1.525 |
| Intermittent | TSB | 3.296 | 4.654 | 2.699 | 1.855 | 1.084 | 0.761 | -0.478 | -1.593 |
| Intermittent | Random forest | 3.595 | 4.899 | 3.562 | 1.920 | 1.764 | 0.840 | 0.598 | -0.108 |
| Lumpy | Zero | 10.498 | 15.032 | 1.173 | 0.719 | 0.254 | 0.168 | -10.498 | -1.173 |
| Lumpy | Naive | 7.140 | 11.312 | 0.946 | 0.621 | 0.298 | 0.179 | -0.293 | -0.067 |
| Lumpy | Moving average | 11.186 | 14.978 | 1.219 | 0.691 | 0.422 | 0.247 | -4.104 | -0.565 |
| Lumpy | SES | 10.711 | 14.335 | 1.201 | 0.674 | 0.410 | 0.234 | -3.883 | -0.507 |
| Lumpy | Croston | 13.842 | 17.421 | 1.472 | 0.777 | 0.862 | 0.350 | -0.585 | -0.217 |
| Lumpy | SBA | 10.818 | 14.153 | 1.213 | 0.680 | 0.625 | 0.316 | -0.426 | -0.194 |
| Lumpy | TSB | 9.462 | 13.099 | 1.109 | 0.639 | 0.477 | 0.230 | -4.102 | -0.479 |
| Lumpy | Random forest | 9.614 | 12.735 | 1.160 | 0.629 | 0.472 | 0.226 | -2.271 | -0.234 |
| All products | Zero | 62.210 | 75.956 | 1.601 | 1.281 | 0.902 | 0.901 | -62.210 | -1.601 |
| All products | Naive | 42.138 | 57.578 | 1.665 | 1.249 | 0.830 | 0.818 | -0.142 | -0.053 |
| All products | Moving average | 35.053 | 47.178 | 1.445 | 1.048 | 0.789 | 0.637 | -5.494 | -0.570 |
| All products | SES | 33.861 | 45.985 | 1.427 | 1.028 | 0.758 | 0.627 | -6.067 | -0.542 |
| All products | Croston | 35.020 | 47.042 | 1.504 | 1.074 | 0.899 | 0.667 | -4.985 | -0.508 |
| All products | SBA | 33.890 | 46.378 | 1.429 | 1.050 | 0.867 | 0.644 | -7.683 | -0.545 |
| All products | TSB | 33.313 | 45.533 | 1.365 | 1.020 | 0.738 | 0.618 | -6.203 | -0.606 |
| All products | Random forest | 35.375 | 46.116 | 1.624 | 1.038 | 0.838 | 0.663 | 2.479 | -0.049 |

### Earlier test (non-holiday)
| class | best RMSSE | RMSSE | clearly better than | best MASE | MASE | best MAE | zero MASE | zero RMSSE | best median RMSSE | best median MASE |
|---|---|---|---|---|---|---|---|---|---|---|
| Smooth | TSB | 0.778 | 4 of 6 | TSB | 0.754 | SBA | 1.217 | 1.203 | TSB | TSB |
| Erratic | Moving average | 0.648 | 1 of 6 | Moving average | 0.646 | Moving average | 0.690 | 0.747 | Moving average | Moving average |
| Intermittent | TSB | 0.577 | 5 of 6 | Naive | 0.671 | TSB | 0.451 | 0.556 | TSB | Naive |
| Lumpy | TSB | 0.803 | 4 of 6 | TSB | 0.840 | Naive | 0.672 | 0.823 | Naive | Naive |
| All products | TSB | 0.704 | 6 of 6 | TSB | 0.771 | TSB | 0.757 | 0.832 | TSB | TSB |

**Warning check:** the always-zero forecast has a LOWER MASE than every real method for: Intermittent, Lumpy, All products. MASE alone is therefore misleading there; use RMSSE, bias and the stock results too.

**Caution:** the winner by average RMSSE differs from the winner by median RMSSE for: Lumpy. In these groups a few products drive the average.

All metrics (bias above 0 means forecasting too high):

| class | method | MAE | RMSE | MASE | RMSSE | median_MASE | median_RMSSE | bias | scaled_bias |
|---|---|---|---|---|---|---|---|---|---|
| Smooth | Zero | 132.242 | 164.567 | 1.217 | 1.203 | 1.142 | 0.957 | -132.242 | -1.217 |
| Smooth | Naive | 95.773 | 133.944 | 0.977 | 1.044 | 0.783 | 0.765 | 1.087 | 0.009 |
| Smooth | Moving average | 75.066 | 100.303 | 0.776 | 0.791 | 0.642 | 0.604 | 3.556 | 0.033 |
| Smooth | SES | 74.290 | 100.178 | 0.769 | 0.788 | 0.637 | 0.592 | 2.869 | 0.029 |
| Smooth | Croston | 75.650 | 101.420 | 0.830 | 0.833 | 0.667 | 0.654 | 4.459 | 0.096 |
| Smooth | SBA | 72.807 | 100.341 | 0.794 | 0.820 | 0.633 | 0.636 | -9.211 | -0.035 |
| Smooth | TSB | 72.923 | 98.799 | 0.754 | 0.778 | 0.620 | 0.591 | 3.080 | 0.030 |
| Smooth | Random forest | 79.866 | 104.512 | 0.833 | 0.824 | 0.670 | 0.604 | 20.700 | 0.204 |
| Erratic | Zero | 24.210 | 38.238 | 0.690 | 0.747 | 0.479 | 0.435 | -24.210 | -0.690 |
| Erratic | Naive | 24.348 | 38.405 | 0.775 | 0.807 | 0.520 | 0.484 | -1.962 | -0.049 |
| Erratic | Moving average | 20.220 | 31.819 | 0.646 | 0.648 | 0.503 | 0.400 | -2.836 | -0.083 |
| Erratic | SES | 23.628 | 33.740 | 0.721 | 0.678 | 0.566 | 0.443 | 4.022 | 0.090 |
| Erratic | Croston | 24.868 | 34.807 | 0.779 | 0.709 | 0.627 | 0.472 | 5.471 | 0.156 |
| Erratic | SBA | 24.438 | 34.551 | 0.767 | 0.705 | 0.610 | 0.469 | 4.729 | 0.135 |
| Erratic | TSB | 22.942 | 33.041 | 0.685 | 0.658 | 0.567 | 0.421 | 3.163 | 0.044 |
| Erratic | Random forest | 22.110 | 32.091 | 0.679 | 0.651 | 0.532 | 0.426 | 2.628 | 0.054 |
| Intermittent | Zero | 1.495 | 2.890 | 0.451 | 0.556 | 0.294 | 0.424 | -1.495 | -0.451 |
| Intermittent | Naive | 2.527 | 3.738 | 0.671 | 0.675 | 0.541 | 0.605 | 0.143 | -0.034 |
| Intermittent | Moving average | 2.222 | 2.996 | 0.877 | 0.615 | 0.693 | 0.488 | 0.100 | 0.171 |
| Intermittent | SES | 2.145 | 2.864 | 0.830 | 0.592 | 0.672 | 0.471 | 0.030 | 0.119 |
| Intermittent | Croston | 2.364 | 2.976 | 1.025 | 0.655 | 0.935 | 0.504 | 0.276 | 0.325 |
| Intermittent | SBA | 2.305 | 2.951 | 0.995 | 0.646 | 0.904 | 0.487 | 0.188 | 0.287 |
| Intermittent | TSB | 2.118 | 2.764 | 0.804 | 0.577 | 0.630 | 0.443 | 0.054 | 0.102 |
| Intermittent | Random forest | 2.509 | 3.196 | 1.020 | 0.660 | 0.932 | 0.550 | 0.593 | 0.394 |
| Lumpy | Zero | 5.778 | 12.491 | 0.672 | 0.823 | 0.057 | 0.037 | -5.778 | -0.672 |
| Lumpy | Naive | 7.098 | 13.291 | 0.961 | 0.989 | 0.105 | 0.046 | 0.258 | 0.038 |
| Lumpy | Moving average | 11.984 | 16.735 | 1.022 | 0.894 | 0.489 | 0.264 | 2.951 | -0.033 |
| Lumpy | SES | 8.053 | 12.345 | 0.873 | 0.804 | 0.174 | 0.085 | 0.292 | -0.051 |
| Lumpy | Croston | 16.521 | 20.619 | 1.328 | 0.991 | 0.792 | 0.400 | 7.968 | 0.299 |
| Lumpy | SBA | 15.940 | 20.113 | 1.291 | 0.979 | 0.765 | 0.387 | 7.281 | 0.250 |
| Lumpy | TSB | 8.079 | 12.831 | 0.840 | 0.803 | 0.196 | 0.103 | 0.026 | -0.128 |
| Lumpy | Random forest | 8.306 | 12.922 | 0.929 | 0.835 | 0.289 | 0.150 | 0.090 | -0.019 |
| All products | Zero | 40.931 | 54.546 | 0.757 | 0.832 | 0.467 | 0.519 | -40.931 | -0.757 |
| All products | Naive | 32.437 | 47.345 | 0.846 | 0.879 | 0.572 | 0.545 | -0.118 | -0.009 |
| All products | Moving average | 27.373 | 37.963 | 0.830 | 0.737 | 0.592 | 0.473 | 0.943 | 0.022 |
| All products | SES | 27.029 | 37.282 | 0.798 | 0.715 | 0.571 | 0.457 | 1.803 | 0.047 |
| All products | Croston | 29.851 | 39.955 | 0.990 | 0.797 | 0.751 | 0.500 | 4.544 | 0.219 |
| All products | SBA | 28.873 | 39.489 | 0.962 | 0.788 | 0.719 | 0.492 | 0.747 | 0.159 |
| All products | TSB | 26.516 | 36.859 | 0.771 | 0.704 | 0.564 | 0.427 | 1.581 | 0.012 |
| All products | Random forest | 28.198 | 38.180 | 0.865 | 0.742 | 0.630 | 0.483 | 6.003 | 0.158 |

## Gap 2: do accuracy and stock results agree?
Methods are compared on the stock needed to reach the same range of fill rates. 'Extra stock' is how much more stock the most accurate method needed than the best stock method.

| test_window | accuracy_measure | cases | same_winner | median_rank_correlation | median_extra_stock_pct | max_extra_stock_pct |
|---|---|---|---|---|---|---|
| Earlier test (non-holiday) | MAE | 8 | 0 | 0.125 | 10.935 | 49.677 |
| Earlier test (non-holiday) | MASE | 8 | 3 | 0.143 | 6.622 | 114.316 |
| Earlier test (non-holiday) | RMSSE | 8 | 3 | 0.518 | 2.399 | 13.747 |
| Earlier test (non-holiday) | abs_scaled_bias | 8 | 2 | -0.196 | 39.565 | 114.316 |
| Earlier test (non-holiday) | protection_RMSSE | 8 | 3 | 0.518 | 2.399 | 13.747 |
| Main test (pre-Christmas) | MAE | 8 | 0 | 0.268 | 8.718 | 106.262 |
| Main test (pre-Christmas) | MASE | 8 | 0 | 0.357 | 6.972 | 106.262 |
| Main test (pre-Christmas) | RMSSE | 8 | 0 | 0.536 | 8.587 | 106.262 |
| Main test (pre-Christmas) | abs_scaled_bias | 8 | 0 | -0.214 | 92.881 | 140.127 |
| Main test (pre-Christmas) | protection_RMSSE | 8 | 0 | 0.625 | 8.579 | 15.436 |

Details for RMSSE and MASE:

| test_window | lead_time | class | accuracy_measure | most_accurate | least_stock | same_winner | rank_correlation | extra_stock_if_chosen_by_accuracy_pct |
|---|---|---|---|---|---|---|---|---|
| Earlier test (non-holiday) | 1 | Erratic | MASE | Moving average | TSB | False | -0.14 | 11.84 |
| Earlier test (non-holiday) | 1 | Erratic | RMSSE | Moving average | TSB | False | 0.00 | 11.84 |
| Earlier test (non-holiday) | 1 | Intermittent | MASE | Naive | Croston | False | -0.50 | 66.77 |
| Earlier test (non-holiday) | 1 | Intermittent | RMSSE | TSB | Croston | False | 0.43 | 4.62 |
| Earlier test (non-holiday) | 1 | Lumpy | MASE | TSB | TSB | True | 0.64 | 0.00 |
| Earlier test (non-holiday) | 1 | Lumpy | RMSSE | TSB | TSB | True | 0.79 | 0.00 |
| Earlier test (non-holiday) | 1 | Smooth | MASE | TSB | Random forest | False | 0.43 | 1.40 |
| Earlier test (non-holiday) | 1 | Smooth | RMSSE | TSB | Random forest | False | 0.61 | 1.40 |
| Earlier test (non-holiday) | 2 | Erratic | MASE | Moving average | TSB | False | -0.21 | 13.75 |
| Earlier test (non-holiday) | 2 | Erratic | RMSSE | Moving average | TSB | False | -0.04 | 13.75 |
| Earlier test (non-holiday) | 2 | Intermittent | MASE | Naive | Croston | False | -0.50 | 114.32 |
| Earlier test (non-holiday) | 2 | Intermittent | RMSSE | TSB | Croston | False | 0.43 | 3.40 |
| Earlier test (non-holiday) | 2 | Lumpy | MASE | TSB | TSB | True | 0.64 | 0.00 |
| Earlier test (non-holiday) | 2 | Lumpy | RMSSE | TSB | TSB | True | 0.79 | 0.00 |
| Earlier test (non-holiday) | 2 | Smooth | MASE | TSB | TSB | True | 0.96 | 0.00 |
| Earlier test (non-holiday) | 2 | Smooth | RMSSE | TSB | TSB | True | 0.93 | 0.00 |
| Main test (pre-Christmas) | 1 | Erratic | MASE | TSB | Random forest | False | 0.36 | 3.38 |
| Main test (pre-Christmas) | 1 | Erratic | RMSSE | TSB | Random forest | False | 0.82 | 3.38 |
| Main test (pre-Christmas) | 1 | Intermittent | MASE | TSB | Croston | False | 0.46 | 5.45 |
| Main test (pre-Christmas) | 1 | Intermittent | RMSSE | SES | Croston | False | 0.11 | 11.49 |
| Main test (pre-Christmas) | 1 | Lumpy | MASE | Naive | Random forest | False | 0.21 | 74.98 |
| Main test (pre-Christmas) | 1 | Lumpy | RMSSE | Naive | Random forest | False | 0.25 | 74.98 |
| Main test (pre-Christmas) | 1 | Smooth | MASE | TSB | Random forest | False | 0.36 | 8.49 |
| Main test (pre-Christmas) | 1 | Smooth | RMSSE | TSB | Random forest | False | 0.93 | 8.49 |
| Main test (pre-Christmas) | 2 | Erratic | MASE | TSB | Random forest | False | 0.43 | 3.02 |
| Main test (pre-Christmas) | 2 | Erratic | RMSSE | TSB | Random forest | False | 0.89 | 3.02 |
| Main test (pre-Christmas) | 2 | Intermittent | MASE | TSB | SBA | False | 0.32 | 3.79 |
| Main test (pre-Christmas) | 2 | Intermittent | RMSSE | SES | SBA | False | 0.04 | 8.51 |
| Main test (pre-Christmas) | 2 | Lumpy | MASE | Naive | Random forest | False | 0.18 | 106.26 |
| Main test (pre-Christmas) | 2 | Lumpy | RMSSE | Naive | Random forest | False | 0.21 | 106.26 |
| Main test (pre-Christmas) | 2 | Smooth | MASE | TSB | Random forest | False | 0.36 | 8.67 |
| Main test (pre-Christmas) | 2 | Smooth | RMSSE | TSB | Random forest | False | 0.93 | 8.67 |

How much this depends on which products were sampled (500 resamples of the products, RMSSE as the accuracy measure). 'share_same_winner' is how often the most accurate method also needed least stock. A wide range for extra stock means the result is uncertain.

| test_window | lead_time | class | resamples | share_same_winner | extra_stock_pct_median | extra_stock_pct_low_2.5 | extra_stock_pct_high_97.5 |
|---|---|---|---|---|---|---|---|
| Main test (pre-Christmas) | 1 | Smooth | 500 | 0.35 | 2.83 | 0.00 | 16.88 |
| Main test (pre-Christmas) | 1 | Erratic | 500 | 0.39 | 1.22 | 0.00 | 11.21 |
| Main test (pre-Christmas) | 1 | Intermittent | 491 | 0.00 | 9.80 | 2.31 | 20.82 |
| Main test (pre-Christmas) | 1 | Lumpy | 500 | 0.27 | 30.70 | 0.00 | 137.83 |
| Main test (pre-Christmas) | 2 | Smooth | 500 | 0.31 | 3.31 | 0.00 | 20.29 |
| Main test (pre-Christmas) | 2 | Erratic | 500 | 0.40 | 0.83 | 0.00 | 12.00 |
| Main test (pre-Christmas) | 2 | Intermittent | 444 | 0.02 | 8.33 | 0.11 | 25.98 |
| Main test (pre-Christmas) | 2 | Lumpy | 453 | 0.24 | 40.35 | 0.00 | 169.91 |
| Earlier test (non-holiday) | 1 | Smooth | 500 | 0.30 | 2.07 | 0.00 | 9.41 |
| Earlier test (non-holiday) | 1 | Erratic | 500 | 0.07 | 11.12 | 0.00 | 19.81 |
| Earlier test (non-holiday) | 1 | Intermittent | 497 | 0.24 | 3.99 | 0.00 | 19.17 |
| Earlier test (non-holiday) | 1 | Lumpy | 477 | 0.43 | 4.09 | 0.00 | 79.68 |
| Earlier test (non-holiday) | 2 | Smooth | 500 | 0.80 | 0.00 | 0.00 | 3.65 |
| Earlier test (non-holiday) | 2 | Erratic | 500 | 0.05 | 12.64 | 0.00 | 24.74 |
| Earlier test (non-holiday) | 2 | Intermittent | 499 | 0.29 | 5.12 | 0.00 | 33.36 |
| Earlier test (non-holiday) | 2 | Lumpy | 422 | 0.39 | 4.56 | 0.00 | 80.44 |

## Gap 3: do cleaning choices change the results?
All three versions are scored against the same actual demand (version A).

Best method by RMSSE (value in brackets):

| test | class | A: cancellations removed | B: returns subtracted | C: large orders capped |
|---|---|---|---|---|
| Main test | Smooth | TSB (0.989) | TSB (0.989) | Random forest (0.987) |
| Main test | Erratic | TSB (0.598) | TSB (0.598) | Random forest (0.579) |
| Main test | Intermittent | SES (1.839) | SES (1.839) | SES (1.844) |
| Main test | Lumpy | Naive (0.621) | Random forest (0.615) | Naive (0.587) |
| Main test | All products | TSB (1.020) | TSB (1.020) | SES (1.019) |
| Earlier test | Smooth | TSB (0.778) | TSB (0.773) | TSB (0.770) |
| Earlier test | Erratic | Moving average (0.648) | Moving average (0.647) | SES (0.629) |
| Earlier test | Intermittent | TSB (0.577) | TSB (0.576) | TSB (0.573) |
| Earlier test | Lumpy | TSB (0.803) | TSB (0.802) | SES (0.777) |
| Earlier test | All products | TSB (0.704) | TSB (0.702) | TSB (0.691) |

Size of the change to the input data:

| test_window | version | input_units_sampled_products | change_vs_A_pct | product_weeks_changed_pct | products_with_a_cap |
|---|---|---|---|---|---|
| Main test (pre-Christmas) | A: cancellations removed | 1129515.00 | 0.00 | 0.00 | - |
| Main test (pre-Christmas) | B: returns subtracted | 1113598.00 | -1.41 | 6.41 | - |
| Main test (pre-Christmas) | C: large orders capped | 911527.00 | -19.30 | 11.72 | 153.00 |
| Earlier test (non-holiday) | A: cancellations removed | 987890.00 | 0.00 | 0.00 | - |
| Earlier test (non-holiday) | B: returns subtracted | 973127.00 | -1.49 | 5.36 | - |
| Earlier test (non-holiday) | C: large orders capped | 786620.00 | -20.37 | 9.97 | 145.00 |

Average over the seven real methods, with a second scoring definition as a sensitivity check:

| scored_against | test_window | version | RMSSE | MASE | scaled_bias |
|---|---|---|---|---|---|
| gross sales (version A, main definition) | Earlier test (non-holiday) | A: cancellations removed | 0.766 | 0.866 | 0.087 |
| gross sales (version A, main definition) | Earlier test (non-holiday) | B: returns subtracted | 0.763 | 0.857 | 0.071 |
| gross sales (version A, main definition) | Earlier test (non-holiday) | C: large orders capped | 0.723 | 0.761 | -0.096 |
| gross sales (version A, main definition) | Main test (pre-Christmas) | A: cancellations removed | 1.072 | 1.494 | -0.410 |
| gross sales (version A, main definition) | Main test (pre-Christmas) | B: returns subtracted | 1.072 | 1.492 | -0.416 |
| gross sales (version A, main definition) | Main test (pre-Christmas) | C: large orders capped | 1.055 | 1.442 | -0.586 |
| net sales (extra view) | Earlier test (non-holiday) | A: cancellations removed | 0.755 | 0.859 | 0.100 |
| net sales (extra view) | Earlier test (non-holiday) | B: returns subtracted | 0.747 | 0.851 | 0.085 |
| net sales (extra view) | Earlier test (non-holiday) | C: large orders capped | 0.706 | 0.754 | -0.082 |
| net sales (extra view) | Main test (pre-Christmas) | A: cancellations removed | 1.071 | 1.494 | -0.390 |
| net sales (extra view) | Main test (pre-Christmas) | B: returns subtracted | 1.070 | 1.491 | -0.396 |
| net sales (extra view) | Main test (pre-Christmas) | C: large orders capped | 1.051 | 1.439 | -0.566 |

Stock needed to reach the same fill rates, compared with version A (negative = less stock needed). Summarised over classes and the seven real methods:

| test_window | lead_time | version | median_change_pct | lowest_pct | highest_pct |
|---|---|---|---|---|---|
| Earlier test (non-holiday) | 1 | A: cancellations removed | 0.0 | 0.0 | 0.0 |
| Earlier test (non-holiday) | 1 | B: returns subtracted | -0.5 | -11.2 | 1.3 |
| Earlier test (non-holiday) | 1 | C: large orders capped | -4.9 | -38.3 | 7.1 |
| Earlier test (non-holiday) | 2 | A: cancellations removed | 0.0 | 0.0 | 0.0 |
| Earlier test (non-holiday) | 2 | B: returns subtracted | -0.7 | -8.1 | 1.3 |
| Earlier test (non-holiday) | 2 | C: large orders capped | -4.8 | -37.3 | 9.5 |
| Main test (pre-Christmas) | 1 | A: cancellations removed | 0.0 | 0.0 | 0.0 |
| Main test (pre-Christmas) | 1 | B: returns subtracted | -0.0 | -1.2 | 7.3 |
| Main test (pre-Christmas) | 1 | C: large orders capped | -3.3 | -44.6 | 5.4 |
| Main test (pre-Christmas) | 2 | A: cancellations removed | 0.0 | 0.0 | 0.0 |
| Main test (pre-Christmas) | 2 | B: returns subtracted | -0.1 | -1.3 | 3.0 |
| Main test (pre-Christmas) | 2 | C: large orders capped | -4.2 | -46.9 | 3.4 |

## Gap 4: normal vs empirical safety stock
Target = share of weeks with no shortage. 'Gap to target' is achieved minus target, in percentage points, averaged over classes and the seven real methods.

| test_window | lead_time | service_target | rule | weeks_without_shortage | fill_rate | weeks_of_stock | gap_to_target_points |
|---|---|---|---|---|---|---|---|
| Earlier test (non-holiday) | 1 | 0.900 | empirical | 0.954 | 0.883 | 5.245 | 5.357 |
| Earlier test (non-holiday) | 1 | 0.900 | normal | 0.964 | 0.915 | 6.092 | 6.429 |
| Earlier test (non-holiday) | 1 | 0.950 | empirical | 0.968 | 0.928 | 7.789 | 1.827 |
| Earlier test (non-holiday) | 1 | 0.950 | normal | 0.972 | 0.934 | 7.115 | 2.250 |
| Earlier test (non-holiday) | 1 | 0.990 | empirical | 0.984 | 0.961 | 10.041 | -0.607 |
| Earlier test (non-holiday) | 1 | 0.990 | normal | 0.983 | 0.956 | 9.148 | -0.655 |
| Earlier test (non-holiday) | 2 | 0.900 | empirical | 0.955 | 0.902 | 8.055 | 5.506 |
| Earlier test (non-holiday) | 2 | 0.900 | normal | 0.966 | 0.932 | 8.335 | 6.571 |
| Earlier test (non-holiday) | 2 | 0.950 | empirical | 0.971 | 0.937 | 10.362 | 2.143 |
| Earlier test (non-holiday) | 2 | 0.950 | normal | 0.976 | 0.945 | 9.724 | 2.565 |
| Earlier test (non-holiday) | 2 | 0.990 | empirical | 0.980 | 0.953 | 11.908 | -0.964 |
| Earlier test (non-holiday) | 2 | 0.990 | normal | 0.983 | 0.960 | 12.264 | -0.738 |
| Main test (pre-Christmas) | 1 | 0.900 | empirical | 0.881 | 0.805 | 5.412 | -1.935 |
| Main test (pre-Christmas) | 1 | 0.900 | normal | 0.913 | 0.855 | 6.622 | 1.321 |
| Main test (pre-Christmas) | 1 | 0.950 | empirical | 0.917 | 0.859 | 7.485 | -3.310 |
| Main test (pre-Christmas) | 1 | 0.950 | normal | 0.933 | 0.879 | 7.563 | -1.690 |
| Main test (pre-Christmas) | 1 | 0.990 | empirical | 0.941 | 0.900 | 11.595 | -4.857 |
| Main test (pre-Christmas) | 1 | 0.990 | normal | 0.953 | 0.910 | 9.565 | -3.690 |
| Main test (pre-Christmas) | 2 | 0.900 | empirical | 0.886 | 0.818 | 7.501 | -1.369 |
| Main test (pre-Christmas) | 2 | 0.900 | normal | 0.919 | 0.864 | 8.370 | 1.857 |
| Main test (pre-Christmas) | 2 | 0.950 | empirical | 0.917 | 0.862 | 10.519 | -3.333 |
| Main test (pre-Christmas) | 2 | 0.950 | normal | 0.935 | 0.887 | 9.640 | -1.512 |
| Main test (pre-Christmas) | 2 | 0.990 | empirical | 0.936 | 0.891 | 12.512 | -5.446 |
| Main test (pre-Christmas) | 2 | 0.990 | normal | 0.956 | 0.917 | 12.083 | -3.399 |

A rule that holds more stock will usually also reach more service, so read the stock column together with the service columns.

Weeks with no demand count as weeks without shortage, which lifts this measure for slow products. See safety_stock_rules.csv for each class.

## Gap 5: does the method chosen on validation stay best?
| test_window | metric | class | best_on_validation | best_on_test | test_rank_of_validation_choice | extra_error_vs_test_best_pct | rank_correlation_validation_test |
|---|---|---|---|---|---|---|---|
| Main test (pre-Christmas) | RMSSE | Smooth | TSB | TSB | 1 | 0.00 | 0.75 |
| Main test (pre-Christmas) | RMSSE | Erratic | SES | TSB | 2 | 0.29 | 0.71 |
| Main test (pre-Christmas) | RMSSE | Intermittent | Moving average | SES | 2 | 0.13 | 0.89 |
| Main test (pre-Christmas) | RMSSE | Lumpy | TSB | Naive | 3 | 2.87 | 0.32 |
| Main test (pre-Christmas) | RMSSE | All products | TSB | TSB | 1 | 0.00 | 0.82 |
| Main test (pre-Christmas) | MASE | Smooth | Moving average | TSB | 5 | 5.10 | 0.64 |
| Main test (pre-Christmas) | MASE | Erratic | SES | TSB | 2 | 0.29 | 0.86 |
| Main test (pre-Christmas) | MASE | Intermittent | Moving average | TSB | 2 | 4.16 | 0.89 |
| Main test (pre-Christmas) | MASE | Lumpy | Naive | Naive | 1 | 0.00 | 0.61 |
| Main test (pre-Christmas) | MASE | All products | Moving average | TSB | 4 | 5.88 | 0.75 |
| Earlier test (non-holiday) | RMSSE | Smooth | SES | TSB | 2 | 1.28 | 0.89 |
| Earlier test (non-holiday) | RMSSE | Erratic | TSB | Moving average | 3 | 1.46 | 0.86 |
| Earlier test (non-holiday) | RMSSE | Intermittent | TSB | TSB | 1 | 0.00 | 0.96 |
| Earlier test (non-holiday) | RMSSE | Lumpy | SES | TSB | 2 | 0.13 | 0.75 |
| Earlier test (non-holiday) | RMSSE | All products | TSB | TSB | 1 | 0.00 | 0.96 |
| Earlier test (non-holiday) | MASE | Smooth | SES | TSB | 2 | 1.89 | 0.93 |
| Earlier test (non-holiday) | MASE | Erratic | TSB | Moving average | 3 | 5.97 | 0.79 |
| Earlier test (non-holiday) | MASE | Intermittent | Naive | Naive | 1 | 0.00 | 0.93 |
| Earlier test (non-holiday) | MASE | Lumpy | Naive | TSB | 4 | 14.36 | 0.71 |
| Earlier test (non-holiday) | MASE | All products | Naive | TSB | 4 | 9.76 | 0.75 |

## Check on all eligible products (simple methods only)
Shows whether the random sample tells the same story.

| test | class | best simple method, sample | best simple method, all eligible |
|---|---|---|---|
| Main test | Smooth | TSB | TSB |
| Main test | Erratic | TSB | SES |
| Main test | Intermittent | SES | TSB |
| Main test | Lumpy | Naive | TSB |
| Main test | All products | TSB | TSB |
| Earlier test | Smooth | TSB | TSB |
| Earlier test | Erratic | Moving average | SES |
| Earlier test | Intermittent | TSB | TSB |
| Earlier test | Lumpy | TSB | TSB |
| Earlier test | All products | TSB | TSB |

**Caution:** in 4 of 10 rows the sample and the full set of eligible products name a different winner (Main test, Erratic; Main test, Intermittent; Main test, Lumpy; Earlier test, Erratic). Do not present those class winners as firm results.

## Limitations to state in the report
- Recorded sales are not true demand. The data has no stock-outs, so lost demand cannot be seen.
- No stock levels, lead times or costs are in the data. Lead times and lost unmet demand are assumptions, and the stock results are a simulation, not company savings.
- Each test is 12 weeks long. Results per class rest on at most 50 products and can change with another period or sample.
- The main test covers the run-up to Christmas. About two years of data cannot teach yearly seasonality well.
- Products that were new, or had no sales in the last 26 training weeks, are not covered.
- No promotions, competitor prices or holidays (other than weeks to Christmas) are modelled.
- Under the main definition, a large order that was entered by mistake and cancelled later still counts as a sale (see large_reversed_orders.csv).
- Safety stock estimates use a short error history, so the 95% and especially 99% results are unstable.
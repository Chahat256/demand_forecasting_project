"""All project settings. The code runs as it is; nothing here has to be changed.
If you do change a value, say so in your methodology chapter."""

DATA_FILE = "online_retail_II.xlsx"
SEED = 42

# ---- Cleaning ----------------------------------------------------------------
PRODUCT_CODE_PATTERN = r"^\d{5}[A-Z]{0,2}$"   # real products: 5 digits + up to 2 letters
DROP_EXACT_DUPLICATES = True                  # identical repeated rows
LARGE_ORDER_QUANTILE = 0.95                   # Gap 3: cap order lines above this level
MIN_ORDERS_FOR_CAP = 20                       # no cap for products with fewer training orders

# ---- Test design (Gap 5) -----------------------------------------------------
TEST_WEEKS = 12
VALIDATION_WEEKS = 12

# ---- Which products enter the study (decided from training weeks only) --------
MIN_HISTORY_WEEKS = 40        # weeks between first sale and end of training
MIN_NONZERO_WEEKS = 4         # needed to calculate CV squared
ACTIVE_WITHIN_WEEKS = 26      # at least one sale in the last 26 training weeks
SAMPLE_PER_CLASS = 50         # random sample; takes all if a class has fewer

# ---- Demand classes (Gap 1) --------------------------------------------------
ADI_CUTOFF = 1.32
CV2_CUTOFF = 0.49
CLASSES = ["Smooth", "Erratic", "Intermittent", "Lumpy"]

# ---- Forecasting -------------------------------------------------------------
INIT_WEEKS = 13               # first weeks of each product used to start the smoothing methods
SMOOTHING_GRID = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30]
MOVING_AVERAGE_WINDOWS = [4, 8, 13, 26]
RF_TREES = 200
RF_GRID = [{"min_samples_leaf": leaf, "max_features": feat}
           for leaf in (5, 20, 50) for feat in (0.33, "sqrt")]
RF_REFIT_EVERY = 4            # weeks between random forest re-training
ERROR_HISTORY_WEEKS = 26      # forecast errors collected before validation (for safety stock)

# ---- Stock simulation (Gaps 2 and 4) -----------------------------------------
LEAD_TIMES = [1, 2]
REPORT_TARGETS = [0.90, 0.95, 0.99]
CURVE_TARGETS = [0.50, 0.60, 0.70, 0.80, 0.85, 0.90, 0.95, 0.975, 0.99]

# Demand Forecasting Project

A Python project for demand forecasting and inventory analysis.

## Overview

This project cleans retail sales data, runs demand forecasting models, and
produces tables, figures, and a summary report in the `outputs/` folder.

## Getting Started

### Requirements

See `requirements.txt` for the full list of dependencies.

### Installation

```bash
pip install -r requirements.txt
```

### Usage

Run the full pipeline with a single command:

```bash
python3 run_all.py
```

All results (tables, figures, and reports) are written to the `outputs/` folder.

## Project Structure

```
.
├── run_all.py          # Entry point — runs the whole pipeline
├── config.py           # Configuration
├── requirements.txt    # Python dependencies
├── src/                # Source modules
└── outputs/            # Generated tables, figures, and reports
```

## License

This project is provided as-is for educational and research purposes.

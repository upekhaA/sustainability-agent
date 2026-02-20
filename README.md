# 🌍 Sustainability Invoice Agent

An AI-powered tool that extracts consumption data from utility invoices (electricity, water, gas, fuel, waste), calculates GHG emissions, and generates **IFRS S2 compliant** climate disclosure reports.

## What It Does

```
Invoice (PDF/Image) → Text Extraction → AI Classification → Emission Calculation → IFRS S2 Report
```

1. **Invoice Parsing** — Extracts text from PDFs (native or scanned via OCR)
2. **AI Data Extraction** — Claude classifies invoice type and extracts structured consumption data
3. **Emission Calculation** — Applies Australian NGA 2024 emission factors, classifies by Scope 1/2/3
4. **IFRS S2 Reporting** — Generates a professional HTML report aligned with ISSB climate disclosure standards

## Quick Start

### Prerequisites

- Python 3.10+
- [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) (for scanned invoices)
- An [Anthropic API key](https://console.anthropic.com/)

### Setup

```bash
# Clone the repo
git clone https://github.com/YOUR_USERNAME/sustainability-agent.git
cd sustainability-agent

# Install dependencies
pip install -r requirements.txt

# Install Tesseract OCR
brew install tesseract        # macOS
# sudo apt install tesseract-ocr  # Ubuntu/Debian

# Configure environment
cp .env.example .env
# Edit .env with your Anthropic API key (and optionally email credentials)
```

### Usage

#### Process a local invoice
```bash
python3 pipeline.py path/to/invoice.pdf
```

This will:
- Extract text from the invoice
- Classify and extract consumption data
- Calculate emissions (defaults to South Australia grid factors)
- Generate an IFRS S2 report in `reports/`

#### Process invoices from email
```bash
# Configure EMAIL_* variables in .env first
python3 pipeline.py
```

#### Run individual components
```bash
# Just extract text from an invoice
python3 invoice_parser.py invoice.pdf

# Test AI extraction with sample data
python3 data_extractor.py

# Run emission calculator demo
python3 emission_calculator.py

# Generate a sample IFRS S2 report
python3 report_generator.py
```

## Supported Invoice Types

| Type | Unit | Scope | Examples |
|------|------|-------|----------|
| Electricity | kWh | Scope 2 | AGL, Origin, SA Power Networks |
| Water | kL | Scope 3 | SA Water, Sydney Water |
| Gas | GJ / m³ | Scope 1 | AGL, Origin |
| Fuel | L | Scope 1 | BP, Shell (diesel, petrol, LPG) |
| Waste | tonnes | Scope 3 | Cleanaway, Veolia |

## Emission Factors

Uses **Australian National Greenhouse Accounts (NGA) Factors 2024** published by DCCEEW.

Electricity factors vary by state:

| State | Factor (kg CO₂-e/kWh) |
|-------|----------------------|
| SA | 0.41 |
| TAS | 0.13 |
| VIC | 0.79 |
| NSW | 0.68 |
| QLD | 0.73 |
| WA | 0.54 |

Default: South Australia. Change via the `state` parameter.

## IFRS S2 Report

The generated HTML report covers:

- **¶29(a)** — Absolute gross GHG emissions by Scope 1, 2, 3
- **¶29(a)(ii)** — Measurement approach (location-based for Scope 2)
- **¶29(a)(iv)** — Scope 3 categories included
- **¶29(a)(vi)** — Measurement inputs, assumptions, and estimation techniques
- Emission factor reference table
- Limitations and assurance disclosure

Open the HTML file in a browser and print to PDF for a clean report.

## Project Structure

```
sustainability-agent/
├── pipeline.py            # Orchestrates the full flow
├── email_monitor.py       # Fetches invoices from email (IMAP)
├── invoice_parser.py      # PDF/image text extraction (pdfplumber + Tesseract)
├── data_extractor.py      # AI classification & structured data extraction
├── emission_calculator.py # GHG emission calculations
├── emission_factors.py    # Australian NGA 2024 emission factor database
├── report_generator.py    # IFRS S2 compliant HTML report generator
├── test_sample.py         # Sample tests
├── requirements.txt
├── .env.example
└── README.md
```

## License

MIT

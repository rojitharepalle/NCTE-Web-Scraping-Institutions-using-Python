# NCTE Institution Scraper

Scrapes institution data from the NCTE (National Council for Teacher Education) website for Andhra Pradesh and filters institutions with **Withdrawal** or **Restoration/Continuation** order types.

> This data was collected for further research in **Markets and Commons** — specifically to understand regulatory patterns in teacher education institutions.

## Source URL

https://web.ncte.gov.in/page-regional-committee-institution-lists/2/andhra-pradesh?EdProgID=4&page=1

## Project Structure

```
ncte_scraper_project/
├── ncte_scraper.py                  # Main scraper script
├── ncte_filtered_institutions.csv   # Output: filtered results
├── requirements.txt                 # Python dependencies
└── README.md                        # This file
```

## Setup

```bash
pip install -r requirements.txt
```

## Usage

```bash
python3 ncte_scraper.py
```

The script will scrape all pages and save results to `ncte_filtered_institutions.csv`.

## Output Columns

| Column        | Description                          |
|---------------|--------------------------------------|
| Institution   | Institution name and NCTE ID         |
| File No       | NCTE file reference number           |
| Course Name   | Degree (e.g., B.Ed)                  |
| Intake        | Student intake capacity              |
| Order Date    | Date of the order                    |
| Session       | Academic session year                |
| Order Type    | Withdrawal / Restoration/Continuation|

## Results (last run)

- **Restoration/Continuation**: 301 rows  
- **Withdrawal**: 94 rows  
- **Total**: 395 rows across 497 institutions (34 pages)

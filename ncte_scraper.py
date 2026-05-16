import requests
from bs4 import BeautifulSoup
import csv
import json
import time

BASE_URL = "https://web.ncte.gov.in/page-regional-committee-institution-lists/2/andhra-pradesh"
PARAMS = {"EdProgID": 4}
TARGET_ORDER_TYPES = {"withdrawal", "restoration/continuation"}

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}


def get_total_pages(soup):
    # Page numbers live in the nav element between the two pagination bars
    nav = soup.find("nav", class_=lambda c: c and "justify-items-center" in c)
    if not nav:
        nav = soup.find("nav")
    if not nav:
        return 1
    page_nums = []
    for link in nav.find_all("a"):
        try:
            page_nums.append(int(link.get_text(strip=True)))
        except ValueError:
            pass
    return max(page_nums) if page_nums else 1


def parse_page(soup):
    results = []
    current_institution = "Unknown"

    for row in soup.find_all("tr"):
        cells = row.find_all("td")

        # Institution header: 5 cells, second cell has bold with name + ID
        if len(cells) == 5 and (row.find("b") or row.find("strong")):
            name_cell = cells[1].get_text(" ", strip=True)
            current_institution = name_cell
            continue

        # Order detail row: exactly 8 cells
        if len(cells) == 8:
            order_type = cells[6].get_text(strip=True)
            if order_type.lower() in TARGET_ORDER_TYPES:
                results.append({
                    "Institution": current_institution,
                    "File No": cells[1].get_text(strip=True),
                    "Course Name": cells[2].get_text(strip=True),
                    "Intake": cells[3].get_text(strip=True),
                    "Order Date": cells[4].get_text(strip=True),
                    "Session": cells[5].get_text(strip=True),
                    "Order Type": order_type,
                })

    return results


def scrape_all_pages():
    all_results = []
    session = requests.Session()
    session.headers.update(HEADERS)

    print("Fetching page 1 ...")
    resp = session.get(BASE_URL, params={**PARAMS, "page": 1}, timeout=30)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    total_pages = get_total_pages(soup)
    print(f"Total pages: {total_pages}")

    page_results = parse_page(soup)
    all_results.extend(page_results)
    print(f"  Page 1: {len(page_results)} matching rows found")

    for page in range(2, total_pages + 1):
        print(f"Fetching page {page} ...")
        try:
            resp = session.get(BASE_URL, params={**PARAMS, "page": page}, timeout=30)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")
            page_results = parse_page(soup)
            all_results.extend(page_results)
            print(f"  Page {page}: {len(page_results)} matching rows found")
        except requests.RequestException as e:
            print(f"  Page {page}: ERROR — {e}")
        time.sleep(0.5)  # polite delay between requests

    return all_results


def save_html(results, filename="ncte_table.html"):
    if not results:
        print("No results to save as HTML.")
        return

    data_json = json.dumps(results, ensure_ascii=False)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>NCTE Filtered Institutions</title>
  <style>
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: #f0f4f8; color: #1a202c; min-height: 100vh; padding: 2rem 1rem;
    }}
    .container {{ max-width: 1400px; margin: 0 auto; }}
    header {{ margin-bottom: 1.5rem; }}
    header h1 {{ font-size: 1.75rem; font-weight: 700; color: #1e3a5f; }}
    header p {{ margin-top: 0.25rem; color: #4a5568; font-size: 0.9rem; }}
    .controls {{
      display: flex; flex-wrap: wrap; gap: 0.75rem;
      align-items: center; margin-bottom: 1rem;
    }}
    .search-box {{ flex: 1; min-width: 220px; position: relative; }}
    .search-box input {{
      width: 100%; padding: 0.55rem 0.75rem 0.55rem 2.25rem;
      border: 1px solid #cbd5e0; border-radius: 8px; font-size: 0.9rem;
      background: #fff; outline: none; transition: border-color 0.15s;
    }}
    .search-box input:focus {{ border-color: #3182ce; }}
    .search-box::before {{
      content: "🔍"; position: absolute; left: 0.65rem; top: 50%;
      transform: translateY(-50%); font-size: 0.85rem; pointer-events: none;
    }}
    .filter-group {{ display: flex; gap: 0.5rem; flex-wrap: wrap; }}
    .filter-group select {{
      padding: 0.55rem 0.75rem; border: 1px solid #cbd5e0; border-radius: 8px;
      font-size: 0.875rem; background: #fff; cursor: pointer; outline: none;
    }}
    .filter-group select:focus {{ border-color: #3182ce; }}
    .stats {{ font-size: 0.85rem; color: #718096; margin-left: auto; white-space: nowrap; }}
    .table-wrapper {{
      background: #fff; border-radius: 12px;
      box-shadow: 0 2px 12px rgba(0,0,0,0.08); overflow: hidden;
    }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.875rem; }}
    thead {{
      background: #1e3a5f; color: #fff;
      position: sticky; top: 0; z-index: 10;
    }}
    thead th {{
      padding: 0.85rem 1rem; text-align: left; font-weight: 600;
      white-space: nowrap; cursor: pointer; user-select: none; letter-spacing: 0.02em;
    }}
    thead th:hover {{ background: #2a4a72; }}
    thead th .sort-icon {{ display: inline-block; margin-left: 0.35rem; opacity: 0.5; font-size: 0.75rem; }}
    thead th.sorted-asc .sort-icon::after  {{ content: "▲"; opacity: 1; }}
    thead th.sorted-desc .sort-icon::after {{ content: "▼"; opacity: 1; }}
    thead th:not(.sorted-asc):not(.sorted-desc) .sort-icon::after {{ content: "⇅"; }}
    tbody tr:nth-child(even) {{ background: #f7fafc; }}
    tbody tr:hover           {{ background: #ebf4ff; }}
    tbody td {{ padding: 0.75rem 1rem; border-bottom: 1px solid #e2e8f0; vertical-align: top; }}
    .inst-name {{ font-weight: 500; color: #2d3748; }}
    .inst-id   {{ font-size: 0.75rem; color: #718096; margin-top: 0.15rem; }}
    .badge {{
      display: inline-block; padding: 0.2rem 0.55rem; border-radius: 999px;
      font-size: 0.75rem; font-weight: 600; white-space: nowrap;
    }}
    .badge-restoration {{ background: #c6f6d5; color: #22543d; }}
    .badge-withdrawal   {{ background: #fed7d7; color: #742a2a; }}
    .no-results {{ text-align: center; padding: 3rem 1rem; color: #718096; font-size: 1rem; }}
    @media (max-width: 768px) {{
      thead {{ display: none; }}
      tbody tr {{
        display: block; border: 1px solid #e2e8f0; border-radius: 8px;
        margin-bottom: 0.75rem; padding: 0.75rem;
      }}
      tbody td {{
        display: flex; justify-content: space-between;
        border: none; padding: 0.3rem 0; gap: 0.5rem;
      }}
      tbody td::before {{ content: attr(data-label); font-weight: 600; color: #4a5568; min-width: 90px; flex-shrink: 0; }}
      .table-wrapper {{ box-shadow: none; background: transparent; overflow: visible; }}
    }}
  </style>
</head>
<body>
<div class="container">
  <header>
    <h1>NCTE Filtered Institutions</h1>
    <p>Andhra Pradesh — B.Ed institutions with restoration/continuation &amp; withdrawal orders</p>
  </header>
  <div class="controls">
    <div class="search-box">
      <input type="text" id="searchInput" placeholder="Search institutions, file numbers…" />
    </div>
    <div class="filter-group">
      <select id="orderTypeFilter">
        <option value="">All Order Types</option>
        <option value="Restoration/Continuation">Restoration / Continuation</option>
        <option value="Withdrawal">Withdrawal</option>
      </select>
      <select id="intakeFilter">
        <option value="">All Intakes</option>
        <option value="50">50</option>
        <option value="100">100</option>
        <option value="150">150</option>
      </select>
    </div>
    <span class="stats" id="stats"></span>
  </div>
  <div class="table-wrapper">
    <table id="mainTable">
      <thead>
        <tr>
          <th data-col="idx">#<span class="sort-icon"></span></th>
          <th data-col="Institution">Institution<span class="sort-icon"></span></th>
          <th data-col="File No">File No<span class="sort-icon"></span></th>
          <th data-col="Course Name">Course<span class="sort-icon"></span></th>
          <th data-col="Intake">Intake<span class="sort-icon"></span></th>
          <th data-col="Order Date">Order Date<span class="sort-icon"></span></th>
          <th data-col="Session">Session<span class="sort-icon"></span></th>
          <th data-col="Order Type">Order Type<span class="sort-icon"></span></th>
        </tr>
      </thead>
      <tbody id="tableBody"></tbody>
    </table>
    <div class="no-results" id="noResults" style="display:none;">No matching records found.</div>
  </div>
</div>
<script>
const RAW = {data_json};
const data = RAW.map((r, i) => ({{ ...r, idx: i + 1 }}));

function splitInst(raw) {{
  const m = raw.match(/^(.*?)\\s*\\(Institute ID\\s*:\\s*(NCTE\\S+)\\)$/i);
  return m ? {{ name: m[1].trim(), id: m[2] }} : {{ name: raw, id: '' }};
}}

let sortCol = null, sortDir = 1;

function render() {{
  const search = document.getElementById('searchInput').value.toLowerCase();
  const orderType = document.getElementById('orderTypeFilter').value;
  const intake = document.getElementById('intakeFilter').value;

  let filtered = data.filter(r => {{
    const text = Object.values(r).join(' ').toLowerCase();
    if (search && !text.includes(search)) return false;
    if (orderType && !r['Order Type']?.includes(orderType)) return false;
    if (intake && r['Intake'] !== intake) return false;
    return true;
  }});

  if (sortCol) {{
    filtered.sort((a, b) => {{
      const va = a[sortCol] ?? '';
      const vb = b[sortCol] ?? '';
      if (sortCol === 'Intake' || sortCol === 'idx')
        return sortDir * (Number(va) - Number(vb));
      return sortDir * String(va).localeCompare(String(vb));
    }});
  }}

  document.getElementById('stats').textContent = filtered.length + ' of ' + data.length + ' records';
  const noResults = document.getElementById('noResults');
  const tbody = document.getElementById('tableBody');

  if (!filtered.length) {{ tbody.innerHTML = ''; noResults.style.display = ''; return; }}
  noResults.style.display = 'none';

  const BLANK_SESSION = new Set(['-', '----', '---', '.', '']);

  tbody.innerHTML = filtered.map(r => {{
    const inst = splitInst(r['Institution'] || '');
    const ot = r['Order Type'] || '';
    const badgeClass = ot.toLowerCase().includes('withdrawal') ? 'badge-withdrawal' : 'badge-restoration';
    const session = r['Session'] || '';
    const cleanSession = BLANK_SESSION.has(session.trim()) ? '—' : session;
    return `<tr>
      <td data-label="#">${{r.idx}}</td>
      <td data-label="Institution">
        <div class="inst-name">${{inst.name}}</div>
        ${{inst.id ? `<div class="inst-id">${{inst.id}}</div>` : ''}}
      </td>
      <td data-label="File No">${{r['File No'] || ''}}</td>
      <td data-label="Course">${{r['Course Name'] || ''}}</td>
      <td data-label="Intake">${{r['Intake'] || ''}}</td>
      <td data-label="Order Date">${{r['Order Date'] || '—'}}</td>
      <td data-label="Session">${{cleanSession}}</td>
      <td data-label="Order Type"><span class="badge ${{badgeClass}}">${{ot}}</span></td>
    </tr>`;
  }}).join('');
}}

document.getElementById('searchInput').addEventListener('input', render);
document.getElementById('orderTypeFilter').addEventListener('change', render);
document.getElementById('intakeFilter').addEventListener('change', render);

document.querySelectorAll('thead th').forEach(th => {{
  th.addEventListener('click', () => {{
    const col = th.dataset.col;
    sortDir = (sortCol === col) ? -sortDir : 1;
    sortCol = col;
    document.querySelectorAll('thead th').forEach(t => t.classList.remove('sorted-asc', 'sorted-desc'));
    th.classList.add(sortDir === 1 ? 'sorted-asc' : 'sorted-desc');
    render();
  }});
}});

render();
</script>
</body>
</html>"""

    with open(filename, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Saved HTML table to {filename}")


def save_csv(results, filename="ncte_filtered_institutions.csv"):
    if not results:
        print("No results to save.")
        return
    fieldnames = ["Institution", "File No", "Course Name", "Intake", "Order Date", "Session", "Order Type"]
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)
    print(f"\nSaved {len(results)} rows to {filename}")


if __name__ == "__main__":
    data = scrape_all_pages()
    save_csv(data)
    save_html(data)

    print(f"\nTotal matching rows: {len(data)}")
    by_type = {}
    for row in data:
        by_type.setdefault(row["Order Type"], []).append(row)
    for ot, rows in by_type.items():
        print(f"  {ot}: {len(rows)} rows")

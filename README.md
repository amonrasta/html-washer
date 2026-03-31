# HTML Washer (lxml)

Local, fast HTML cleaning and sanitization using `lxml`. Strips scripts, styles, inline attributes, divs/spans, and images — keeping only clean semantic markup.

## Features

- Removes `<script>`, `<style>`, `<link>`, `<form>`, `<iframe>`, `<embed>` tags
- Strips all inline styles and attributes (class, id, style, etc.)
- Unwraps `<div>` and `<span>` tags (preserves content)
- Removes `<img>` and `<br>` tags
- Keeps semantic tags: `<p>`, `<h1>`–`<h6>`, `<ul>`, `<ol>`, `<li>`, `<table>`, `<tr>`, `<td>`, `<th>`, `<b>`, `<i>`, `<strong>`, `<em>`, `<a>`
- Removes empty `<p>` tags
- CSV batch processing via `HTMLWasher` class

## Requirements

- Python 3.8+
- See `requirements.txt`

## Installation

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Usage

### As a module

```python
from html_washer_lxml import lxml_wash_html, HTMLWasher

# Clean a single HTML string
raw_html = "<div style='color:red'><script>bad()</script><h1>Title</h1><p>Content</p></div>"
clean = lxml_wash_html(raw_html)
# Result: <h1>Title</h1><p>Content</p>

# Using the class
washer = HTMLWasher()
clean = washer.wash_html(raw_html)
```

### CSV batch processing (command line)

```bash
python html_washer_lxml.py input.csv output.csv --column descripcion
```

The script reads `input.csv`, cleans HTML in the specified column, and writes a new CSV with a `<column>_washed` column added.

**Arguments:**
| Argument | Description | Default |
|----------|-------------|---------|
| `input_csv` | Path to input CSV file | required |
| `output_csv` | Path to output CSV file | required |
| `--column` | Column name containing HTML | `descripcion` |

### Example

```bash
python html_washer_lxml.py products.csv products_clean.csv --column description
```

## Allowed Output Tags

`p`, `h1`, `h2`, `h3`, `h4`, `h5`, `h6`, `ul`, `ol`, `li`, `b`, `i`, `strong`, `em`, `table`, `tbody`, `tr`, `th`, `td`, `a`

## Notes

- All HTML attributes are stripped (including `class`, `id`, `style`)
- `<a>` tags are kept but attributes are stripped (href removed)
- Images are always removed
- Works on HTML fragments — no full `<html>` document required

# Gene Circuit Figure Maker

Generate publication-style genetic circuit diagrams as vector PDFs from a simple CSV file.

This tool draws a horizontal DNA backbone and places circuit features in order:
- genes
- left/right promoters
- terminators
- 2A linker diamonds
- lox wedges

The output is a PDF designed for quick downstream editing in Illustrator or other vector tools.

## Requirements

- Python 3.8+
- [`reportlab`](https://pypi.org/project/reportlab/)

Install dependency:

```bash
python3 -m pip install reportlab
```

## Usage

```bash
python3 circuit_pdf.py input.csv -o circuit_output.pdf
```

- `input.csv`: ordered list of circuit features
- `-o, --output`: output PDF path (default: `circuit_output.pdf`)

## Input Format

Each CSV row is one feature, rendered left-to-right in file order.
Feature types are case-insensitive and whitespace-tolerant.

### Supported rows

- `Gene, <label>, [fill_color], [text_color]`
  - `fill_color`: hex (`RRGGBB` or `#RRGGBB`)
  - `text_color`: optional, only `white` is currently supported
- `Left_Promoter, [label]`
- `Right_Promoter, [label]`
- `Terminator, [label]`
- `2A, [fill_color]`
- `lox, [label], [fill_color]`
  - If the second field looks like hex color, it is treated as color and the label is omitted.

### Color rules

- Hex colors may include or omit `#`.
- Invalid color tokens raise an error.
- Default colors:
  - gene fill: white
  - gene text: black
  - 2A fill: white
  - lox fill: white

## Example

The repository includes `sample_input.csv`:

```csv
Terminator, SV40
Gene, PRRX1, #FFA500, white
Left_Promoter, TRE3GS
Gene, UCOE
Right_Promoter, EF1a
Gene, TetON
2A, #90EE90
lox, loxP, #87CEFA
Gene, BlastR
Gene, mScarlet, FFA500
Terminator
lox,loxFAS, #DDA0DD
```

Generate output:

```bash
python3 circuit_pdf.py sample_input.csv -o sample_output.pdf
```

## Rendering Notes

- Gene width auto-expands based on label length (with a minimum width).
- Promoters draw directional arrows (left or right).
- Arial is used when available; otherwise the script falls back to Helvetica and prints a warning.
- The PDF page size is automatically calculated from total feature width.

## Troubleshooting

- `ModuleNotFoundError: No module named 'reportlab'`
  - Install dependencies with `python3 -m pip install reportlab`.
- `Invalid <feature> color ...`
  - Use valid 6-digit hex color (`RRGGBB` or `#RRGGBB`).
- `Unsupported feature type ...`
  - Ensure the first CSV column is one of: `Gene`, `Left_Promoter`, `Right_Promoter`, `Terminator`, `2A`, `lox`.

#!/usr/bin/env python3
import argparse
import csv
import os
import sys
from dataclasses import dataclass
from typing import List, Optional

from reportlab.lib.colors import black, white, HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas


GENE_FONT_SIZE = 14
PROMOTER_FONT_SIZE = 14
TERMINATOR_FONT_SIZE = 14
LOX_FONT_SIZE = 10
TWO_A_FONT_SIZE = 10

GENE_HEIGHT = 40.0
GENE_MIN_WIDTH = 80.0
GENE_H_PADDING = 10.0

PROMOTER_WIDTH = 60.0
PROMOTER_STEM = 40.0

TERMINATOR_WIDTH = 24.0
TERMINATOR_HALF_HEIGHT = 35.0

DIAMOND_DIAGONAL = GENE_HEIGHT
SYMBOL_SIZE_SCALE = 0.60
DIAMOND_DIAGONAL = DIAMOND_DIAGONAL * SYMBOL_SIZE_SCALE
DIAMOND_HALF_DIAGONAL = DIAMOND_DIAGONAL / 2.0

INTER_FEATURE_SPACING = 6.0
SIDE_PADDING = 36.0

TOP_PADDING = 90.0
BOTTOM_PADDING = 80.0

BACKBONE_Y = BOTTOM_PADDING + 70.0


@dataclass
class Feature:
    kind: str
    label: Optional[str] = None
    fill_color: object = white
    text_color: object = black


def normalize_kind(kind: str) -> str:
    token = kind.strip().lower().replace(" ", "_")
    if token == "left_promoter":
        return "left_promoter"
    if token == "right_promoter":
        return "right_promoter"
    if token == "gene":
        return "gene"
    if token == "terminator":
        return "terminator"
    if token == "2a":
        return "2a"
    if token == "lox":
        return "lox"
    raise ValueError(f"Unsupported feature type: {kind}")


def read_features(csv_path: str) -> List[Feature]:
    features: List[Feature] = []
    with open(csv_path, "r", newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        for raw_row in reader:
            row = [cell.strip() for cell in raw_row if cell.strip() != ""]
            if not row:
                continue

            kind = normalize_kind(row[0])
            label = row[1] if len(row) > 1 else None

            fill_color = white
            text_color = black
            if kind == "gene" and len(row) > 2:
                fill_color = parse_hex_color(row[2], "gene")
                if len(row) > 3:
                    if row[3].strip().lower() == "white":
                        text_color = white
                    else:
                        raise ValueError(
                            f"Unsupported gene text color '{row[3]}'. Only 'white' is supported."
                        )
            elif kind == "2a" and len(row) > 1:
                fill_color = parse_hex_color(row[1], "2A")
            elif kind == "lox":
                if len(row) > 1:
                    if is_hex_color_token(row[1]):
                        label = None
                        fill_color = parse_hex_color(row[1], "lox")
                    else:
                        label = row[1]
                if len(row) > 2:
                    fill_color = parse_hex_color(row[2], "lox")

            features.append(
                Feature(
                    kind=kind,
                    label=label,
                    fill_color=fill_color,
                    text_color=text_color,
                )
            )
    return features


def register_arial_if_available() -> str:
    arial_candidates = [
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/Library/Fonts/Arial.ttf",
        os.path.expanduser("~/Library/Fonts/Arial.ttf"),
    ]
    for font_path in arial_candidates:
        if os.path.exists(font_path):
            pdfmetrics.registerFont(TTFont("Arial", font_path))
            return "Arial"
    return "Helvetica"


def is_hex_color_token(token: str) -> bool:
    token = token.strip()
    if token.startswith("#"):
        token = token[1:]
    return len(token) == 6 and all(ch in "0123456789abcdefABCDEF" for ch in token)


def parse_hex_color(token: str, feature_name: str):
    value = token.strip()
    hex_value = value if value.startswith("#") else f"#{value}"
    if not is_hex_color_token(hex_value):
        raise ValueError(
            f"Invalid {feature_name} color '{token}'. Use RRGGBB or #RRGGBB."
        )
    return HexColor(hex_value)


def feature_width(feat: Feature, font_name: str) -> float:
    if feat.kind == "gene":
        if feat.label:
            text_w = pdfmetrics.stringWidth(feat.label, font_name, GENE_FONT_SIZE)
            return max(GENE_MIN_WIDTH, text_w + 2 * GENE_H_PADDING)
        return GENE_MIN_WIDTH
    if feat.kind in ("left_promoter", "right_promoter"):
        return PROMOTER_WIDTH
    if feat.kind == "terminator":
        return TERMINATOR_WIDTH
    if feat.kind == "2a":
        return DIAMOND_DIAGONAL
    if feat.kind == "lox":
        return DIAMOND_HALF_DIAGONAL
    raise ValueError(f"Unsupported feature type for width: {feat.kind}")


def draw_gene(
    c: canvas.Canvas,
    x_left: float,
    y_backbone: float,
    width: float,
    label: Optional[str],
    font_name: str,
    fill_color: object,
    text_color: object,
) -> None:
    y_bottom = y_backbone - GENE_HEIGHT / 2.0
    c.saveState()
    c.setFillColor(fill_color)
    c.rect(x_left, y_bottom, width, GENE_HEIGHT, stroke=1, fill=1)
    if label:
        c.setFont(font_name, GENE_FONT_SIZE)
        c.setFillColor(text_color)
        c.drawCentredString(x_left + width / 2.0, y_backbone - GENE_FONT_SIZE / 3.0, label)
    c.restoreState()


def draw_terminator(c: canvas.Canvas, x_center: float, y_backbone: float, label: Optional[str], font_name: str) -> None:
    c.line(x_center, y_backbone, x_center, y_backbone + TERMINATOR_HALF_HEIGHT)
    c.line(
        x_center - TERMINATOR_WIDTH / 2.0,
        y_backbone + TERMINATOR_HALF_HEIGHT,
        x_center + TERMINATOR_WIDTH / 2.0,
        y_backbone + TERMINATOR_HALF_HEIGHT,
    )
    if label:
        c.setFont(font_name, TERMINATOR_FONT_SIZE)
        c.drawCentredString(x_center, y_backbone + TERMINATOR_HALF_HEIGHT + 12, label)


def draw_promoter(c: canvas.Canvas, x_left: float, y_backbone: float, direction: str, label: Optional[str], font_name: str) -> None:
    y_top = y_backbone + PROMOTER_STEM
    x_stem = x_left + PROMOTER_WIDTH / 2.0
    c.line(x_stem, y_backbone, x_stem, y_top)
    if direction == "right":
        end_x = x_left + PROMOTER_WIDTH
        c.line(x_stem, y_top, end_x, y_top)
    else:
        end_x = x_left
        c.line(x_stem, y_top, end_x, y_top)
    c.line(end_x - (8 if direction == "right" else -8), y_top + 5, end_x, y_top)
    c.line(end_x - (8 if direction == "right" else -8), y_top - 5, end_x, y_top)

    if label:
        c.setFont(font_name, PROMOTER_FONT_SIZE)
        c.drawCentredString(x_left + PROMOTER_WIDTH / 2.0, y_top + 12, label)


def draw_2a(c: canvas.Canvas, x_left: float, y_backbone: float, fill_color: object, font_name: str) -> None:
    x_center = x_left + DIAMOND_DIAGONAL / 2.0
    p = c.beginPath()
    p.moveTo(x_center, y_backbone + DIAMOND_HALF_DIAGONAL)
    p.lineTo(x_center + DIAMOND_HALF_DIAGONAL, y_backbone)
    p.lineTo(x_center, y_backbone - DIAMOND_HALF_DIAGONAL)
    p.lineTo(x_center - DIAMOND_HALF_DIAGONAL, y_backbone)
    p.close()
    c.saveState()
    c.setFillColor(fill_color)
    c.drawPath(p, stroke=1, fill=1)
    c.setFont(font_name, TWO_A_FONT_SIZE)
    c.setFillColor(black)
    c.drawCentredString(x_center, y_backbone - TWO_A_FONT_SIZE / 3.0, "2A")
    c.restoreState()


def draw_lox(
    c: canvas.Canvas,
    x_left: float,
    y_backbone: float,
    label: Optional[str],
    font_name: str,
    fill_color: object,
) -> None:
    x_tip = x_left + DIAMOND_HALF_DIAGONAL
    p = c.beginPath()
    p.moveTo(x_left, y_backbone + DIAMOND_HALF_DIAGONAL)
    p.lineTo(x_tip, y_backbone)
    p.lineTo(x_left, y_backbone - DIAMOND_HALF_DIAGONAL)
    p.close()
    c.saveState()
    c.setFillColor(fill_color)
    c.drawPath(p, stroke=1, fill=1)
    c.restoreState()
    if label:
        c.setFont(font_name, LOX_FONT_SIZE)
        c.drawCentredString(x_left + DIAMOND_HALF_DIAGONAL / 2.0, y_backbone + DIAMOND_HALF_DIAGONAL + 10, label)


def render(features: List[Feature], output_pdf: str) -> None:
    if not features:
        raise ValueError("No features parsed from input file.")

    font_name = register_arial_if_available()

    widths = [feature_width(f, font_name) for f in features]
    core_width = sum(widths) + INTER_FEATURE_SPACING * (len(features) - 1)
    page_width = core_width + 2 * SIDE_PADDING
    page_height = TOP_PADDING + BOTTOM_PADDING + 140.0

    c = canvas.Canvas(output_pdf, pagesize=(page_width, page_height))
    c.setStrokeColor(black)
    c.setFillColor(black)
    c.setLineWidth(1.2)

    line_start = SIDE_PADDING - 20.0
    line_end = page_width - SIDE_PADDING + 20.0
    c.line(line_start, BACKBONE_Y, line_end, BACKBONE_Y)

    x = SIDE_PADDING
    for i, feat in enumerate(features):
        w = widths[i]
        if feat.kind == "gene":
            draw_gene(
                c,
                x,
                BACKBONE_Y,
                w,
                feat.label,
                font_name,
                feat.fill_color,
                feat.text_color,
            )
        elif feat.kind == "terminator":
            draw_terminator(c, x + w / 2.0, BACKBONE_Y, feat.label, font_name)
        elif feat.kind == "left_promoter":
            draw_promoter(c, x, BACKBONE_Y, "left", feat.label, font_name)
        elif feat.kind == "right_promoter":
            draw_promoter(c, x, BACKBONE_Y, "right", feat.label, font_name)
        elif feat.kind == "2a":
            draw_2a(c, x, BACKBONE_Y, feat.fill_color, font_name)
        elif feat.kind == "lox":
            draw_lox(c, x, BACKBONE_Y, feat.label, font_name, feat.fill_color)
        else:
            raise ValueError(f"Unsupported feature kind: {feat.kind}")

        x += w + INTER_FEATURE_SPACING

    c.showPage()
    c.save()

    if font_name != "Arial":
        print("Warning: Arial font not found. Used Helvetica fallback.", file=sys.stderr)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate a genetic circuit diagram PDF from a CSV-like feature list."
    )
    parser.add_argument("input_csv", help="Path to CSV-like input form")
    parser.add_argument(
        "-o",
        "--output",
        default="circuit_output.pdf",
        help="Output PDF path (default: circuit_output.pdf)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    features = read_features(args.input_csv)
    render(features, args.output)
    print(f"PDF generated at: {args.output}")


if __name__ == "__main__":
    main()

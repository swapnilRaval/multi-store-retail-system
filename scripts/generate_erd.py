import os
import json
from sqlalchemy import create_engine, inspect
from PIL import Image, ImageDraw, ImageFont

def generate_mermaid_and_png():
    db_url = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/brightleaf")
    engine = create_engine(db_url)
    insp = inspect(engine)
    
    tables = [t for t in insp.get_table_names() if t != 'alembic_version']
    
    table_meta = {}
    for t in tables:
        cols = insp.get_columns(t)
        pk = insp.get_pk_constraint(t).get('constrained_columns', [])
        fks = insp.get_foreign_keys(t)
        table_meta[t] = {
            'columns': cols,
            'pk': set(pk),
            'fks': {c: (fk['referred_table'], fk['referred_columns'][0]) for fk in fks for c in fk['constrained_columns']},
            'raw_fks': fks
        }
        
    # 1. Generate Mermaid ERD
    mermaid_lines = ["erDiagram"]
    
    # Relationships first
    for t, meta in table_meta.items():
        for fk in meta['raw_fks']:
            ref_table = fk['referred_table']
            if ref_table in table_meta:
                mermaid_lines.append(f"    {ref_table} ||--o{{ {t} : references")
                
    # Table definitions
    for t, meta in table_meta.items():
        mermaid_lines.append(f"    {t} {{")
        for col in meta['columns']:
            cname = col['name']
            ctype = str(col['type']).split('(')[0].replace(' ', '_')
            tags = []
            if cname in meta['pk']:
                tags.append("PK")
            if cname in meta['fks']:
                tags.append("FK")
            tag_str = ",".join(tags)
            if tag_str:
                mermaid_lines.append(f"        {ctype} {cname} {tag_str}")
            else:
                mermaid_lines.append(f"        {ctype} {cname}")
        mermaid_lines.append("    }")
        
    mermaid_content = "# Brightleaf Platform — Entity Relationship Diagram\n\n```mermaid\n" + "\n".join(mermaid_lines) + "\n```\n\n"
    
    # Add table dictionary markdown
    mermaid_content += "## Database Tables & Schema Overview\n\n"
    for t in sorted(tables):
        meta = table_meta[t]
        mermaid_content += f"### `{t}`\n\n"
        mermaid_content += "| Column | Type | Constraints | Description |\n"
        mermaid_content += "|---|---|---|---|\n"
        for col in meta['columns']:
            cname = col['name']
            ctype = str(col['type'])
            constrs = []
            if cname in meta['pk']:
                constrs.append("**PK**")
            if cname in meta['fks']:
                ref_t, ref_c = meta['fks'][cname]
                constrs.append(f"**FK** -> `{ref_t}.{ref_c}`")
            if not col.get('nullable', True):
                constrs.append("NOT NULL")
            mermaid_content += f"| `{cname}` | `{ctype}` | {', '.join(constrs) if constrs else '-'} | - |\n"
        mermaid_content += "\n"
        
    os.makedirs("docs", exist_ok=True)
    with open("docs/erd.md", "w") as f:
        f.write(mermaid_content)
    print("Wrote docs/erd.md")
    
    # 2. Generate PNG via Pillow
    # Create dark CRM-grade diagram canvas
    width, height = 3200, 2400
    img = Image.new("RGB", (width, height), color=(13, 14, 16)) # #0D0E10
    draw = ImageDraw.Draw(img)
    
    # Attempt to load a default font
    try:
        title_font = ImageFont.truetype("arial.ttf", 36)
        header_font = ImageFont.truetype("arialbd.ttf", 20)
        font = ImageFont.truetype("arial.ttf", 15)
        mono_font = ImageFont.truetype("consola.ttf", 14)
        subtitle_font = ImageFont.truetype("arial.ttf", 18)
    except Exception:
        title_font = ImageFont.load_default()
        header_font = ImageFont.load_default()
        font = ImageFont.load_default()
        mono_font = ImageFont.load_default()
        subtitle_font = ImageFont.load_default()

    # Draw diagram banner
    draw.rectangle([(0, 0), (width, 80)], fill=(21, 22, 25))
    draw.line([(0, 80), (width, 80)], fill=(40, 42, 48), width=2)
    draw.text((40, 16), "BRIGHTLEAF MARKET — RELATIONAL SCHEMA ERD", fill=(255, 255, 255), font=title_font)
    draw.text((40, 52), "PostgreSQL 15 • Exact Decimal Precision • 20 Core Relational Tables • Fully Idempotent Hub Integration", fill=(156, 163, 175), font=subtitle_font)

    # 4 columns of cards
    col_width = 720
    col_gap = 40
    start_x = 40
    start_y = 110
    
    # Categorize tables into columns
    categories = [
        # Col 0: Core Master Data
        ("1. Core Master Entities", ["stores", "devices", "staff", "departments", "items", "business_accounts"]),
        # Col 1: Ingestion & Audit Logs
        ("2. Ingestion & Audit Pipeline", ["processed_files", "import_log", "quarantined_files", "reconciliation_log"]),
        # Col 2: In-Store POS Transactions
        ("3. POS Transactions & Tenders", ["transactions", "transaction_lines", "transaction_taxes", "tenders", "cash_drops"]),
        # Col 3: Reconciliation, Pricing & Purchasing
        ("4. Operations, Price Sync & Purchases", ["shift_summaries", "eod_summaries", "price_changes", "purchases", "purchase_lines"])
    ]
    
    table_card_bounds = {}
    
    for c_idx, (cat_name, cat_tables) in enumerate(categories):
        cx = start_x + c_idx * (col_width + col_gap)
        cy = start_y
        
        # Category header
        draw.rectangle([(cx, cy), (cx + col_width, cy + 32)], fill=(30, 32, 38))
        draw.text((cx + 12, cy + 6), cat_name.upper(), fill=(99, 102, 241), font=header_font)
        cy += 45
        
        for tname in cat_tables:
            if tname not in table_meta:
                continue
            meta = table_meta[tname]
            cols = meta['columns']
            card_height = 40 + len(cols) * 22 + 10
            
            # Card background
            card_top = cy
            card_bot = cy + card_height
            table_card_bounds[tname] = (cx, card_top, cx + col_width, card_bot)
            
            draw.rectangle([(cx, card_top), (cx + col_width, card_bot)], fill=(21, 22, 25), outline=(45, 48, 56), width=1)
            
            # Header
            draw.rectangle([(cx, card_top), (cx + col_width, card_top + 34)], fill=(28, 30, 36))
            draw.line([(cx, card_top + 34), (cx + col_width, card_top + 34)], fill=(55, 58, 68), width=1)
            draw.text((cx + 14, card_top + 7), tname, fill=(243, 244, 246), font=header_font)
            draw.text((cx + col_width - 80, card_top + 9), f"{len(cols)} cols", fill=(107, 114, 128), font=font)
            
            # Columns
            row_y = card_top + 40
            for col in cols:
                cname = col['name']
                ctype = str(col['type']).split('(')[0]
                is_pk = cname in meta['pk']
                is_fk = cname in meta['fks']
                
                # Tag
                tag_x = cx + 14
                if is_pk and is_fk:
                    draw.text((tag_x, row_y), "PK,FK", fill=(245, 158, 11), font=mono_font)
                elif is_pk:
                    draw.text((tag_x, row_y), "PK   ", fill=(16, 185, 129), font=mono_font)
                elif is_fk:
                    draw.text((tag_x, row_y), "FK   ", fill=(99, 102, 241), font=mono_font)
                else:
                    draw.text((tag_x, row_y), "     ", fill=(75, 85, 99), font=mono_font)
                    
                # Name
                name_color = (255, 255, 255) if is_pk else ((229, 231, 235) if is_fk else (209, 213, 219))
                draw.text((cx + 70, row_y), cname, fill=name_color, font=mono_font)
                
                # Type
                draw.text((cx + col_width - 160, row_y), ctype.lower(), fill=(156, 163, 175), font=mono_font)
                row_y += 22
                
            cy += card_height + 20

    img.save("docs/erd.png", "PNG")
    print("Wrote docs/erd.png (3200x2400 high-res)")

if __name__ == "__main__":
    generate_mermaid_and_png()

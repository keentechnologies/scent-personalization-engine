import os
import sys
import importlib

# Add backend directory to path
backend_dir = os.path.dirname(os.path.abspath(__file__))
if backend_dir not in sys.path:
    sys.path.append(backend_dir)

from app.models.base import Base

def load_all_models():
    models_dir = os.path.join(backend_dir, "app", "models")
    for file in os.listdir(models_dir):
        if file.endswith(".py") and file != "__init__.py" and file != "base.py":
            module_name = f"app.models.{file[:-3]}"
            try:
                importlib.import_module(module_name)
            except Exception as e:
                print(f"Failed to import {module_name}: {e}", file=sys.stderr)

def main():
    load_all_models()
    
    # Generate Markdown documentation & Mermaid ER Diagram
    print("# Database Schema & Relationships\n")
    
    # 1. Mermaid ER Diagram
    print("## Entity-Relationship Diagram\n")
    print("```mermaid")
    print("erDiagram")
    
    relationships = []
    
    for table_name, table in Base.metadata.tables.items():
        print(f"    {table_name} {{")
        for column in table.columns:
            # Determine type
            col_type = str(column.type)
            # Simplify types for Mermaid
            if "VARCHAR" in col_type.upper():
                col_type = "varchar"
            elif "INTEGER" in col_type.upper():
                col_type = "int"
            elif "TIMESTAMP" in col_type.upper():
                col_type = "timestamp"
            elif "BOOLEAN" in col_type.upper():
                col_type = "bool"
            elif "UUID" in col_type.upper():
                col_type = "uuid"
            elif "NUMERIC" in col_type.upper() or "DECIMAL" in col_type.upper():
                col_type = "numeric"
            
            pk_fk = ""
            if column.primary_key:
                pk_fk += " PK"
            if column.foreign_keys:
                pk_fk += " FK"
                for fk in column.foreign_keys:
                    target_table = fk.column.table.name
                    relationships.append((table_name, target_table, column.name, fk.column.name))
            
            # Remove spaces in column name or type
            sanitized_name = column.name.replace(" ", "_")
            sanitized_type = col_type.replace(" ", "_")
            print(f"        {sanitized_type} {sanitized_name}{pk_fk}")
        print("    }")
        print()
        
    # Track duplicates
    seen_rels = set()
    for src, dest, src_col, dest_col in relationships:
        rel_key = (src, dest)
        if rel_key not in seen_rels:
            # Check if there is reverse relationship or multiple
            print(f"    {src} }}|--|| {dest} : \"{src_col} -> {dest_col}\"")
            seen_rels.add(rel_key)
        
    print("```\n")
    
    # 2. Detailed Tables
    print("## Table Details\n")
    for table_name, table in sorted(Base.metadata.tables.items()):
        print(f"### `{table_name}`\n")
        print("| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |")
        print("|---|---|---|---|---|---|")
        for column in table.columns:
            fk_str = ""
            if column.foreign_keys:
                fk_str = ", ".join([f"`{fk.column.table.name}.{fk.column.name}`" for fk in column.foreign_keys])
                
            default_str = "None"
            if column.default is not None:
                default_str = f"Default: `{column.default.arg}`" if hasattr(column.default, 'arg') else "Yes"
            elif column.server_default is not None:
                default_str = f"Server Default: `{column.server_default.arg}`" if hasattr(column.server_default, 'arg') else "Yes"
                
            print(f"| `{column.name}` | `{column.type}` | `{column.nullable}` | `{column.primary_key}` | {fk_str or 'No'} | {default_str} |")
        print("\n")

if __name__ == "__main__":
    main()

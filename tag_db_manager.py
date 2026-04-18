import os
import sys
import argparse
import pickle
import yaml
from pathlib import Path

def is_tag_db(data):
    # Data can be list or dict
    if isinstance(data, dict):
        items = list(data.values())
    elif isinstance(data, list):
        items = data
    else:
        return False
        
    if not items:
        return False
        
    # Check first item
    first = items[0]
    if not isinstance(first, dict):
        return False
        
    if 'id' not in first:
        return False
        
    # check for other keywords
    valid_keys = {'tag', 'tags', 'desc', 'obsidian_topic', 'link', 'url'}
    if not valid_keys.intersection(first.keys()):
        return False
        
    return True

def get_counterpart_path(filepath):
    """Returns the counterpart path: .yaml <-> .yaml.pkl"""
    path = str(filepath)
    if path.endswith('.yaml.pkl'):
        return path[:-4]
    elif path.endswith('.yaml') or path.endswith('.yml'):
        return path + '.pkl'
    return None

def load_db(filepath):
    filepath = Path(filepath)
    if not filepath.exists():
        counterpart = get_counterpart_path(filepath)
        if counterpart and Path(counterpart).exists():
            filepath = Path(counterpart)
        else:
            raise FileNotFoundError(f"Neither {filepath} nor its counterpart exists.")
            
    # If both exist, warn and pick newest
    counterpart_str = get_counterpart_path(filepath)
    if counterpart_str and Path(counterpart_str).exists():
        c_path = Path(counterpart_str)
        t_fp = filepath.stat().st_mtime
        t_cp = c_path.stat().st_mtime
        if t_cp > t_fp:
            print(f"WARNING: Counterpart {c_path.name} is newer than {filepath.name}. Loading newest.")
            filepath = c_path

    # load
    with open(filepath, 'rb' if filepath.suffix == '.pkl' else 'r', encoding=None if filepath.suffix == '.pkl' else 'utf-8') as f:
        if filepath.suffix == '.pkl':
            data = pickle.load(f)
        else:
            data = yaml.safe_load(f)

    if not is_tag_db(data):
        print(f"Warning: Data in {filepath} does not perfectly match expected tag_db structure.")

    return data, filepath

def save_db(filepath, data, force_text=False):
    filepath = str(filepath)
    
    if force_text:
        if filepath.endswith('.pkl'):
            # Convert name to .yaml
            filepath = filepath[:-4]
        if not (filepath.endswith('.yaml') or filepath.endswith('.yml')):
            filepath += '.yaml'
    
    if filepath.endswith('.pkl') and not force_text:
        with open(filepath, 'wb') as f:
            pickle.dump(data, f)
        print(f"Saved binary to {filepath}")
    else:
        with open(filepath, 'w', encoding='utf-8') as f:
            yaml.dump(data, f, allow_unicode=True, default_flow_style=False)
        print(f"Saved text to {filepath}")

def cmd_list(args):
    dir_path = Path(args.dir)
    print(f"Scanning {dir_path.resolve()} for tag databases...")
    count = 0
    for root, dirs, files in os.walk(dir_path):
        for file in files:
            p = Path(root) / file
            if p.name.endswith(('.yaml', '.yml', '.pkl')):
                try:
                    with open(p, 'rb' if p.suffix == '.pkl' else 'r', encoding=None if p.suffix == '.pkl' else 'utf-8') as f:
                        if p.suffix == '.pkl':
                            data = pickle.load(f)
                        else:
                            data = yaml.safe_load(f)
                    
                    if is_tag_db(data):
                        size = len(data) if isinstance(data, (list, dict)) else 0
                        print(f"[OK] {p} - {size} items")
                        count += 1
                except Exception as e:
                    # Ignore invalid files
                    pass
    print(f"Found {count} tag_db files.")

def cmd_merge(args):
    db1, p1 = load_db(args.file1)
    db2, p2 = load_db(args.file2)
    
    print(f"Loaded {len(db1)} from {p1.name}")
    print(f"Loaded {len(db2)} from {p2.name}")

    # normalize to dict internally
    d1 = {item['id']: item for item in db1} if isinstance(db1, list) else db1
    d2 = {item['id']: item for item in db2} if isinstance(db2, list) else db2

    merged = d1.copy()
    for k, v in d2.items():
        if k in merged:
            # merge lists if present, like tags
            for key in v:
                if isinstance(v[key], list):
                    existing = merged[k].get(key, [])
                    merged[k][key] = list(set(existing + v[key]))
                elif isinstance(v[key], dict):
                    # Simple dictionary merge strategy (could be recursive if needed)
                    existing = merged[k].get(key, {})
                    if existing is not None:
                        existing.update(v[key])
                    merged[k][key] = existing
                else:
                    # if key is completely missing in merged item, add it
                    if key not in merged[k]:
                        merged[k][key] = v[key]
        else:
            merged[k] = v
            
    # Convert back to list if original was list
    final_data = list(merged.values()) if isinstance(db1, list) else merged
    
    out_file = args.output
    save_db(out_file, final_data, args.text)

def cmd_split(args):
    data, p = load_db(args.file)
    print(f"Loaded {len(data)} items from {p.name}")
    
    is_list = isinstance(data, list)
    items = data if is_list else list(data.items())
    
    chunks = args.chunks
    if chunks <= 0: chunks = 1
    
    chunk_size = len(items) // chunks
    if chunk_size == 0: chunk_size = 1
    
    os.makedirs(args.output_dir, exist_ok=True)
    basename = p.name.split('.')[0]
    
    for i in range(chunks):
        start = i * chunk_size
        end = start + chunk_size if i < chunks - 1 else len(items)
        chunk_data = items[start:end]
        if not chunk_data: break
        
        if not is_list:
            chunk_data = dict(chunk_data)
            
        ext = '.yaml.pkl' if not args.text and p.suffix == '.pkl' else '.yaml'
        out_name = f"{basename}_part{i+1}{ext}"
        out_file = Path(args.output_dir) / out_name
        save_db(out_file, chunk_data, args.text)

def cmd_delete(args):
    data, p = load_db(args.file)
    counterpart_str = get_counterpart_path(p)
    
    p.unlink()
    print(f"Deleted {p}")
    
    if counterpart_str and Path(counterpart_str).exists():
        Path(counterpart_str).unlink()
        print(f"Deleted counterpart {counterpart_str}")

def cmd_copy(args):
    data, p = load_db(args.file)
    save_db(args.destination, data, args.text)

def cmd_export(args):
    data, p = load_db(args.file)
    out = args.output if args.output else str(p).replace('.pkl', '')
    if not (out.endswith('.yaml') or out.endswith('.yml')):
         out += '.yaml'
    save_db(out, data, force_text=True)

def cmd_analyze(args):
    from collections import Counter
    data, p = load_db(args.file)
    print(f"--- Analysis for {p.name} ---")
    
    items = data if isinstance(data, list) else list(data.values())
    total_items = len(items)
    print(f"Total items: {total_items}")
    
    if total_items == 0:
        return
        
    tag_counter = Counter()
    missing_fields = Counter()
    id_counter = Counter()
    
    for item in items:
        # id duplicates
        if 'id' in item:
            id_counter[item['id']] += 1
        else:
            missing_fields['id'] += 1
            
        # tags
        tags = item.get('tags') or item.get('tag')
        if isinstance(tags, list):
            for t in tags:
                tag_counter[t] += 1
        elif isinstance(tags, str):
            tag_counter[tags] += 1
        else:
            missing_fields['tags'] += 1
            
        if 'link' not in item and 'url' not in item:
            missing_fields['link'] += 1
            
        if 'desc' not in item and 'obsidian_topic' not in item:
            missing_fields['desc'] += 1

    duplicates = {k: v for k, v in id_counter.items() if v > 1}
    if duplicates:
        print(f"\n[!] Found {len(duplicates)} duplicate IDs!")
    else:
        print("\n[OK] No duplicate IDs found.")
        
    print("\nMissing Fields Check:")
    for f in ['id', 'tags', 'link', 'desc']:
        count = missing_fields[f]
        print(f"  - items missing {f}: {count} ({(count/total_items)*100:.1f}%)")
        
    print("\nTop 10 Most Frequent Tags:")
    for tag, count in tag_counter.most_common(10):
        print(f"  - {tag}: {count}")

def main():
    parser = argparse.ArgumentParser(description="Tag Database Manager")
    subparsers = parser.add_subparsers(dest="command", required=True)
    
    # list
    p_list = subparsers.add_parser('list', help="List tag databases in a directory")
    p_list.add_argument('dir', nargs='?', default='.', help="Directory to scan")
    
    # merge
    p_merge = subparsers.add_parser('merge', help="Merge two tag databases")
    p_merge.add_argument('file1')
    p_merge.add_argument('file2')
    p_merge.add_argument('-o', '--output', required=True)
    p_merge.add_argument('--text', action='store_true', help="Output as text YAML")
    
    # split
    p_split = subparsers.add_parser('split', help="Split a tag database into chunks")
    p_split.add_argument('file')
    p_split.add_argument('chunks', type=int)
    p_split.add_argument('-o', '--output_dir', required=True)
    p_split.add_argument('--text', action='store_true', help="Output chunks as text YAML")
    
    # delete
    p_delete = subparsers.add_parser('delete', help="Delete a tag database")
    p_delete.add_argument('file')
    
    # copy
    p_copy = subparsers.add_parser('copy', help="Copy a tag database")
    p_copy.add_argument('file')
    p_copy.add_argument('destination')
    p_copy.add_argument('--text', action='store_true')
    
    # export
    p_export = subparsers.add_parser('export', help="Export a binary database to text YAML")
    p_export.add_argument('file')
    p_export.add_argument('-o', '--output', help="Output filename")
    
    # analyze
    p_analyze = subparsers.add_parser('analyze', help="Analyze a tag database")
    p_analyze.add_argument('file')
    
    args = parser.parse_args()
    
    if args.command == 'list': cmd_list(args)
    elif args.command == 'merge': cmd_merge(args)
    elif args.command == 'split': cmd_split(args)
    elif args.command == 'delete': cmd_delete(args)
    elif args.command == 'copy': cmd_copy(args)
    elif args.command == 'export': cmd_export(args)
    elif args.command == 'analyze': cmd_analyze(args)

if __name__ == '__main__':
    main()

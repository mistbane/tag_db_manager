# Tag DB Manager Implementation Plan

This tool will manage `tag_db` files that are stored as either YAML (text) or Pickled YAML (bin). 

## User Review Required

Please review the proposed CLI interface and how it identifies `tag_db` files. Does this match your requirements? Let me know if you would like me to adjust operations (e.g. how `split` works).

## Proposed Changes

### tag_db_manager.py
#### [NEW] `d:\wrk\python\projects\tag_db_manager\tag_db_manager.py`
A new Python CLI script with `argparse`.

**Core Logic (Identification & Loading)**
A file is considered a `tag_db` if:
1. Extension is `.yaml`, `.yml`, or `.pkl` (e.g. `tag_db.yaml.pkl`).
2. Content is a list of dictionaries, or a dictionary of dictionaries.
3. Contains elements with keys matching keywords: `id` and at least some of `tag`/`tags`, `desc`/`obsidian_topic`, `link`/`url`.

**Binary/Text Sync Logic:**
When reading a database file, the manager will check for both the binary (e.g., `.yaml.pkl`) and the text version (e.g., `.yaml`). It will check their modified timestamps (`status`) to ensure it reads the most recent one, and warn the user if they are out of sync.

**Commands:**
- `list [directory]`: Scans the given directory, tests each candidate file against the identification logic, and prints valid `tag_db` files along with their item count.
- `merge <file1> <file2> -o <output> [--text]`: Merges two `tag_db` files. Common items (by `id`) will have their tags and other lists merged, and dictionaries recursively updated. Saves to `<output>`. The `--text` option will force output as a readable YAML text file.
- `split <file> <chunks_or_tag> -o <output_dir> [--text]`: Splits a `tag_db` file into chunks or by a specific tag. The `--text` option outputs readable YAML text files.
- `delete <file>`: Deletes a verified `tag_db` file (and its text/binary counterpart if they exist).
- `copy <file> <destination> [--text]`: Copies a verified `tag_db` file to a new path. The `--text` option optionally saves the copy as a text YAML file.
- `export <file> -o <output.yaml>`: Explicitly exports a binary `.pkl` database to a text `.yaml` version.

## Open Questions
1. For the `split` operation, do you want to split by a specific number of files/size, or do you want to split based on tags or some other attribute?
2. Are `link` and `desc` strict requirements for identification, or will `tag` and `id` be enough (like we saw in `tag_db.yaml.pkl`)?
3. In `merge`, if there's a conflict between two entries with the same ID, should it combine the tags or prefer one file's data?

## Verification Plan
1. Test reading `tag_db.yaml.pkl`.
2. Create dummy YAML `tag_db` text files.
3. Test `list`, `merge`, `split`, `copy`, and `delete` functions against the dummy files.

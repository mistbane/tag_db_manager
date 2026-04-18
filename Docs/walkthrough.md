# Tag DB Manager Walkthrough

The `tag_db_manager.py` command line utility is now fully implemented and available in `d:\wrk\python\projects\tag_db_manager\tag_db_manager.py`.

It manages tag databases in both YAML formatting (Text) and Python Pickle format (Binary), following the "Tagger's Principle" of merging items based on their unique IDs. 

## Features

### 🔄 Binary/Text Sync logic
When reading a database file, the manager will now check for both the binary (e.g., `tag_db.yaml.pkl`) and its text counterpart (`tag_db.yaml`).
If both exist, it will check the modified timestamps. If it detects that a file is out of sync (i.e., one is newer), it will automatically warn you and load the most recent file. 

### Commands

**1. `list`**
Scans a target directory recursively to discover and validate `tag_db` files (identifies files through matching `id`s alongside properties like `tag`, `tags`, `desc`, `obsidian_topic`, and `link` or `url`).
```bash
python tag_db_manager.py list .
```

**2. `export`**
Explicitly exports a binary database into its `.yaml` text counterpart.
```bash
python tag_db_manager.py export tag_db.yaml.pkl
```

**3. `split`**
Splits a database into a defined number of even chunks.
```bash
python tag_db_manager.py split tag_db.yaml.pkl 2 -o my_split_dir
# Outputs my_split_dir/tag_db_part1.yaml and my_split_dir/tag_db_part2.yaml
```

**4. `merge`**
Merges two databases. Dictionaries from both arrays match against their unique IDs. Nested dictionary/array values (like lists of `tags`) are logically combined without duplication.
```bash
python tag_db_manager.py merge db1.yaml db2.yaml -o output_db.yaml
```

**5. `copy`** & **`delete`**
Cleanly copies a valid database, or deletes a database (deleting both the binary `.pkl` and its `.yaml` counterpart if they exist).

*Note: You can append the `--text` flag to `merge`, `split`, and `copy` commands whenever you want to force output strictly as YAML Text.*

## Verification Result
A test run with the pre-existing `tag_db.yaml.pkl` in the directory:
1. `export` successfully converted the binary database into a cleanly formatted `tag_db.yaml` file.
2. A `list` command successfully recognized the data types, verifying 874 distinct ID entries inside the DB.
3. Upon testing `split` on the generated text `tag_db.yaml`, the synchronization warning successfully alerted that the Text version was newer than the Pickle file, using the latest one internally instead.

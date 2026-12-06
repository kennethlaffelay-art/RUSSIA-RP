#!/usr/bin/env python3
"""Export schema and a fresh development world, never donor player accounts."""
from pathlib import Path
import argparse
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('dump', type=Path)
args = parser.parse_args()
columns, blocks, inserts = {}, {}, {}
active, block, collecting, statement = None, [], None, []
world = {'house', 'bizz', 'objects', 'gangzone', 'greenzone', 'fraction_ranks', 'gzlogo'}
with args.dump.open('rb') as handle:
    for raw in handle:
        line = raw.decode('latin1')  # Identity decoding: source byte encoding is preserved.
        found = re.match(r'CREATE TABLE(?: IF NOT EXISTS)? `([^`]+)`', line)
        if found:
            active = found[1]
            columns[active], block = [], [line]
        elif active:
            block.append(line)
            field = re.match(r'\s*`([^`]+)`\s+', line)
            if field:
                columns[active].append(field[1])
            if re.match(r'^\).*;', line):
                text = ''.join(block)
                text = re.sub(r'^CREATE TABLE(?: IF NOT EXISTS)? ', 'CREATE TABLE IF NOT EXISTS ', text)
                text = re.sub(r' AUTO_INCREMENT=\d+', '', text)
                blocks[active] = text
                active = None
        if collecting:
            statement.append(line)
            if line.rstrip().endswith(';'):
                inserts.setdefault(collecting, []).append(''.join(statement))
                collecting, statement = None, []
        else:
            found = re.match(r'INSERT INTO `([^`]+)`', line)
            if found and found[1] in world:
                collecting, statement = found[1], [line]
                if line.rstrip().endswith(';'):
                    inserts.setdefault(collecting, []).append(''.join(statement))
                    collecting, statement = None, []
assert not active and not collecting
assert 'accounts' in blocks and 'house' in blocks and 'bizz' in blocks


def split_sql(text, delimiter=','):
    result, start, quote, escape, level = [], 0, False, False, 0
    for i, char in enumerate(text):
        if quote:
            if escape:
                escape = False
            elif char == '\\':
                escape = True
            elif char == "'":
                quote = False
        elif char == "'":
            quote = True
        elif char == '(':
            level += 1
        elif char == ')':
            level -= 1
        elif char == delimiter and level == 0:
            result.append(text[start:i].strip())
            start = i + 1
    assert not quote and level == 0
    result.append(text[start:].strip())
    return result


fresh = []
row_counts = {}
resets = {
    'house': {'hOwner': "'The State'", **{name: '0' for name in [
        'hOwned', 'hLock', 'hTakings', 'hVec', 'hVehSost', 'hNark', 'hMoney',
        'hMatel', 'hduggl', 'hak47', 'hshotgun', 'hm4', 'hsdpist', 'hrifle',
        'hsmg', 'hdrugs', 'hscar']}},
    'bizz': {'bOwner': "'The State'", **{name: '0' for name in [
        'bMoney', 'bTill', 'bLock', 'bLockTime', 'bLic']}},
}
for table in sorted(world):
    count = 0
    for statement in inserts.get(table, []):
        header, data = re.split(r'\bVALUES\b', statement, maxsplit=1)
        used_columns = re.findall(r'`([^`]+)`', header)[1:] or columns[table]
        rows = split_sql(data.strip().removesuffix(';'))
        output = []
        for row in rows:
            assert row.startswith('(') and row.endswith(')'), table
            values = split_sql(row[1:-1])
            assert len(values) == len(used_columns), table
            for name, value in resets.get(table, {}).items():
                values[used_columns.index(name)] = value
            if table == 'objects':
                # The inherited table has no unique index, so INSERT IGNORE
                # alone cannot protect a repeated seed from duplicate objects.
                identifier = values[used_columns.index('id')]
                assert identifier.isdigit()
                fresh.append('INSERT INTO `objects` (' + ','.join('`'+c+'`' for c in used_columns)
                             + ') SELECT ' + ','.join(values)
                             + ' WHERE NOT EXISTS (SELECT 1 FROM `objects` WHERE `id`='
                             + identifier + ');\n')
            else:
                output.append('(' + ','.join(values) + ')')
            count += 1
        if output:
            fresh.append('INSERT IGNORE INTO `' + table + '` (' + ','.join('`'+c+'`' for c in used_columns) + ') VALUES\n' + ',\n'.join(output) + ';\n')
    row_counts[table] = count
for table in ['other', 'meria']:
    fields = columns[table]
    values = ['10' if field == 'Nalog' else '0' for field in fields]
    fresh.append('INSERT INTO `' + table + '` (' + ','.join('`'+c+'`' for c in fields) + ') SELECT ' + ','.join(values) + ' WHERE NOT EXISTS (SELECT 1 FROM `' + table + '`);\n')

schema = '-- Schema only; import into a NEW development database. No donor users or payments.\nSET NAMES utf8mb4;\n\n' + '\n'.join(blocks.values())
seed = '-- Fresh development world only. Donor account owners and storage balances are not imported.\n-- Never apply this seed to an existing production database.\nSET NAMES utf8mb4;\n\n' + '\n'.join(fresh)
schema_path, seed_path = ROOT/'sql/001_attractive_schema.sql', ROOT/'sql/002_fresh_world.sql'
assert not schema_path.exists() and not seed_path.exists(), 'Back up existing exports before regenerating'
schema_path.write_bytes(schema.encode('latin1'))
seed_path.write_bytes(seed.encode('latin1'))
report = {'source': str(args.dump), 'schema_tables': len(blocks), 'world_rows': row_counts,
          'donor_player_rows_exported': 0, 'payment_rows_exported': 0,
          'fresh_world_only': True, 'original_import_unchanged': True,
          'schema_sha256': hashlib.sha256(schema_path.read_bytes()).hexdigest(),
          'world_sha256': hashlib.sha256(seed_path.read_bytes()).hexdigest()}
(ROOT/'reports/schema-export.json').write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps(report, indent=2))

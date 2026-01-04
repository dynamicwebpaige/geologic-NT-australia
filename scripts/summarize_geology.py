import struct

def parse_dbf(filename):
    with open(filename, 'rb') as f:
        header = f.read(32)
        num_records = struct.unpack('<I', header[4:8])[0]
        header_len = struct.unpack('<H', header[8:10])[0]
        record_len = struct.unpack('<H', header[10:12])[0]
        num_fields = (header_len - 33) // 32
        fields = []
        for _ in range(num_fields):
            field_desc = f.read(32)
            name = field_desc[:11].split(b'\x00')[0].decode('ascii', errors='replace')
            ftype = chr(field_desc[11])
            flen = field_desc[16]
            fields.append((name, ftype, flen))
        f.seek(header_len)
        records = []
        for _ in range(num_records):
            data = f.read(record_len)
            if not data: break
            rec = {}
            off = 1
            for name, ftype, flen in fields:
                val = data[off:off+flen].strip(b' \x00').decode('ascii', errors='replace')
                rec[name] = val
                off += flen
            records.append(rec)
        return records

records = parse_dbf('/Users/webpaige/Desktop/geology-testing/data/NT_Geology_shp/GEO_INTERP_2500K.dbf')

# Regional Geology and Faults
# Summarize major rock types
lithology_counts = {}
for r in records:
    l = r.get('LITHCLASS', 'Unknown')
    lithology_counts[l] = lithology_counts.get(l, 0) + 1

print("Major Rock Type Summary (LITHCLASS):")
for k, v in sorted(lithology_counts.items(), key=lambda x: x[1], reverse=True):
    print(f"- {k}: {v}")

# Identify carbonate rocks
# Search strings: limestone, dolomite, carbonate, calc-silicate, marble
carbonate_keywords = ['limestone', 'dolomite', 'carbonate', 'calc-silicate', 'marble']
carbonates = []
for r in records:
    desc = r.get('LITHDESCN1', '').lower()
    if any(k in desc for k in carbonate_keywords):
        carbonates.append(r)

print(f"\nIdentified {len(carbonates)} units with carbonate-related descriptions.")
print("Examples of Carbonate-bearing units:")
for c in carbonates[:10]:
    print(f"- {c['STRAT_UNIT']} ({c['SYMBOL']}): {c['LITHDESCN1']}")

# Count carbonates by region
carbonate_regions = {}
for c in carbonates:
    reg = c.get('GEOLREGION', 'Unknown')
    carbonate_regions[reg] = carbonate_regions.get(reg, 0) + 1

print("\nCarbonate Units by Region:")
for k, v in sorted(carbonate_regions.items(), key=lambda x: x[1], reverse=True):
    print(f"- {k}: {v}")

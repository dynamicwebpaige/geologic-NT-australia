import struct
import csv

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
        return [f[0] for f in fields], records

fname = '/Users/webpaige/Desktop/geology-testing/data/NT_Geology_shp/GEO_INTERP_2500K.dbf'
fields, records = parse_dbf(fname)
with open('geology_data.csv', 'w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(records)

# Also for faults
fname_f = '/Users/webpaige/Desktop/geology-testing/data/NT_Geology_shp/GEO_FAULTS_2500K.dbf'
fields_f, records_f = parse_dbf(fname_f)
with open('faults_data.csv', 'w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=fields_f)
    writer.writeheader()
    writer.writerows(records_f)

print("Exported geology_data.csv and faults_data.csv")
